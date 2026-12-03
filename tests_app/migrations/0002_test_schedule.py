from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('tests_app', '0001_initial')]

    operations = [
        migrations.AddField(
            model_name='test',
            name='starts_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Начало прохождения'),
        ),
        migrations.AddField(
            model_name='test',
            name='ends_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Окончание прохождения'),
        ),
    ]
