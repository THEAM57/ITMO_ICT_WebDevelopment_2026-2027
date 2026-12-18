import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from rest_framework.test import APIClient

from airport.models import Flight


class Command(BaseCommand):
    help = 'Сохранить реальные GET-ответы API для документации'

    def add_arguments(self, parser):
        parser.add_argument('--output', required=True)

    def handle(self, *args, **options):
        user = get_user_model().objects.filter(username='admin', is_staff=True).first()
        flight = Flight.objects.filter(number='NW101').first()
        transit_flight = Flight.objects.filter(number='NW104').first()
        if not user or not flight or not transit_flight:
            raise CommandError('Сначала выполните migrate и fill_db.')
        client = APIClient()
        client.force_authenticate(user=user)
        paths = [
            f'/api/flights/{transit_flight.pk}/',
            f'/api/crews/{flight.crew_id}/',
            f'/api/analytics/popular-type/?route_id={flight.route_id}',
            '/api/analytics/low-occupancy/?threshold=50',
            f'/api/analytics/flights/{flight.pk}/free-seats/',
            '/api/analytics/maintenance/', '/api/analytics/employees/', '/api/reports/fleet/',
            '/practice/skills/', '/practice/warriors/professions/', '/practice/warriors/skills/',
        ]
        examples = []
        for path in paths:
            response = client.get(path, HTTP_HOST='localhost')
            if response.status_code != 200:
                raise CommandError(f'{path}: HTTP {response.status_code}')
            examples.append({'method': 'GET', 'path': path, 'status': response.status_code, 'body': response.data})
        output = Path(options['output'])
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps({
            'generated_at': timezone.localtime().isoformat(),
            'source': 'Django APIClient, PostgreSQL, демонстрационная база, администратор',
            'responses': examples,
        }, ensure_ascii=False, indent=2, default=str) + '\n')
        self.stdout.write(f'Сохранено ответов: {len(examples)}. Файл: {output}')
