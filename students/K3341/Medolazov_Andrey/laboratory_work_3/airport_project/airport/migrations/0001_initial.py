import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Airport',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('code', models.CharField(max_length=3, unique=True)),
                ('name', models.CharField(max_length=150)),
                ('city', models.CharField(max_length=100)),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Crew',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='AircraftType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('manufacturer', models.CharField(max_length=100)),
                ('seats', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ('speed', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
            ],
            options={
                'ordering': ['id'],
                'constraints': [models.CheckConstraint(condition=models.Q(('seats__gte', 1)), name='aircraft_type_seats_positive'), models.CheckConstraint(condition=models.Q(('speed__gte', 1)), name='aircraft_type_speed_positive')],
            },
        ),
        migrations.CreateModel(
            name='Airline',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, unique=True)),
                ('code', models.CharField(max_length=3, unique=True)),
                ('is_airport_owner', models.BooleanField(default=False)),
            ],
            options={
                'ordering': ['id'],
                'constraints': [models.UniqueConstraint(condition=models.Q(('is_airport_owner', True)), fields=('is_airport_owner',), name='one_airport_owner')],
            },
        ),
        migrations.CreateModel(
            name='Aircraft',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('registration', models.CharField(max_length=20, unique=True)),
                ('status', models.CharField(choices=[('ready', 'Исправен'), ('maintenance', 'В ремонте')], default='ready', max_length=15)),
                ('aircraft_type', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='aircraft', to='airport.aircrafttype')),
                ('airline', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='aircraft', to='airport.airline')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Employee',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('full_name', models.CharField(max_length=200)),
                ('birth_date', models.DateField()),
                ('education', models.CharField(max_length=200)),
                ('experience_years', models.PositiveSmallIntegerField(default=0)),
                ('passport', models.CharField(max_length=30, unique=True)),
                ('hired_at', models.DateField(default=django.utils.timezone.localdate)),
                ('dismissed_at', models.DateField(blank=True, null=True)),
                ('airline', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='employees', to='airport.airline')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='CrewMember',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('role', models.CharField(choices=[('captain', 'Командир'), ('copilot', 'Второй пилот'), ('navigator', 'Штурман'), ('attendant', 'Бортпроводник')], max_length=15)),
                ('crew', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='memberships', to='airport.crew')),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='memberships', to='airport.employee')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.AddField(
            model_name='crew',
            name='employees',
            field=models.ManyToManyField(related_name='crews', through='airport.CrewMember', to='airport.employee'),
        ),
        migrations.CreateModel(
            name='Flight',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('number', models.CharField(max_length=20)),
                ('departure', models.DateTimeField()),
                ('arrival', models.DateTimeField()),
                ('tickets_sold', models.PositiveSmallIntegerField(default=0)),
                ('status', models.CharField(choices=[('planned', 'Запланирован'), ('departed', 'Вылетел'), ('completed', 'Завершён'), ('cancelled', 'Отменён')], default='planned', max_length=15)),
                ('aircraft', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='flights', to='airport.aircraft')),
                ('crew', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='flights', to='airport.crew')),
            ],
            options={
                'ordering': ['departure', 'id'],
            },
        ),
        migrations.CreateModel(
            name='FlightClearance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('approved', models.BooleanField(default=False)),
                ('checked_at', models.DateTimeField(default=django.utils.timezone.now)),
                ('note', models.CharField(blank=True, max_length=300)),
                ('employee', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='clearances', to='airport.employee')),
                ('flight', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='clearances', to='airport.flight')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.CreateModel(
            name='Route',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('distance', models.PositiveIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ('destination', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='incoming_routes', to='airport.airport')),
                ('origin', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='outgoing_routes', to='airport.airport')),
            ],
            options={
                'ordering': ['id'],
            },
        ),
        migrations.AddField(
            model_name='flight',
            name='route',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='flights', to='airport.route'),
        ),
        migrations.CreateModel(
            name='TransitStop',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('position', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
                ('arrival', models.DateTimeField()),
                ('departure', models.DateTimeField()),
                ('airport', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transit_stops', to='airport.airport')),
                ('flight', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='stops', to='airport.flight')),
            ],
            options={
                'ordering': ['position', 'id'],
            },
        ),
        migrations.AddConstraint(
            model_name='employee',
            constraint=models.CheckConstraint(condition=models.Q(('dismissed_at__isnull', True), ('dismissed_at__gte', models.F('hired_at')), _connector='OR'), name='employee_employment_dates'),
        ),
        migrations.AddConstraint(
            model_name='crewmember',
            constraint=models.UniqueConstraint(fields=('crew', 'employee'), name='unique_crew_employee'),
        ),
        migrations.AddConstraint(
            model_name='crewmember',
            constraint=models.UniqueConstraint(condition=models.Q(('role', 'attendant'), _negated=True), fields=('crew', 'role'), name='unique_crew_officer'),
        ),
        migrations.AddConstraint(
            model_name='flightclearance',
            constraint=models.UniqueConstraint(fields=('flight', 'employee'), name='unique_flight_clearance'),
        ),
        migrations.AddConstraint(
            model_name='route',
            constraint=models.UniqueConstraint(fields=('origin', 'destination'), name='unique_route'),
        ),
        migrations.AddConstraint(
            model_name='route',
            constraint=models.CheckConstraint(condition=models.Q(('origin', models.F('destination')), _negated=True), name='different_route_airports'),
        ),
        migrations.AddConstraint(
            model_name='route',
            constraint=models.CheckConstraint(condition=models.Q(('distance__gte', 1)), name='route_distance_positive'),
        ),
        migrations.AddConstraint(
            model_name='flight',
            constraint=models.UniqueConstraint(fields=('number', 'departure'), name='unique_flight_departure'),
        ),
        migrations.AddConstraint(
            model_name='flight',
            constraint=models.CheckConstraint(condition=models.Q(('arrival__gt', models.F('departure'))), name='flight_dates_order'),
        ),
        migrations.AddConstraint(
            model_name='transitstop',
            constraint=models.UniqueConstraint(fields=('flight', 'position'), name='unique_transit_position'),
        ),
        migrations.AddConstraint(
            model_name='transitstop',
            constraint=models.CheckConstraint(condition=models.Q(('departure__gt', models.F('arrival'))), name='transit_dates_order'),
        ),
    ]