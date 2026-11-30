from django.db import models
from django.db.models import F, Q


class Owner(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    birth_date = models.DateField()
    passport = models.CharField(max_length=30, unique=True)
    address = models.CharField(max_length=200)
    cars = models.ManyToManyField('Car', through='Ownership', related_name='owners')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.last_name} {self.first_name}'


class Car(models.Model):
    registration = models.CharField(max_length=20, unique=True)
    brand = models.CharField(max_length=100)
    model = models.CharField(max_length=100)
    color = models.CharField(max_length=50)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.brand} {self.model}, {self.registration}'


class License(models.Model):
    owner = models.OneToOneField(Owner, on_delete=models.CASCADE, related_name='license')
    number = models.CharField(max_length=20, unique=True)
    issued_at = models.DateField()
    category = models.CharField(max_length=10, default='B')

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.number


class Ownership(models.Model):
    owner = models.ForeignKey(Owner, on_delete=models.CASCADE, related_name='ownerships')
    car = models.ForeignKey(Car, on_delete=models.CASCADE, related_name='ownerships')
    date_from = models.DateField()
    date_to = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['owner', 'car', 'date_from'], name='unique_ownership'),
            models.CheckConstraint(
                condition=Q(date_to__isnull=True) | Q(date_to__gte=F('date_from')),
                name='ownership_dates_order',
            ),
        ]
