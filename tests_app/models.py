from django.db import models
from django.conf import settings
import secrets
import string
from django.utils.text import slugify


def access_code():
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(8))


class Test(models.Model):
    title = models.CharField("Название теста", max_length=200)
    slug = models.SlugField(unique=True, max_length=220)
    description = models.TextField("Описание", blank=True)
    certificate_background = models.ImageField("Фон грамоты (необязательно)", upload_to="certificates/", blank=True)
    starts_at = models.DateTimeField("Дата и время начала", null=True, blank=True)
    ends_at = models.DateTimeField("Дата и время окончания", null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="tests")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title, allow_unicode=True)[:180] or "test"
            self.slug = f"{base}-{secrets.token_hex(3)}"
        super().save(*args, **kwargs)

    def is_accepting_submissions(self, now):
        if self.starts_at and now < self.starts_at:
            return False
        if self.ends_at and now > self.ends_at:
            return False
        return True

    def all_candidates_completed(self):
        candidates_count = self.candidates.count()
        if candidates_count == 0:
            return False
        return self.candidates.filter(submission__isnull=False).count() == candidates_count

    def __str__(self):
        return self.title


class Candidate(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="candidates")
    full_name = models.CharField("ФИО студента", max_length=200)
    institution = models.CharField("Учебное заведение", max_length=250)
    mentor_name = models.CharField("ФИО наставника", max_length=200, blank=True)
    access_code = models.CharField("Ключ доступа", max_length=8, unique=True, default=access_code, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["full_name"]
        verbose_name = "Участник"
        verbose_name_plural = "Участники"

    def __str__(self):
        return f"{self.full_name} — {self.test.title}"


class Question(models.Model):
    SHORT = "short"
    SINGLE = "single"
    MULTIPLE = "multiple"
    MATCHING = "matching"
    ANSWER_TYPES = [(SHORT, "Вписать ответ"), (SINGLE, "Выбрать один вариант"), (MULTIPLE, "Выбрать несколько вариантов"), (MATCHING, "Сопоставить пары")]
    MEDIA_TYPES = [("none", "Нет"), ("audio", "Аудио"), ("video", "Видео")]
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name="questions")
    prompt = models.TextField("Вопрос")
    answer_type = models.CharField("Тип ответа", max_length=20, choices=ANSWER_TYPES, default=SHORT)
    media_type = models.CharField("Материал к вопросу", max_length=10, choices=MEDIA_TYPES, default="none")
    media_url = models.URLField("Ссылка на аудио/видео", blank=True)
    options = models.JSONField("Варианты ответа (JSON)", default=list, blank=True)
    pairs = models.JSONField("Пары для сопоставления (JSON)", default=dict, blank=True)
    correct_answer = models.JSONField("Правильный ответ (JSON)")
    points = models.PositiveIntegerField("Баллы", default=1)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"

    def __str__(self):
        return self.prompt[:80]


class Submission(models.Model):
    candidate = models.OneToOneField(Candidate, on_delete=models.CASCADE, related_name="submission")
    answers = models.JSONField(default=dict)
    score = models.PositiveIntegerField(default=0)
    max_score = models.PositiveIntegerField(default=0)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-score", "completed_at"]
        verbose_name = "Результат"
        verbose_name_plural = "Результаты"

    @property
    def percentage(self):
        return round(self.score * 100 / self.max_score) if self.max_score else 0
