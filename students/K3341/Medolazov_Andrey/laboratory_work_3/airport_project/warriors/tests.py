from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Profession, Skill, SkillOfWarrior, Warrior


class WarriorPracticeTests(APITestCase):
    def setUp(self):
        admin = get_user_model().objects.create_user('warrior_admin', is_staff=True)
        self.client.force_authenticate(admin)
        self.profession = Profession.objects.create(title='Разработчик', description='Пишет код')
        self.skill = Skill.objects.create(title='Python')
        self.warrior = Warrior.objects.create(name='Андрей', race='s', level=15, profession=self.profession)
        SkillOfWarrior.objects.create(warrior=self.warrior, skill=self.skill, level=10)

    def test_skill_api_view(self):
        self.assertEqual(self.client.get('/practice/skills/').data[0]['title'], 'Python')
        response = self.client.post('/practice/skills/', {'title': 'Django'})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.post('/practice/skills/', {'title': 'Django'}).status_code, 400)

    def test_profession_deletion_preserves_warrior_and_skills(self):
        self.profession.delete()
        self.warrior.refresh_from_db()
        self.assertIsNone(self.warrior.profession_id)
        self.assertEqual(self.warrior.skills.get().pk, self.skill.pk)

    def test_skill_deletion_preserves_warrior_and_profession(self):
        self.skill.delete()
        self.warrior.refresh_from_db()
        self.assertEqual(self.warrior.profession_id, self.profession.pk)
        self.assertEqual(self.warrior.skill_levels.count(), 0)

    def test_nested_lists_and_detail(self):
        response = self.client.get('/practice/warriors/professions/')
        self.assertEqual(response.data['results'][0]['profession']['title'], 'Разработчик')
        response = self.client.get('/practice/warriors/skills/')
        self.assertEqual(response.data['results'][0]['skills'][0]['title'], 'Python')
        response = self.client.get(f'/practice/warriors/{self.warrior.pk}/')
        self.assertEqual(response.data['profession_details']['title'], 'Разработчик')
        self.assertEqual(response.data['skill_levels'][0]['level'], 10)

    def test_warrior_create_update_delete(self):
        response = self.client.post('/practice/warriors/', {'name': 'Иван', 'race': 'd', 'level': 20})
        self.assertEqual(response.status_code, 201, response.data)
        path = f'/practice/warriors/{self.warrior.pk}/'
        self.assertEqual(self.client.put(path, {
            'name': 'Андрей', 'race': 't', 'level': 30, 'profession': self.profession.pk,
        }).status_code, 200)
        self.assertEqual(self.client.patch(path, {'level': -1}).status_code, 400)
        self.assertEqual(self.client.delete(path).status_code, 204)
        self.assertEqual(SkillOfWarrior.objects.count(), 0)

    def test_profession_and_skill_link_crud(self):
        response = self.client.post('/practice/professions/', {'title': 'Тестировщик', 'description': 'Проверяет код'})
        self.assertEqual(response.status_code, 201)
        path = f"/practice/professions/{response.data['id']}/"
        self.assertEqual(self.client.patch(path, {'description': 'Проверяет API'}).status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 204)
        path = f'/practice/skill-levels/{self.warrior.skill_levels.first().pk}/'
        self.assertEqual(self.client.patch(path, {'level': 50}).status_code, 200)
        self.assertEqual(self.client.delete(path).status_code, 204)
        response = self.client.post('/practice/skill-levels/', {'warrior': self.warrior.pk, 'skill': self.skill.pk, 'level': 20})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self.client.post('/practice/skill-levels/', {
            'warrior': self.warrior.pk, 'skill': self.skill.pk, 'level': 30,
        }).status_code, 400)
