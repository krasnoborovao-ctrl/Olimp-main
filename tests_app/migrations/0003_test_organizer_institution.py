from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("tests_app", "0002_test_schedule")]

    operations = [
        migrations.AddField(
            model_name="test",
            name="organizer_institution",
            field=models.CharField(
                blank=True,
                default="",
                max_length=250,
                verbose_name="Учебное заведение, проводящее олимпиаду",
            ),
        ),
    ]
