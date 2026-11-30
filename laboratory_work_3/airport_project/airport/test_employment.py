from datetime import timedelta
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Aircraft, Airline, Employee, Employment


class EmploymentTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('fill_db', stdout=StringIO())

    def setUp(self):
        self.client.force_authenticate(get_user_model().objects.get(username='admin'))
        self.employee = Employee.objects.get(passport='DEMO-PASSPORT-5')
        self.period = self.employee.employments.get()
        self.today = timezone.localdate()
        self.owner = Airline.objects.get(is_airport_owner=True)

    def test_rehire_keeps_previous_company_and_dates(self):
        old_company = self.period.airline_id
        response = self.client.post(f'/api/employees/{self.employee.pk}/dismiss/')
        self.assertEqual(response.status_code, 200, response.data)
        response = self.client.post('/api/employments/', {
            'employee': self.employee.pk, 'airline': self.owner.pk, 'hired_at': self.today.isoformat(),
        })
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(self.employee.employments.count(), 2)
        self.period.refresh_from_db()
        self.assertEqual(self.period.dismissed_at, self.today)
        self.assertEqual(self.period.airline_id, old_company)
        counts = self.client.get('/api/analytics/employees/').data
        self.assertEqual(next(row['employees_count'] for row in counts if row['id'] == self.owner.pk), 5)
        self.assertEqual(next(row['employees_count'] for row in counts if row['id'] == old_company), 0)

    def test_overlap_rejected_by_api_and_database(self):
        self.client.post(f'/api/employees/{self.employee.pk}/dismiss/')
        payload = {'employee': self.employee.pk, 'airline': self.owner.pk, 'hired_at': '2021-01-01', 'dismissed_at': '2022-01-01'}
        self.assertEqual(self.client.post('/api/employments/', payload).status_code, 400)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Employment.objects.create(employee=self.employee, airline=self.owner, hired_at='2021-01-01', dismissed_at='2022-01-01')

    def test_closed_employment_cannot_be_rewritten_or_deleted(self):
        self.client.post(f'/api/employees/{self.employee.pk}/dismiss/')
        path = f'/api/employments/{self.period.pk}/'
        self.assertEqual(self.client.patch(path, {'dismissed_at': None}, format='json').status_code, 400)
        self.assertEqual(self.client.patch(path, {'airline': self.owner.pk}).status_code, 400)
        self.assertEqual(self.client.delete(path).status_code, 400)

    def test_future_employment_does_not_inflate_current_count(self):
        self.client.post(f'/api/employees/{self.employee.pk}/dismiss/')
        response = self.client.post('/api/employments/', {
            'employee': self.employee.pk, 'airline': self.owner.pk,
            'hired_at': (self.today + timedelta(days=30)).isoformat(),
        })
        self.assertEqual(response.status_code, 201, response.data)
        counts = self.client.get('/api/analytics/employees/').data
        self.assertEqual(next(row['employees_count'] for row in counts if row['id'] == self.owner.pk), 4)

    def test_employee_account_can_only_read_own_profile(self):
        pilot = get_user_model().objects.get(username='pilot')
        self.client.force_authenticate(pilot)
        response = self.client.get('/api/employees/me/')
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data['user'], pilot.pk)
        self.assertEqual(response.data['passport'], 'DEMO-PASSPORT-1')
        self.assertEqual(self.client.get('/api/employees/').status_code, 403)
        self.assertEqual(self.client.get(f'/api/employees/{self.employee.pk}/').status_code, 403)

    def test_account_cannot_be_assigned_to_two_employees(self):
        pilot = get_user_model().objects.get(username='pilot')
        self.assertEqual(self.client.patch(f'/api/employees/{self.employee.pk}/', {'user': pilot.pk}).status_code, 400)
        self.client.force_authenticate(get_user_model().objects.get(username='student'))
        self.assertEqual(self.client.get('/api/employees/me/').status_code, 404)

    def test_same_model_can_have_different_seat_configurations(self):
        plane = Aircraft.objects.get(registration='DEMO-320')
        other = Aircraft.objects.create(registration='DIFFERENT-CABIN', aircraft_type=plane.aircraft_type,
                                        airline=plane.airline, seats=150)
        other.full_clean()
        self.assertEqual(plane.aircraft_type_id, other.aircraft_type_id)
        self.assertEqual(plane.seats, 180)
        self.assertEqual(other.seats, 150)

    def test_employment_crud_for_unused_open_period(self):
        employee = Employee.objects.create(full_name='Тест', passport='EMP-CRUD', birth_date='1990-01-01', education='Высшее')
        response = self.client.post('/api/employments/', {'employee': employee.pk, 'airline': self.owner.pk, 'hired_at': '2020-01-01'})
        self.assertEqual(response.status_code, 201, response.data)
        path = f"/api/employments/{response.data['id']}/"
        self.assertEqual(self.client.get(path).status_code, 200)
        self.assertEqual(self.client.get('/api/employments/').status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 204)
