from datetime import date
import json

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Count, Max, Min

from cars.models import Car, License, Owner, Ownership


class Command(BaseCommand):
    help = 'Создать данные и выполнить все задания практической 3.1'

    @transaction.atomic
    def handle(self, *args, **options):
        owners = []
        names = [
            ('Олег', 'Иванов'), ('Анна', 'Петрова'), ('Иван', 'Соколов'),
            ('Мария', 'Смирнова'), ('Олег', 'Волков'), ('Елена', 'Орлова'), ('Павел', 'Козлов'),
        ]
        for i, (first_name, last_name) in enumerate(names):
            owner, _ = Owner.objects.get_or_create(passport=f'DEMO-OWNER-{i + 1}', defaults={
                'first_name': first_name, 'last_name': last_name,
                'birth_date': date(1980 + i, 3, 10), 'address': f'Санкт-Петербург, Учебная ул., {i + 1}',
            })
            License.objects.get_or_create(owner=owner, defaults={
                'number': f'DEMO-LICENSE-{i + 1}', 'issued_at': date(2000 + i, 6, 1), 'category': 'B',
            })
            owners.append(owner)
        cars = []
        for i, (brand, model, color) in enumerate([
            ('Toyota', 'Camry', 'красный'), ('Toyota', 'Corolla', 'белый'),
            ('Kia', 'Rio', 'красный'), ('Lada', 'Vesta', 'серый'),
            ('BMW', '320', 'чёрный'), ('Skoda', 'Octavia', 'синий'),
        ]):
            car, _ = Car.objects.get_or_create(registration=f'DEMO-CAR-{i + 1}', defaults={
                'brand': brand, 'model': model, 'color': color,
            })
            cars.append(car)
        for i, owner in enumerate(owners):
            for j in range(i % 3 + 1):
                Ownership.objects.get_or_create(
                    owner=owner, car=cars[(i + j) % len(cars)], date_from=date(2010 + i, 1, 10 + j),
                    defaults={'date_to': date(2017 + i, 12, 1)},
                )

        owner_id = owners[0].pk
        result = {
            '1. Создание объектов': {
                'owners': list(Owner.objects.values('id', 'first_name', 'last_name')),
                'cars': list(Car.objects.values()),
                'licenses': list(License.objects.values()),
                'ownerships': list(Ownership.objects.values()),
            },
            '2. Фильтрация': {
                'Toyota': list(Car.objects.filter(brand='Toyota').values()),
                'Олег': list(Owner.objects.filter(first_name='Олег').values('id', 'first_name', 'last_name')),
                'Удостоверение по id владельца': str(License.objects.get(owner_id=owner_id)),
                'Владельцы красных машин': list(Owner.objects.filter(cars__color='красный').distinct().values('id', 'last_name')),
                'Владение с 2010 года': list(Owner.objects.filter(ownerships__date_from__year=2010).distinct().values('id', 'last_name')),
            },
            '3. Агрегация': {
                'Самое старое удостоверение': License.objects.aggregate(oldest=Min('issued_at')),
                'Последняя дата владения Toyota Camry': Ownership.objects.filter(
                    car__brand='Toyota', car__model='Camry',
                ).aggregate(latest=Max('date_to')),
                'Количество машин у владельцев': list(Owner.objects.annotate(
                    cars_count=Count('cars', distinct=True),
                ).values('id', 'last_name', 'cars_count')),
                'Машины каждой марки': list(Car.objects.order_by().values('brand').annotate(count=Count('id')).order_by('brand')),
                'Порядок по выдаче удостоверения': list(Owner.objects.order_by(
                    'license__issued_at', 'id',
                ).distinct().values('id', 'last_name', 'license__issued_at')),
            },
        }
        self.stdout.write(json.dumps(result, ensure_ascii=False, indent=2, default=str))
