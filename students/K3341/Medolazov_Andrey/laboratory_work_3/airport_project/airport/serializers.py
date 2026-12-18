from copy import copy

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import Q
from djoser.serializers import UserSerializer
from rest_framework import serializers

from .models import (
    Aircraft, AircraftType, Airline, Airport, Crew, CrewMember, Employee, Employment,
    Flight, FlightClearance, Route, TransitStop,
)


class CurrentUserSerializer(UserSerializer):
    class Meta(UserSerializer.Meta):
        fields = UserSerializer.Meta.fields + ('is_staff',)
        read_only_fields = UserSerializer.Meta.read_only_fields + ('is_staff',)


class ValidatedModelSerializer(serializers.ModelSerializer):
    def validate(self, attrs):
        instance = copy(self.instance) if self.instance else self.Meta.model()
        for key, value in attrs.items():
            setattr(instance, key, value)
        try:
            instance.full_clean(validate_unique=False, validate_constraints=False)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(
                exc.message_dict if hasattr(exc, 'message_dict') else exc.messages
            )
        return attrs


class AirlineSerializer(ValidatedModelSerializer):
    class Meta:
        model = Airline
        fields = '__all__'


class AircraftTypeSerializer(ValidatedModelSerializer):
    class Meta:
        model = AircraftType
        fields = '__all__'

class AircraftSerializer(ValidatedModelSerializer):
    type_details = AircraftTypeSerializer(source='aircraft_type', read_only=True)
    airline_details = AirlineSerializer(source='airline', read_only=True)

    class Meta:
        model = Aircraft
        fields = '__all__'

    def validate(self, attrs):
        if self.instance and 'seats' in attrs:
            if self.instance.flights.filter(tickets_sold__gt=attrs['seats']).exists():
                raise serializers.ValidationError({'seats': 'Вместимость меньше числа проданных билетов.'})
        if self.instance and attrs.get('status') == 'maintenance':
            if self.instance.flights.filter(status='departed').exists():
                raise serializers.ValidationError({'status': 'Самолёт сейчас выполняет рейс.'})
        return super().validate(attrs)


class AirportSerializer(ValidatedModelSerializer):
    class Meta:
        model = Airport
        fields = '__all__'


class RouteSerializer(ValidatedModelSerializer):
    origin_details = AirportSerializer(source='origin', read_only=True)
    destination_details = AirportSerializer(source='destination', read_only=True)

    class Meta:
        model = Route
        fields = '__all__'

    def validate(self, attrs):
        if self.instance and self.instance.flights.exists():
            for field in ['origin', 'destination']:
                if field in attrs and attrs[field].pk != getattr(self.instance, field + '_id'):
                    raise serializers.ValidationError('Маршрут уже используется в рейсах. Создайте новый маршрут.')
        return super().validate(attrs)


class EmploymentSerializer(ValidatedModelSerializer):
    class Meta:
        model = Employment
        fields = '__all__'

    def validate(self, attrs):
        employee = attrs.get('employee', getattr(self.instance, 'employee', None))
        Employee.objects.select_for_update().get(pk=employee.pk)
        return super().validate(attrs)


class EmployeeSerializer(ValidatedModelSerializer):
    age = serializers.IntegerField(read_only=True)
    username = serializers.CharField(source='user.username', read_only=True, allow_null=True)
    employments = EmploymentSerializer(many=True, read_only=True)

    class Meta:
        model = Employee
        fields = '__all__'


class CrewMemberSerializer(ValidatedModelSerializer):
    employee_details = EmployeeSerializer(source='employee', read_only=True)

    class Meta:
        model = CrewMember
        fields = '__all__'

    def validate(self, attrs):
        crew = attrs.get('crew', getattr(self.instance, 'crew', None))
        employee = attrs.get('employee', getattr(self.instance, 'employee', None))
        crews = {crew.pk}
        if self.instance:
            crews.add(self.instance.crew_id)
        list(Crew.objects.select_for_update().filter(pk__in=crews).order_by('pk'))
        Employee.objects.select_for_update().get(pk=employee.pk)
        if Flight.objects.filter(crew_id__in=crews, status__in=['departed', 'completed']).exists():
            raise serializers.ValidationError('Состав экипажа уже использован в выполненном рейсе. Создайте новый экипаж.')
        if self.instance and (crew.pk != self.instance.crew_id or employee.pk != self.instance.employee_id):
            if self.instance.employee.clearances.filter(flight__crew=self.instance.crew).exists():
                raise serializers.ValidationError('Сначала удалите допуски прежнего участника экипажа.')
        for flight in crew.flights.exclude(status='cancelled'):
            if Flight.objects.filter(
                crew__employees=employee, departure__lt=flight.arrival, arrival__gt=flight.departure,
            ).exclude(crew=crew).exclude(status='cancelled').exists():
                raise serializers.ValidationError('Сотрудник уже занят в другом экипаже в это время.')
        return super().validate(attrs)


class CrewSerializer(ValidatedModelSerializer):
    employees = EmployeeSerializer(many=True, read_only=True)
    memberships = CrewMemberSerializer(many=True, read_only=True)

    class Meta:
        model = Crew
        fields = ['id', 'name', 'employees', 'memberships']


class TransitStopSerializer(ValidatedModelSerializer):
    airport_details = AirportSerializer(source='airport', read_only=True)

    class Meta:
        model = TransitStop
        fields = '__all__'

    def validate(self, attrs):
        flight = attrs.get('flight', getattr(self.instance, 'flight', None))
        Flight.objects.select_for_update().get(pk=flight.pk)
        if flight.status != 'planned' or (self.instance and self.instance.flight.status != 'planned'):
            raise serializers.ValidationError('Посадки можно менять только у запланированного рейса.')
        return super().validate(attrs)


class FlightClearanceSerializer(ValidatedModelSerializer):
    class Meta:
        model = FlightClearance
        fields = '__all__'

    def validate(self, attrs):
        flight = attrs.get('flight', getattr(self.instance, 'flight', None))
        Flight.objects.select_for_update().get(pk=flight.pk)
        if flight.status != 'planned' or (self.instance and self.instance.flight.status != 'planned'):
            raise serializers.ValidationError('Допуски можно менять только до вылета.')
        return super().validate(attrs)


class FlightSerializer(ValidatedModelSerializer):
    route_details = RouteSerializer(source='route', read_only=True)
    aircraft_details = AircraftSerializer(source='aircraft', read_only=True)
    crew_details = CrewSerializer(source='crew', read_only=True)
    stops = TransitStopSerializer(many=True, read_only=True)
    clearances = FlightClearanceSerializer(many=True, read_only=True)
    free_seats = serializers.SerializerMethodField()
    occupancy_percent = serializers.SerializerMethodField()

    class Meta:
        model = Flight
        fields = '__all__'
        read_only_fields = ['status']

    def get_free_seats(self, obj):
        return obj.aircraft.seats - obj.tickets_sold

    def get_occupancy_percent(self, obj):
        return round(obj.tickets_sold * 100 / obj.aircraft.seats, 2)

    def validate(self, attrs):
        if self.instance and self.instance.status != 'planned':
            raise serializers.ValidationError('Изменять можно только запланированный рейс.')
        aircraft = attrs.get('aircraft', getattr(self.instance, 'aircraft', None))
        crew = attrs.get('crew', getattr(self.instance, 'crew', None))
        Aircraft.objects.select_for_update().get(pk=aircraft.pk)
        Crew.objects.select_for_update().get(pk=crew.pk)
        list(Employee.objects.select_for_update().filter(crews=crew).order_by('pk'))
        if self.instance:
            departure = attrs.get('departure', self.instance.departure)
            arrival = attrs.get('arrival', self.instance.arrival)
            route = attrs.get('route', self.instance.route)
            if self.instance.stops.filter(Q(arrival__lte=departure) | Q(departure__gte=arrival)).exists():
                raise serializers.ValidationError('Существующие посадки выходят за новое время рейса.')
            if self.instance.stops.filter(airport_id__in=[route.origin_id, route.destination_id]).exists():
                raise serializers.ValidationError('Транзитная посадка совпадает с аэропортом маршрута.')
            if crew.pk != self.instance.crew_id and self.instance.clearances.exists():
                raise serializers.ValidationError({'crew': 'Сначала удалите допуски прежнего экипажа.'})
        return super().validate(attrs)
