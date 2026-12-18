from django.db import models


class Profession(models.Model):
    title = models.CharField(max_length=120, unique=True)
    description = models.TextField()

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title


class Skill(models.Model):
    title = models.CharField(max_length=120, unique=True)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title


class Warrior(models.Model):
    RACES = [('s', 'Студент'), ('d', 'Разработчик'), ('t', 'Тимлид')]
    name = models.CharField(max_length=120)
    race = models.CharField(max_length=1, choices=RACES)
    level = models.PositiveIntegerField(default=0)
    profession = models.ForeignKey(
        Profession, on_delete=models.SET_NULL, related_name='warriors', null=True, blank=True,
    )
    skills = models.ManyToManyField(Skill, through='SkillOfWarrior', related_name='warriors')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.name


class SkillOfWarrior(models.Model):
    warrior = models.ForeignKey(Warrior, on_delete=models.CASCADE, related_name='skill_levels')
    skill = models.ForeignKey(Skill, on_delete=models.CASCADE, related_name='warrior_levels')
    level = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['id']
        constraints = [models.UniqueConstraint(fields=['warrior', 'skill'], name='unique_warrior_skill')]
