import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):
    """Custom icon position: 0 - 500 px. Custom icon size: 24 - 150 px."""

    dependencies = [
        ('wagtail_all_in_one_accessibility', '0009_aioadomainregistration'),
    ]

    operations = [
        migrations.AlterField(
            model_name='allinoneaccessibility',
            name='aioa_size_value',
            field=models.PositiveSmallIntegerField(default=50, help_text='24 - 150px are permitted values', validators=[django.core.validators.MinValueValidator(24), django.core.validators.MaxValueValidator(150)], verbose_name='Select exact icon size (PX)'),
        ),
        migrations.AlterField(
            model_name='allinoneaccessibility',
            name='to_the_bottom_px',
            field=models.PositiveSmallIntegerField(default=20, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(500)], verbose_name='Bottom offset (PX)'),
        ),
        migrations.AlterField(
            model_name='allinoneaccessibility',
            name='to_the_right_px',
            field=models.PositiveSmallIntegerField(default=20, validators=[django.core.validators.MinValueValidator(0), django.core.validators.MaxValueValidator(500)], verbose_name='Right offset (PX)'),
        ),
    ]
