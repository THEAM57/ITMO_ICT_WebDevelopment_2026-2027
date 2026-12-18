from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('airport', '0001_initial'),
    ]

    operations = [
        migrations.AddConstraint(
            model_name='aircraft',
            constraint=models.CheckConstraint(condition=models.Q(('status__in', ['ready', 'maintenance'])), name='aircraft_valid_status'),
        ),
        migrations.AddConstraint(
            model_name='crewmember',
            constraint=models.CheckConstraint(condition=models.Q(('role__in', ['captain', 'copilot', 'navigator', 'attendant'])), name='crew_member_valid_role'),
        ),
        migrations.AddConstraint(
            model_name='flight',
            constraint=models.CheckConstraint(condition=models.Q(('status__in', ['planned', 'departed', 'completed', 'cancelled'])), name='flight_valid_status'),
        ),
        migrations.AddConstraint(
            model_name='transitstop',
            constraint=models.CheckConstraint(condition=models.Q(('position__gte', 1)), name='transit_position_positive'),
        ),
    ]
