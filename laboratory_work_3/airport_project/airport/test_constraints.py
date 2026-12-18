from datetime import timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from rest_framework.test import APITestCase

from .models import Aircraft, AircraftType, CrewMember, Employee, Flight, TransitStop


class ConstraintTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('fill_db', stdout=StringIO())
        cls.admin = get_user_model().objects.get(username='admin')

    def setUp(self):
        self.client.force_authenticate(self.admin)
        self.flight = Flight.objects.get(number='NW101')

    def complete_flight(self):
        path = f'/api/flights/{self.flight.pk}/'
        self.assertEqual(self.client.post(path + 'dispatch/').status_code, 200)
        self.assertEqual(self.client.post(path + 'complete/').status_code, 200)

    def test_completed_flight_keeps_capacity_and_occupancy(self):
        self.complete_flight()
        aircraft = self.flight.aircraft
        path = f'/api/aircraft/{aircraft.pk}/'
        before = self.client.get(f'/api/flights/{self.flight.pk}/').data
        response = self.client.patch(path, {'seats': 200})
        self.assertEqual(response.status_code, 400, response.data)
        after = self.client.get(f'/api/flights/{self.flight.pk}/').data
        self.assertEqual(before['occupancy_percent'], after['occupancy_percent'])
        self.assertEqual(before['free_seats'], after['free_seats'])
        self.assertEqual(self.client.patch(path, {'seats': aircraft.seats}).status_code, 200)

    def test_completed_flight_keeps_aircraft_type(self):
        self.complete_flight()
        replacement = AircraftType.objects.create(name='Other model', manufacturer='Other', speed=850)
        response = self.client.patch(f'/api/aircraft/{self.flight.aircraft_id}/', {'aircraft_type': replacement.pk})
        self.assertEqual(response.status_code, 400, response.data)
        self.flight.aircraft.refresh_from_db()
        self.assertNotEqual(self.flight.aircraft.aircraft_type_id, replacement.pk)

    def test_departed_flight_keeps_technical_characteristics(self):
        self.client.post(f'/api/flights/{self.flight.pk}/dispatch/')
        plane_type = self.flight.aircraft.aircraft_type
        for values in [{'speed': 900}, {'name': 'Other model'}, {'manufacturer': 'Other'}]:
            with self.subTest(values=values):
                response = self.client.patch(f'/api/aircraft-types/{plane_type.pk}/', values)
                self.assertEqual(response.status_code, 400, response.data)

    def test_planned_flight_allows_capacity_change_within_ticket_limit(self):
        response = self.client.patch(f'/api/aircraft/{self.flight.aircraft_id}/', {'seats': 200})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(self.client.get(f'/api/flights/{self.flight.pk}/').data['free_seats'], 50)

    def test_invalid_status_and_role_rejected_by_database(self):
        for model, key, field in [
            (Flight, self.flight.pk, 'status'),
            (Aircraft, self.flight.aircraft_id, 'status'),
            (CrewMember, self.flight.crew.memberships.first().pk, 'role'),
        ]:
            with self.subTest(model=model.__name__):
                with self.assertRaises(IntegrityError), transaction.atomic():
                    model.objects.filter(pk=key).update(**{field: 'unknown'})

    def test_zero_transit_position_rejected_by_database(self):
        stop = TransitStop.objects.first()
        with self.assertRaises(IntegrityError), transaction.atomic():
            TransitStop.objects.filter(pk=stop.pk).update(position=0)

    def test_repeated_flight_number_preserves_both_events(self):
        original_arrival = self.flight.arrival
        repeat = Flight.objects.create(
            number=self.flight.number, route=self.flight.route, aircraft=self.flight.aircraft,
            crew=self.flight.crew, departure=self.flight.departure + timedelta(days=100),
            arrival=self.flight.arrival + timedelta(days=100), tickets_sold=10,
        )
        repeat.full_clean()
        self.assertEqual(Flight.objects.filter(number=self.flight.number).count(), 2)
        self.flight.refresh_from_db()
        self.assertEqual(self.flight.arrival, original_arrival)

    def test_one_captain_and_multiple_attendants(self):
        person = Employee.objects.get(passport='DEMO-PASSPORT-5')
        with self.assertRaises(IntegrityError), transaction.atomic():
            CrewMember.objects.create(crew=self.flight.crew, employee=person, role='captain')
        CrewMember.objects.create(crew=self.flight.crew, employee=person, role='attendant')
        self.assertEqual(self.flight.crew.memberships.filter(role='attendant').count(), 2)

    def test_seed_on_later_day_preserves_schedule(self):
        before = list(Flight.objects.values_list('id', 'number', 'departure', 'arrival'))
        later = self.flight.departure.date() + timedelta(days=10)
        with patch('airport.management.commands.fill_db.timezone.localdate', return_value=later):
            call_command('fill_db', stdout=StringIO())
        self.assertEqual(before, list(Flight.objects.values_list('id', 'number', 'departure', 'arrival')))
