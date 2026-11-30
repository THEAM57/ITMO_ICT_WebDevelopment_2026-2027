from rest_framework import serializers

from .models import Profession, Skill, SkillOfWarrior, Warrior


class ProfessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profession
        fields = ['id', 'title', 'description']


class SkillSerializer(serializers.ModelSerializer):
    class Meta:
        model = Skill
        fields = ['id', 'title']


class SkillOfWarriorSerializer(serializers.ModelSerializer):
    skill_details = SkillSerializer(source='skill', read_only=True)

    class Meta:
        model = SkillOfWarrior
        fields = ['id', 'warrior', 'skill', 'level', 'skill_details']


class WarriorSerializer(serializers.ModelSerializer):
    profession_details = ProfessionSerializer(source='profession', read_only=True)
    skills = SkillSerializer(many=True, read_only=True)
    skill_levels = SkillOfWarriorSerializer(many=True, read_only=True)
    race_name = serializers.CharField(source='get_race_display', read_only=True)

    class Meta:
        model = Warrior
        fields = ['id', 'name', 'race', 'race_name', 'level', 'profession', 'profession_details', 'skills', 'skill_levels']


class WarriorProfessionSerializer(serializers.ModelSerializer):
    profession = ProfessionSerializer(read_only=True)

    class Meta:
        model = Warrior
        fields = ['id', 'name', 'race', 'level', 'profession']


class WarriorSkillSerializer(serializers.ModelSerializer):
    skills = SkillSerializer(many=True, read_only=True)
    skill_levels = SkillOfWarriorSerializer(many=True, read_only=True)

    class Meta:
        model = Warrior
        fields = ['id', 'name', 'race', 'level', 'profession', 'skills', 'skill_levels']
