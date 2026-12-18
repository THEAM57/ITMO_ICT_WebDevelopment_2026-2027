from datetime import date, datetime, time, timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from airport.models import (
    Aircraft, AircraftType, Airline, Airport, Crew, CrewMember, Employee, Employment,
    Flight, FlightClearance, Route, TransitStop,
)
from warriors.models import Profession, Skill, SkillOfWarrior, Warrior


class Command(BaseCommand):
    help = 'Добавить демонстрационные данные аэропорта и практической 3.2 без удаления существующих'

    @transaction.atomic
    def handle(self, *args, **options):
        users = get_user_model()
        for username, staff in [('admin', True), ('student', False), ('pilot', False)]:
            user, created = users.objects.get_or_create(username=username, defaults={
                'email': f'{username}@example.com', 'is_staff': staff, 'is_superuser': staff,
            })
            if created:
                user.set_password('AirportDemo2026!')
                user.save()

        owner, _ = Airline.objects.get_or_create(code='NW', defaults={
            'name': 'Северные крылья', 'is_airport_owner': True,
        })
        other, _ = Airline.objects.get_or_create(code='VA', defaults={'name': 'Волга Авиа'})
        types = []
        for name, manufacturer, seats, speed in [
            ('Airbus A320', 'Airbus', 180, 840),
            ('Boeing 737-800', 'Boeing', 189, 850),
            ('Superjet 100', 'Яковлев', 100, 830),
        ]:
            aircraft_type, _ = AircraftType.objects.get_or_create(name=name, defaults={
                'manufacturer': manufacturer, 'speed': speed,
            })
            types.append(aircraft_type)
        aircraft = []
        for registration, type_index, airline, status in [
            ('DEMO-320', 0, owner, 'ready'), ('DEMO-737', 1, owner, 'ready'),
            ('DEMO-738', 1, owner, 'maintenance'), ('DEMO-100', 2, other, 'ready'),
        ]:
            plane, _ = Aircraft.objects.get_or_create(registration=registration, defaults={
                'aircraft_type': types[type_index], 'airline': airline, 'status': status,
                'seats': [180, 189, 100][type_index],
            })
            aircraft.append(plane)
        airports = []
        for code, name, city in [
            ('LED', 'Пулково', 'Санкт-Петербург'), ('SVO', 'Шереметьево', 'Москва'),
            ('KZN', 'Казань', 'Казань'), ('GOJ', 'Чкалов', 'Нижний Новгород'),
        ]:
            airport, _ = Airport.objects.get_or_create(code=code, defaults={'name': name, 'city': city})
            airports.append(airport)
        routes = []
        for origin, destination, distance in [(0, 1, 635), (0, 2, 1200), (1, 2, 720)]:
            route, _ = Route.objects.get_or_create(origin=airports[origin], destination=airports[destination], defaults={
                'distance': distance,
            })
            routes.append(route)
        crew, _ = Crew.objects.get_or_create(name='Учебный экипаж 1')
        for i, (full_name, role) in enumerate([
            ('Иванов Алексей Петрович', 'captain'), ('Петрова Анна Игоревна', 'copilot'),
            ('Соколов Дмитрий Олегович', 'navigator'), ('Орлова Елена Андреевна', 'attendant'),
        ]):
            employee, _ = Employee.objects.get_or_create(passport=f'DEMO-PASSPORT-{i + 1}', defaults={
                'full_name': full_name, 'birth_date': date(1985 + i, 5, 10),
                'education': 'Высшее авиационное', 'experience_years': 10 - i,
            })
            Employment.objects.get_or_create(employee=employee, hired_at=date(2018, 1, 1), defaults={'airline': owner})
            if i == 0 and employee.user_id is None and not Employee.objects.filter(user=users.objects.get(username='pilot')).exists():
                employee.user = users.objects.get(username='pilot')
                employee.save(update_fields=['user'])
            CrewMember.objects.get_or_create(crew=crew, employee=employee, defaults={'role': role})
        guest_employee, _ = Employee.objects.get_or_create(passport='DEMO-PASSPORT-5', defaults={
            'full_name': 'Волков Павел Сергеевич', 'birth_date': date(1990, 4, 3),
            'education': 'Среднее профессиональное', 'experience_years': 5,
        })
        Employment.objects.get_or_create(employee=guest_employee, hired_at=date(2020, 2, 1), defaults={'airline': other})
        former_employee, _ = Employee.objects.get_or_create(passport='DEMO-PASSPORT-6', defaults={
            'full_name': 'Смирнов Олег Викторович', 'birth_date': date(1980, 2, 15),
            'education': 'Высшее', 'experience_years': 20,
        })
        Employment.objects.get_or_create(employee=former_employee, hired_at=date(2010, 1, 1), defaults={
            'airline': owner, 'dismissed_at': timezone.localdate() - timedelta(days=10),
        })
        flights = []
        for i, (route_index, plane_index, tickets) in enumerate([
            (0, 1, 150), (0, 1, 50), (0, 0, 90), (1, 0, 180), (2, 3, 30), (0, 1, 189),
        ]):
            day = timezone.localdate() + timedelta(days=i + 1)
            departure = timezone.make_aware(datetime.combine(day, time(10)))
            flight = Flight.objects.filter(number=f'NW10{i + 1}').order_by('departure').first()
            if flight is None:
                flight = Flight.objects.create(
                    number=f'NW10{i + 1}', departure=departure, route=routes[route_index],
                    aircraft=aircraft[plane_index], crew=crew,
                    arrival=departure + timedelta(hours=4), tickets_sold=tickets,
                )
            flights.append(flight)
        TransitStop.objects.get_or_create(flight=flights[3], position=1, defaults={
            'airport': airports[3], 'arrival': flights[3].departure + timedelta(hours=1),
            'departure': flights[3].departure + timedelta(hours=2),
        })
        for employee in crew.employees.all():
            FlightClearance.objects.get_or_create(flight=flights[0], employee=employee, defaults={
                'approved': True, 'note': 'Учебный допуск',
            })

        profession, _ = Profession.objects.get_or_create(title='Программист', defaults={
            'description': 'Разрабатывает программы',
        })
        for i, (name, race, level) in enumerate([
            ('Алексей', 's', 10), ('Мария', 'd', 30), ('Олег', 't', 50),
        ]):
            warrior, _ = Warrior.objects.get_or_create(name=name, defaults={
                'race': race, 'level': level, 'profession': profession,
            })
            for title in ['Python', 'Django'][:i % 2 + 1]:
                skill, _ = Skill.objects.get_or_create(title=title)
                SkillOfWarrior.objects.get_or_create(warrior=warrior, skill=skill, defaults={'level': level})

        self.stdout.write(self.style.SUCCESS('Демонстрационные данные добавлены.'))
        self.stdout.write('Новые пользователи: admin, student и pilot. Пароль: AirportDemo2026!')
        self.stdout.write('Существующие пользователи, пароли и записи не изменяются.')
