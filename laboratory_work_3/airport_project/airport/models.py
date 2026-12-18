from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateRangeField
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Func, Q, Value
from django.utils import timezone


class Airline(models.Model):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=3, unique=True)
    is_airport_owner = models.BooleanField(default=False)

    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(
            fields=['is_airport_owner'], condition=Q(is_airport_owner=True), name='one_airport_owner',
        )]

    def __str__(self):
        return self.name


class AircraftType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    manufacturer = models.CharField(max_length=100)
    speed = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['id']
        constraints = [
            models.CheckConstraint(condition=Q(speed__gte=1), name='aircraft_type_speed_positive'),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        if self.pk and not self._state.adding:
            previous = AircraftType.objects.get(pk=self.pk)
            changed = any(getattr(self, field) != getattr(previous, field)
                          for field in ['name', 'manufacturer', 'speed'])
            if changed and self.aircraft.filter(flights__status__in=['departed', 'completed']).exists():
                raise ValidationError('Марка использована в вылетевшем рейсе. Её характеристики менять нельзя.')


class Aircraft(models.Model):
    STATUSES = [('ready', 'Исправен'), ('maintenance', 'В ремонте')]
    registration = models.CharField(max_length=20, unique=True)
    aircraft_type = models.ForeignKey(AircraftType, on_delete=models.PROTECT, related_name='aircraft')
    airline = models.ForeignKey(Airline, on_delete=models.PROTECT, related_name='aircraft')
    seats = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=15, choices=STATUSES, default='ready')

    class Meta:
        ordering = ['id']
        constraints = [models.CheckConstraint(condition=Q(seats__gte=1), name='aircraft_seats_positive'), models.CheckConstraint(
            condition=Q(status__in=['ready', 'maintenance']), name='aircraft_valid_status',
        )]

    def __str__(self):
        return self.registration

    def clean(self):
        if self.pk:
            previous = Aircraft.objects.filter(pk=self.pk).first()
            if previous and self.flights.filter(status__in=['departed', 'completed']).exists():
                if previous.aircraft_type_id != self.aircraft_type_id or previous.seats != self.seats:
                    raise ValidationError('Борт уже выполнял рейсы. Марку и вместимость менять нельзя.')


class Airport(models.Model):
    code = models.CharField(max_length=3, unique=True)
    name = models.CharField(max_length=150)
    city = models.CharField(max_length=100)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.code


class Route(models.Model):
    origin = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name='outgoing_routes')
    destination = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name='incoming_routes')
    distance = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['origin', 'destination'], name='unique_route'),
            models.CheckConstraint(condition=~Q(origin=F('destination')), name='different_route_airports'),
            models.CheckConstraint(condition=Q(distance__gte=1), name='route_distance_positive'),
        ]

    def __str__(self):
        return f'{self.origin} → {self.destination}'


class Employee(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='employee_profile', null=True, blank=True)
    full_name = models.CharField(max_length=200)
    birth_date = models.DateField()
    education = models.CharField(max_length=200)
    experience_years = models.PositiveSmallIntegerField(default=0)
    passport = models.CharField(max_length=30, unique=True)

    class Meta:
        ordering = ['id']

    @property
    def age(self):
        today = timezone.localdate()
        return today.year - self.birth_date.year - (
            (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        )

    def clean(self):
        if self.birth_date and self.birth_date >= timezone.localdate():
            raise ValidationError({'birth_date': 'Дата рождения должна быть в прошлом.'})

    def __str__(self):
        return self.full_name


class Employment(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='employments')
    airline = models.ForeignKey(Airline, on_delete=models.PROTECT, related_name='employments')
    hired_at = models.DateField(default=timezone.localdate)
    dismissed_at = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['hired_at', 'id']
        constraints = [
            models.CheckConstraint(condition=Q(dismissed_at__isnull=True) | Q(dismissed_at__gt=F('hired_at')), name='employment_dates_order'),
            models.UniqueConstraint(fields=['employee', 'hired_at'], name='unique_employee_hire'),
            ExclusionConstraint(name='employment_no_overlap', expressions=[
                ('employee', '='),
                (Func(F('hired_at'), F('dismissed_at'), Value('[)'), function='DATERANGE', output_field=DateRangeField()), '&&'),
            ]),
        ]

    def clean(self):
        if not self.employee_id or not self.hired_at:
            return
        if self.hired_at <= self.employee.birth_date:
            raise ValidationError({'hired_at': 'Приём на работу должен быть позже рождения.'})
        if self.dismissed_at and self.dismissed_at <= self.hired_at:
            raise ValidationError({'dismissed_at': 'Увольнение должно быть позже приёма.'})
        others = Employment.objects.filter(employee_id=self.employee_id).exclude(pk=self.pk)
        if self.dismissed_at:
            others = others.filter(hired_at__lt=self.dismissed_at)
        if others.filter(Q(dismissed_at__isnull=True) | Q(dismissed_at__gt=self.hired_at)).exists():
            raise ValidationError('Период работы пересекается с другим трудовым периодом сотрудника.')
        if self.pk and not self._state.adding:
            previous = Employment.objects.get(pk=self.pk)
            if any(getattr(previous, field) != getattr(self, field) for field in ['employee_id', 'airline_id', 'hired_at']):
                raise ValidationError('Сотрудника, компанию и дату начала сохранённого трудового периода менять нельзя.')
            if previous.dismissed_at and previous.dismissed_at != self.dismissed_at:
                raise ValidationError('Завершённый трудовой период менять нельзя. Создайте новый приём.')
        if self.dismissed_at:
            days = Flight.objects.filter(crew__employees=self.employee, status__in=['departed', 'completed'],
                                         departure__date__gte=self.dismissed_at).values_list('departure__date', flat=True)
            for day in days:
                covered = self.employee.employments.exclude(pk=self.pk).filter(hired_at__lte=day).filter(
                    Q(dismissed_at__isnull=True) | Q(dismissed_at__gt=day),
                ).exists()
                if not covered:
                    raise ValidationError('Дата увольнения противоречит уже выполненным рейсам сотрудника.')

    def __str__(self):
        return f'{self.employee}: {self.airline}, {self.hired_at}'


class Crew(models.Model):
    name = models.CharField(max_length=100, unique=True)
    employees = models.ManyToManyField(Employee, through='CrewMember', related_name='crews')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class CrewMember(models.Model):
    ROLES = [
        ('captain', 'Командир'), ('copilot', 'Второй пилот'),
        ('navigator', 'Штурман'), ('attendant', 'Бортпроводник'),
    ]
    crew = models.ForeignKey(Crew, on_delete=models.CASCADE, related_name='memberships')
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='memberships')
    role = models.CharField(max_length=15, choices=ROLES)

    class Meta:
        ordering = ['id']
        constraints = [
            models.CheckConstraint(
                condition=Q(role__in=['captain', 'copilot', 'navigator', 'attendant']), name='crew_member_valid_role',
            ),
            models.UniqueConstraint(fields=['crew', 'employee'], name='unique_crew_employee'),
            models.UniqueConstraint(fields=['crew', 'role'], condition=~Q(role='attendant'), name='unique_crew_officer'),
        ]


class Flight(models.Model):
    STATUSES = [
        ('planned', 'Запланирован'), ('departed', 'Вылетел'),
        ('completed', 'Завершён'), ('cancelled', 'Отменён'),
    ]
    number = models.CharField(max_length=20)
    route = models.ForeignKey(Route, on_delete=models.PROTECT, related_name='flights')
    aircraft = models.ForeignKey(Aircraft, on_delete=models.PROTECT, related_name='flights')
    crew = models.ForeignKey(Crew, on_delete=models.PROTECT, related_name='flights')
    departure = models.DateTimeField()
    arrival = models.DateTimeField()
    tickets_sold = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=15, choices=STATUSES, default='planned')

    class Meta:
        ordering = ['departure', 'id']
        constraints = [
            models.CheckConstraint(
                condition=Q(status__in=['planned', 'departed', 'completed', 'cancelled']), name='flight_valid_status',
            ),
            models.UniqueConstraint(fields=['number', 'departure'], name='unique_flight_departure'),
            models.CheckConstraint(condition=Q(arrival__gt=F('departure')), name='flight_dates_order'),
        ]

    def clean(self):
        if self.departure and self.arrival and self.arrival <= self.departure:
            raise ValidationError({'arrival': 'Прилёт должен быть позже вылета.'})
        if self.aircraft_id and self.tickets_sold > self.aircraft.seats:
            raise ValidationError({'tickets_sold': 'Продано больше билетов, чем мест в самолёте.'})
        if self.departure and self.arrival and self.status != 'cancelled':
            conflicts = Flight.objects.exclude(pk=self.pk).exclude(status='cancelled').filter(
                departure__lt=self.arrival, arrival__gt=self.departure,
            )
            if conflicts.filter(aircraft_id=self.aircraft_id).exists():
                raise ValidationError({'aircraft': 'Самолёт занят другим рейсом в это время.'})
            if conflicts.filter(crew_id=self.crew_id).exists():
                raise ValidationError({'crew': 'Экипаж занят другим рейсом в это время.'})
            if self.crew_id and conflicts.filter(crew__employees__in=self.crew.employees.all()).exists():
                raise ValidationError({'crew': 'Сотрудник экипажа занят другим рейсом.'})

    def __str__(self):
        return self.number


class TransitStop(models.Model):
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name='stops')
    airport = models.ForeignKey(Airport, on_delete=models.PROTECT, related_name='transit_stops')
    position = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    arrival = models.DateTimeField()
    departure = models.DateTimeField()

    class Meta:
        ordering = ['position', 'id']
        constraints = [
            models.CheckConstraint(condition=Q(position__gte=1), name='transit_position_positive'),
            models.UniqueConstraint(fields=['flight', 'position'], name='unique_transit_position'),
            models.CheckConstraint(condition=Q(departure__gt=F('arrival')), name='transit_dates_order'),
        ]

    def clean(self):
        if not self.flight_id or not self.arrival or not self.departure:
            return
        if not self.flight.departure < self.arrival < self.departure < self.flight.arrival:
            raise ValidationError('Транзитная посадка должна быть внутри времени рейса.')
        if self.airport_id in [self.flight.route.origin_id, self.flight.route.destination_id]:
            raise ValidationError({'airport': 'Транзитный аэропорт должен отличаться от начального и конечного.'})
        stops = self.flight.stops.exclude(pk=self.pk)
        if stops.filter(position__lt=self.position, departure__gt=self.arrival).exists():
            raise ValidationError('Время посадки нарушает порядок предыдущих остановок.')
        if stops.filter(position__gt=self.position, arrival__lt=self.departure).exists():
            raise ValidationError('Время посадки нарушает порядок следующих остановок.')


class FlightClearance(models.Model):
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name='clearances')
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name='clearances')
    approved = models.BooleanField(default=False)
    checked_at = models.DateTimeField(default=timezone.now)
    note = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(fields=['flight', 'employee'], name='unique_flight_clearance')]

    def clean(self):
        if self.flight_id and self.employee_id:
            if not self.flight.crew.employees.filter(pk=self.employee_id).exists():
                raise ValidationError({'employee': 'Сотрудник не входит в экипаж рейса.'})
