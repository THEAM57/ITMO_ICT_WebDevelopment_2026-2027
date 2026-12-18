import django.contrib.postgres.constraints
import django.contrib.postgres.fields.ranges
import django.core.validators
import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models
from django.contrib.postgres.operations import BtreeGistExtension


def preserve_existing_data(apps, schema_editor):
    alias = schema_editor.connection.alias
    Employee = apps.get_model('airport', 'Employee')
    Employment = apps.get_model('airport', 'Employment')
    Aircraft = apps.get_model('airport', 'Aircraft')
    for employee in Employee.objects.using(alias).all():
        Employment.objects.using(alias).create(employee_id=employee.pk, airline_id=employee.airline_id,
            hired_at=employee.hired_at, dismissed_at=employee.dismissed_at)
    for aircraft in Aircraft.objects.using(alias).select_related('aircraft_type'):
        aircraft.seats = aircraft.aircraft_type.seats
        aircraft.save(using=alias, update_fields=['seats'])


class Migration(migrations.Migration):
    dependencies = [
        ('airport', '0002_protect_domain_values'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        BtreeGistExtension(),
        migrations.CreateModel(
                    name='Employment',
                    fields=[
                        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                        ('hired_at', models.DateField(default=django.utils.timezone.localdate)),
                        ('dismissed_at', models.DateField(blank=True, null=True)),
                    ],
                    options={
                        'ordering': ['hired_at', 'id'],
                    },
                ),
        migrations.AddField(
                    model_name='aircraft',
                    name='seats',
                    field=models.PositiveSmallIntegerField(null=True, validators=[django.core.validators.MinValueValidator(1)]),
                ),
        migrations.AddField(
                    model_name='employee',
                    name='user',
                    field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='employee_profile', to=settings.AUTH_USER_MODEL),
                ),
        migrations.AddField(
                    model_name='employment',
                    name='airline',
                    field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='employments', to='airport.airline'),
                ),
        migrations.AddField(
                    model_name='employment',
                    name='employee',
                    field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='employments', to='airport.employee'),
                ),
        migrations.RunPython(preserve_existing_data),
        migrations.RemoveConstraint(
                    model_name='aircrafttype',
                    name='aircraft_type_seats_positive',
                ),
        migrations.RemoveConstraint(
                    model_name='employee',
                    name='employee_employment_dates',
                ),
        migrations.RemoveField(
                    model_name='aircrafttype',
                    name='seats',
                ),
        migrations.RemoveField(
                    model_name='employee',
                    name='airline',
                ),
        migrations.RemoveField(
                    model_name='employee',
                    name='dismissed_at',
                ),
        migrations.RemoveField(
                    model_name='employee',
                    name='hired_at',
                ),
        migrations.AddConstraint(
                    model_name='aircraft',
                    constraint=models.CheckConstraint(condition=models.Q(('seats__gte', 1)), name='aircraft_seats_positive'),
                ),
        migrations.AddConstraint(
                    model_name='employment',
                    constraint=models.CheckConstraint(condition=models.Q(('dismissed_at__isnull', True), ('dismissed_at__gt', models.F('hired_at')), _connector='OR'), name='employment_dates_order'),
                ),
        migrations.AddConstraint(
                    model_name='employment',
                    constraint=models.UniqueConstraint(fields=('employee', 'hired_at'), name='unique_employee_hire'),
                ),
        migrations.AddConstraint(
                    model_name='employment',
                    constraint=django.contrib.postgres.constraints.ExclusionConstraint(expressions=[('employee', '='), (models.Func(models.F('hired_at'), models.F('dismissed_at'), models.Value('[)'), function='DATERANGE', output_field=django.contrib.postgres.fields.ranges.DateRangeField()), '&&')], name='employment_no_overlap'),
                ),
        migrations.AlterField(model_name='aircraft', name='seats', field=models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1)])),
    ]
