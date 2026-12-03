from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True

    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name='Test',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200, verbose_name='Название теста')),
                ('slug', models.SlugField(max_length=220, unique=True)),
                ('description', models.TextField(blank=True, verbose_name='Описание')),
                ('certificate_background', models.ImageField(blank=True, upload_to='certificates/', verbose_name='Фон грамоты (необязательно)')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='tests', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at'], 'verbose_name': 'Тест', 'verbose_name_plural': 'Тесты'},
        ),
        migrations.CreateModel(
            name='Candidate',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('full_name', models.CharField(max_length=200, verbose_name='ФИО студента')),
                ('institution', models.CharField(max_length=250, verbose_name='Учебное заведение')),
                ('mentor_name', models.CharField(blank=True, max_length=200, verbose_name='ФИО наставника')),
                ('access_code', models.CharField(default='ABCD1234', editable=False, max_length=8, unique=True, verbose_name='Ключ доступа')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('test', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='candidates', to='tests_app.test')),
            ],
            options={'ordering': ['full_name'], 'verbose_name': 'Участник', 'verbose_name_plural': 'Участники'},
        ),
        migrations.CreateModel(
            name='Question',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('prompt', models.TextField(verbose_name='Вопрос')),
                ('answer_type', models.CharField(choices=[('short', 'Вписать ответ'), ('single', 'Выбрать один вариант'), ('multiple', 'Выбрать несколько вариантов'), ('matching', 'Сопоставление')], default='short', max_length=20, verbose_name='Тип ответа')),
                ('media_type', models.CharField(choices=[('none', 'Нет'), ('audio', 'Аудио'), ('video', 'Видео')], default='none', max_length=10, verbose_name='Материал к вопросу')),
                ('media_url', models.URLField(blank=True, verbose_name='Ссылка на аудио/видео')),
                ('options', models.JSONField(blank=True, default=list, verbose_name='Варианты ответа (JSON)')),
                ('pairs', models.JSONField(blank=True, default=dict, verbose_name='Пары для сопоставления (JSON)')),
                ('correct_answer', models.JSONField(verbose_name='Правильный ответ (JSON)')),
                ('points', models.PositiveIntegerField(default=1, verbose_name='Баллы')),
                ('position', models.PositiveIntegerField(default=0)),
                ('test', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='questions', to='tests_app.test')),
            ],
            options={'ordering': ['position', 'id'], 'verbose_name': 'Вопрос', 'verbose_name_plural': 'Вопросы'},
        ),
        migrations.CreateModel(
            name='Submission',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('answers', models.JSONField(default=dict)),
                ('score', models.PositiveIntegerField(default=0)),
                ('max_score', models.PositiveIntegerField(default=0)),
                ('completed_at', models.DateTimeField(auto_now_add=True)),
                ('candidate', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='submission', to='tests_app.candidate')),
            ],
            options={'ordering': ['-score', 'completed_at'], 'verbose_name': 'Результат', 'verbose_name_plural': 'Результаты'},
        ),
    ]
