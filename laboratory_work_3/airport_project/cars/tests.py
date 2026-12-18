from io import StringIO
import json
from datetime import date

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase

from .models import Car, License, Owner, Ownership


class ORMPracticeTests(TestCase):
    def test_all_queries_and_idempotent_population(self):
        output = StringIO()
        call_command('practice_orm', stdout=output)
        result = json.loads(output.getvalue())
        self.assertEqual(Owner.objects.count(), 7)
        self.assertEqual(Car.objects.count(), 6)
        self.assertEqual(License.objects.count(), 7)
        self.assertEqual(Ownership.objects.count(), 13)
        for owner in Owner.objects.all():
            self.assertTrue(1 <= owner.cars.count() <= 3)
            self.assertIsNotNone(owner.license)
        self.assertEqual(len(result['2. Фильтрация']['Toyota']), 2)
        self.assertEqual(len(result['2. Фильтрация']['Олег']), 2)
        self.assertEqual(result['3. Агрегация']['Самое старое удостоверение']['oldest'], '2000-06-01')
        self.assertEqual(sum(row['count'] for row in result['3. Агрегация']['Машины каждой марки']), 6)
        call_command('practice_orm', stdout=StringIO())
        self.assertEqual(Ownership.objects.count(), 13)

    def test_repeat_ownership_preserves_previous_period(self):
        call_command('practice_orm', stdout=StringIO())
        first = Ownership.objects.first()
        dates = first.date_from, first.date_to
        second = Ownership.objects.create(owner=first.owner, car=first.car, date_from=date(2025, 1, 1))
        second.full_clean()
        self.assertNotEqual(first.pk, second.pk)
        first.refresh_from_db()
        self.assertEqual((first.date_from, first.date_to), dates)

    def test_license_is_one_to_one(self):
        call_command('practice_orm', stdout=StringIO())
        owner = Owner.objects.first()
        with self.assertRaises(IntegrityError), transaction.atomic():
            License.objects.create(owner=owner, number='DUPLICATE-OWNER', issued_at=date(2020, 1, 1))

    def test_ownership_dates_checked_by_database(self):
        call_command('practice_orm', stdout=StringIO())
        ownership = Ownership.objects.first()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Ownership.objects.filter(pk=ownership.pk).update(date_to=date(1900, 1, 1))
