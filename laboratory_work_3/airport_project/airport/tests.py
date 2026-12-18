from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import (
    Aircraft, AircraftType, Airline, Airport, Crew, CrewMember, Employee, Employment,
    Flight, FlightClearance, Route,
)


class AirportAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('fill_db', stdout=StringIO())
        cls.admin = get_user_model().objects.get(username='admin')
        cls.student = get_user_model().objects.get(username='student')

    def setUp(self):
        self.client.force_authenticate(self.admin)
        self.flight = Flight.objects.get(number='NW101')

    def test_registration_login_me_logout(self):
        self.client.force_authenticate(None)
        response = self.client.post('/auth/users/', {
            'username': 'new_student', 'password': 'NewAirport2026!',
            're_password': 'NewAirport2026!',
        })
        self.assertEqual(response.status_code, 201, response.data)
        self.assertFalse(get_user_model().objects.get(username='new_student').is_staff)
        response = self.client.post('/auth/token/login/', {'username': 'new_student', 'password': 'NewAirport2026!'})
        self.assertEqual(response.status_code, 200, response.data)
        self.client.credentials(HTTP_AUTHORIZATION='Token ' + response.data['auth_token'])
        self.assertEqual(self.client.get('/auth/users/me/').data['username'], 'new_student')
        self.assertEqual(self.client.post('/auth/token/logout/').status_code, 204)
        self.assertEqual(self.client.get('/api/airlines/').status_code, 401)

    def test_registration_cannot_grant_staff(self):
        self.client.force_authenticate(None)
        response = self.client.post('/auth/users/', {
            'username': 'attempt', 'password': 'AirportAttempt2026!',
            're_password': 'AirportAttempt2026!', 'is_staff': True, 'is_superuser': True,
        })
        self.assertEqual(response.status_code, 201, response.data)
        user = get_user_model().objects.get(username='attempt')
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_profile_email_update_cannot_grant_staff(self):
        self.assertTrue(self.client.get('/auth/users/me/').data['is_staff'])
        self.client.force_authenticate(self.student)
        response = self.client.patch('/auth/users/me/', {
            'email': 'updated@example.com', 'is_staff': True,
        })
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['email'], 'updated@example.com')
        self.assertFalse(response.data['is_staff'])
        self.assertEqual(self.client.get('/api/flights/').status_code, 403)

    def test_profile_password_change_requires_current_password(self):
        self.client.force_authenticate(self.student)
        path = '/auth/users/set_password/'
        new_password = 'NewStudentPassword2027!'
        response = self.client.post(path, {'current_password': 'incorrect', 'new_password': new_password})
        self.assertEqual(response.status_code, 400, response.data)
        response = self.client.post(path, {
            'current_password': 'AirportDemo2026!', 'new_password': new_password,
        })
        self.assertEqual(response.status_code, 204, response.data)
        self.client.force_authenticate(None)
        response = self.client.post('/auth/token/login/', {
            'username': 'student', 'password': new_password,
        })
        self.assertEqual(response.status_code, 200, response.data)

    def test_anonymous_denied(self):
        self.client.force_authenticate(None)
        for path in ['/api/airlines/', '/api/analytics/maintenance/', '/practice/skills/']:
            self.assertEqual(self.client.get(path).status_code, 401, path)

    def test_student_read_and_staff_write(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get('/api/aircraft/').status_code, 200)
        self.assertEqual(self.client.get('/api/reports/fleet/').status_code, 200)
        self.assertEqual(self.client.post('/api/airlines/', {'name': 'X', 'code': 'XX'}).status_code, 403)
        for path in ['/api/employees/', '/api/crews/', '/api/flights/', '/api/clearances/']:
            self.assertEqual(self.client.get(path).status_code, 403, path)

    def test_crud_all_resources(self):
        airline = Airline.objects.first()
        aircraft_type = AircraftType.objects.first()
        crew = Crew.objects.first()
        origin, destination = list(Airport.objects.all())[:2]
        employee = Employee.objects.first()
        day = timezone.now() + timedelta(days=40)
        cases = [
            ('airline', {'name': 'Тестовая компания', 'code': 'ZZ'}, {'name': 'Новая компания'}),
            ('aircrafttype', {'name': 'Test 200', 'manufacturer': 'Test', 'speed': 800}, {'speed': 900}),
            ('aircraft', {'registration': 'TEST-001', 'airline': airline.pk, 'aircraft_type': aircraft_type.pk, 'seats': 180}, {'status': 'maintenance'}),
            ('airport', {'code': 'TST', 'name': 'Тест', 'city': 'Город'}, {'city': 'Другой город'}),
            ('route', {'origin': destination.pk, 'destination': origin.pk, 'distance': 700}, {'distance': 750}),
            ('employee', {'full_name': 'Тестовый сотрудник', 'birth_date': '1990-01-01',
                          'education': 'Высшее', 'passport': 'TEST-EMPLOYEE'}, {'experience_years': 6}),
            ('crew', {'name': 'Тестовый экипаж'}, {'name': 'Новый экипаж'}),
            ('flight', {'number': 'TEST-1', 'route': self.flight.route_id, 'aircraft': self.flight.aircraft_id,
                        'crew': crew.pk, 'departure': day.isoformat(), 'arrival': (day + timedelta(hours=2)).isoformat()}, {'tickets_sold': 10}),
            ('transitstop', {'flight': self.flight.pk, 'airport': Airport.objects.get(code='GOJ').pk, 'position': 1,
                             'arrival': (self.flight.departure + timedelta(hours=1)).isoformat(),
                             'departure': (self.flight.departure + timedelta(hours=2)).isoformat()}, {'position': 2}),
            ('flightclearance', {'flight': Flight.objects.get(number='NW102').pk, 'employee': employee.pk, 'approved': True}, {'approved': False}),
        ]
        for basename, data, changes in cases:
            with self.subTest(resource=basename):
                listing = reverse(basename + '-list')
                response = self.client.post(listing, data, format='json')
                self.assertEqual(response.status_code, 201, response.data)
                detail = reverse(basename + '-detail', args=[response.data['id']])
                self.assertEqual(self.client.get(detail).status_code, 200)
                self.assertEqual(self.client.get(listing).status_code, 200)
                response = self.client.patch(detail, changes, format='json')
                self.assertEqual(response.status_code, 200, response.data)
                response = self.client.put(detail, data | changes, format='json')
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(self.client.delete(detail).status_code, 204)
        new_crew = Crew.objects.create(name='Crew for CRUD')
        path = '/api/crew-members/'
        response = self.client.post(path, {'crew': new_crew.pk, 'employee': employee.pk, 'role': 'captain'})
        self.assertEqual(response.status_code, 201, response.data)
        detail = path + str(response.data['id']) + '/'
        self.assertEqual(self.client.patch(detail, {'role': 'copilot'}).status_code, 200)
        self.assertEqual(self.client.get(detail).status_code, 200)
        self.assertEqual(self.client.delete(detail).status_code, 204)

    def test_nested_one_to_many_and_many_to_many(self):
        flight = Flight.objects.get(number='NW104')
        data = self.client.get(f'/api/flights/{flight.pk}/').data
        self.assertEqual(data['stops'][0]['airport_details']['code'], 'GOJ')
        self.assertEqual(len(data['crew_details']['employees']), 4)
        self.assertEqual(data['crew_details']['memberships'][0]['role'], 'captain')
        self.assertIn('passport', data['crew_details']['employees'][0])

    def test_flight_list_does_not_repeat_staff_queries(self):
        with CaptureQueriesContext(connection) as one_queries:
            one = self.client.get('/api/flights/?search=NW101')
        with CaptureQueriesContext(connection) as all_queries:
            all_flights = self.client.get('/api/flights/')
        self.assertEqual(one.status_code, 200)
        self.assertEqual(all_flights.status_code, 200)
        self.assertEqual(one.data['count'], 1)
        self.assertEqual(all_flights.data['count'], 6)
        self.assertLessEqual(len(all_queries), len(one_queries) + 2)

    def test_flight_capacity_and_dates(self):
        path = f'/api/flights/{self.flight.pk}/'
        for body in [{'tickets_sold': 190}, {'tickets_sold': -1}, {'arrival': self.flight.departure.isoformat()}]:
            self.assertEqual(self.client.patch(path, body).status_code, 400, body)

    def test_flight_overlap(self):
        response = self.client.post('/api/flights/', {
            'number': 'OVERLAP', 'route': self.flight.route_id, 'aircraft': self.flight.aircraft_id,
            'crew': self.flight.crew_id, 'departure': self.flight.departure.isoformat(),
            'arrival': self.flight.arrival.isoformat(),
        })
        self.assertEqual(response.status_code, 400, response.data)

    def test_shared_employee_overlap(self):
        crew = Crew.objects.create(name='Shared employee')
        CrewMember.objects.create(crew=crew, employee=self.flight.crew.employees.first(), role='captain')
        plane = Aircraft.objects.get(registration='DEMO-320')
        response = self.client.post('/api/flights/', {
            'number': 'OVERLAP', 'route': self.flight.route_id, 'aircraft': plane.pk, 'crew': crew.pk,
            'departure': self.flight.departure.isoformat(), 'arrival': self.flight.arrival.isoformat(),
        })
        self.assertEqual(response.status_code, 400, response.data)

    def test_transit_validation_and_flight_reschedule(self):
        flight = Flight.objects.get(number='NW104')
        stop = flight.stops.first()
        self.assertEqual(self.client.patch(f'/api/transit-stops/{stop.pk}/', {
            'arrival': flight.departure.isoformat(),
        }).status_code, 400)
        self.assertEqual(self.client.patch(f'/api/transit-stops/{stop.pk}/', {
            'airport': flight.route.origin_id,
        }).status_code, 400)
        self.assertEqual(self.client.patch(f'/api/flights/{flight.pk}/', {
            'arrival': stop.departure.isoformat(),
        }).status_code, 400)
        self.assertEqual(self.client.patch(f'/api/routes/{flight.route_id}/', {
            'origin': Airport.objects.get(code='GOJ').pk,
        }).status_code, 400)

    def test_dispatch_and_complete(self):
        path = f'/api/flights/{self.flight.pk}/'
        self.assertEqual(self.client.post(path + 'dispatch/').status_code, 200)
        self.assertEqual(self.client.post(path + 'dispatch/').status_code, 400)
        self.assertEqual(self.client.patch(path, {'tickets_sold': 1}).status_code, 400)
        clearance = self.flight.clearances.first()
        self.assertEqual(self.client.patch(f'/api/clearances/{clearance.pk}/', {'approved': False}).status_code, 400)
        self.assertEqual(self.client.delete(path).status_code, 400)
        self.assertEqual(self.client.post(path + 'complete/').status_code, 200)
        self.assertEqual(self.client.post(path + 'complete/').status_code, 400)

    def test_dispatch_without_clearance(self):
        self.flight.clearances.first().delete()
        self.assertEqual(self.client.post(f'/api/flights/{self.flight.pk}/dispatch/').status_code, 400)

    def test_dispatch_unapproved_clearance(self):
        self.flight.clearances.update(approved=False)
        self.assertEqual(self.client.post(f'/api/flights/{self.flight.pk}/dispatch/').status_code, 400)

    def test_dispatch_maintenance(self):
        Aircraft.objects.filter(pk=self.flight.aircraft_id).update(status='maintenance')
        self.assertEqual(self.client.post(f'/api/flights/{self.flight.pk}/dispatch/').status_code, 400)

    def test_dispatch_missing_crew_role(self):
        self.flight.crew.memberships.filter(role='navigator').delete()
        self.assertEqual(self.client.post(f'/api/flights/{self.flight.pk}/dispatch/').status_code, 400)

    def test_dispatch_dismissed_employee(self):
        employee = self.flight.crew.employees.first()
        employment = employee.employments.get()
        employment.dismissed_at = timezone.localdate()
        employment.save()
        self.assertEqual(self.client.post(f'/api/flights/{self.flight.pk}/dispatch/').status_code, 400)

    def test_cancel_releases_schedule(self):
        path = f'/api/flights/{self.flight.pk}/cancel/'
        self.assertEqual(self.client.post(path).status_code, 200)
        self.assertEqual(self.client.post(path).status_code, 400)
        response = self.client.post('/api/flights/', {
            'number': 'REPLACEMENT', 'route': self.flight.route_id, 'aircraft': self.flight.aircraft_id,
            'crew': self.flight.crew_id, 'departure': self.flight.departure.isoformat(), 'arrival': self.flight.arrival.isoformat(),
        })
        self.assertEqual(response.status_code, 201, response.data)
        free = self.client.get(f'/api/analytics/flights/{self.flight.pk}/free-seats/').data
        self.assertFalse(free['available'])

    def test_clearance_for_nonmember(self):
        response = self.client.post('/api/clearances/', {
            'flight': self.flight.pk, 'employee': Employee.objects.get(passport='DEMO-PASSPORT-5').pk,
            'approved': True,
        })
        self.assertEqual(response.status_code, 400, response.data)

    def test_aircraft_capacity_update(self):
        self.assertEqual(self.client.patch(f'/api/aircraft/{self.flight.aircraft_id}/', {'seats': 1}).status_code, 400)

    def test_crew_history_and_clearances_protected(self):
        membership = self.flight.crew.memberships.first()
        self.assertEqual(self.client.delete(f'/api/crew-members/{membership.pk}/').status_code, 400)
        self.client.post(f'/api/flights/{self.flight.pk}/dispatch/')
        self.assertEqual(self.client.patch(f'/api/crew-members/{membership.pk}/', {'role': 'attendant'}).status_code, 400)

    def test_employee_dismissal_and_dates(self):
        employee = Employee.objects.get(passport='DEMO-PASSPORT-5')
        path = f'/api/employees/{employee.pk}/'
        self.assertEqual(self.client.post(path + 'dismiss/', {'dismissed_at': '1900-01-01'}).status_code, 400)
        self.assertEqual(self.client.post(path + 'dismiss/').status_code, 200)
        self.assertEqual(self.client.post(path + 'dismiss/').status_code, 400)
        self.assertEqual(self.client.patch(path, {'birth_date': '2999-01-01'}).status_code, 400)

    def test_protected_delete_and_unique_constraints(self):
        self.assertEqual(self.client.delete(f'/api/aircraft/{self.flight.aircraft_id}/').status_code, 409)
        self.assertEqual(self.client.post('/api/airlines/', {'name': 'Another owner', 'code': 'AO', 'is_airport_owner': True}).status_code, 400)
        self.assertEqual(self.client.get('/api/airlines/').status_code, 200)
        origin = Airport.objects.first()
        self.assertEqual(self.client.post('/api/routes/', {'origin': origin.pk, 'destination': origin.pk, 'distance': 10}).status_code, 400)

    def test_popular_type(self):
        response = self.client.get('/api/analytics/popular-type/', {'route_id': self.flight.route_id})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['results'][0]['aircraft__aircraft_type__name'], 'Boeing 737-800')
        self.assertEqual(response.data['results'][0]['flights_count'], 3)
        self.assertEqual(self.client.get('/api/analytics/popular-type/').status_code, 400)
        self.assertEqual(self.client.get('/api/analytics/popular-type/?route_id=999999').status_code, 404)

    def test_popular_type_tie_empty_and_cancelled(self):
        route = Route.objects.get(origin__code='LED', destination__code='KZN')
        target = Flight.objects.get(number='NW106')
        target.route = route
        target.save()
        response = self.client.get('/api/analytics/popular-type/', {'route_id': route.pk})
        self.assertEqual(len(response.data['results']), 2)
        Flight.objects.filter(route=route).update(status='cancelled')
        self.assertEqual(self.client.get('/api/analytics/popular-type/', {'route_id': route.pk}).data['results'], [])

    def test_low_occupancy_strict_threshold(self):
        route_id = Flight.objects.get(number='NW105').route_id
        response = self.client.get('/api/analytics/low-occupancy/?threshold=30')
        ids = {row['id'] for row in response.data['results']}
        self.assertNotIn(route_id, ids)
        self.assertIn(self.flight.route_id, ids)
        response = self.client.get('/api/analytics/low-occupancy/?threshold=31')
        self.assertIn(route_id, {row['id'] for row in response.data['results']})
        for value in ['-1', '101', 'NaN', 'inf', 'abc', '']:
            self.assertEqual(self.client.get('/api/analytics/low-occupancy/', {'threshold': value}).status_code, 400, value)

    def test_free_seats(self):
        response = self.client.get(f'/api/analytics/flights/{self.flight.pk}/free-seats/')
        self.assertEqual(response.data['free_seats'], 39)
        self.assertTrue(response.data['available'])
        full = Flight.objects.get(number='NW106')
        self.assertFalse(self.client.get(f'/api/analytics/flights/{full.pk}/free-seats/').data['available'])

    def test_maintenance_and_active_employees(self):
        self.assertEqual(self.client.get('/api/analytics/maintenance/').data['count'], 1)
        owner = Airline.objects.get(is_airport_owner=True)
        response = self.client.get('/api/analytics/employees/')
        self.assertEqual(next(row for row in response.data if row['id'] == owner.pk)['employees_count'], 4)
        self.assertEqual(self.client.get('/api/analytics/maintenance/?airline_id=bad').status_code, 400)

    def test_fleet_report(self):
        response = self.client.get('/api/reports/fleet/')
        self.assertEqual(response.data['total_aircraft'], 3)
        counts = {row['name']: row['aircraft_count'] for row in response.data['types']}
        self.assertEqual(counts, {'Airbus A320': 1, 'Boeing 737-800': 2})

    def test_seed_preserves_existing_password(self):
        self.admin.set_password('Changed2026!')
        self.admin.save()
        counts = [Airline.objects.count(), Flight.objects.count(), Employee.objects.count()]
        call_command('fill_db', stdout=StringIO())
        self.assertEqual(counts, [Airline.objects.count(), Flight.objects.count(), Employee.objects.count()])
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.check_password('Changed2026!'))
