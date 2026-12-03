from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Candidate, Question, Submission, Test
from .views import video_embed_url

class TestFlowTests(TestCase):
    def setUp(self):
        self.teacher = get_user_model().objects.create_user(username="teacher", password="password123")
        self.test = Test.objects.create(title="Demo", created_by=self.teacher)
        self.candidate = Candidate.objects.create(test=self.test, full_name="Иван Иванов", institution="Школа", access_code="ABCD1234")
        self.question = Question.objects.create(test=self.test, prompt="Столица?", correct_answer="Москва", points=2)

    def test_student_can_submit_and_get_certificate(self):
        response = self.client.post(reverse("take_test", args=[self.test.slug]), {"access_code":"ABCD1234"})
        self.assertContains(response, "Столица?")
        response = self.client.post(reverse("take_test", args=[self.test.slug]), {"access_code":"ABCD1234", "started":"1", f"q_{self.question.id}":"Москва"})
        self.assertRedirects(response, reverse("certificate", args=["ABCD1234"]))
        self.assertEqual(Submission.objects.get(candidate=self.candidate).score, 2)
        self.assertContains(self.client.get(reverse("certificate", args=["ABCD1234"])), "Диплом I степени")

    def test_single_choice_is_rendered_and_scored_as_radio(self):
        question = Question.objects.create(test=self.test, prompt="Выберите цвет", answer_type=Question.SINGLE, options=["Синий", "Зелёный"], correct_answer="Зелёный", points=3)
        page = reverse("take_test", args=[self.test.slug])
        response = self.client.post(page, {"access_code":"ABCD1234"})
        self.assertContains(response, 'type="radio"')
        self.client.post(page, {"access_code":"ABCD1234", "started":"1", f"q_{self.question.id}":"Москва", f"q_{question.id}":"Зелёный"})
        self.assertEqual(Submission.objects.get(candidate=self.candidate).score, 5)

    def test_youtube_video_link_is_rendered_as_embed(self):
        video = Question.objects.create(test=self.test, prompt="Смотрите видео", media_type="video", media_url="https://www.youtube.com/watch?v=abcdefghijk", correct_answer="да")
        response = self.client.post(reverse("take_test", args=[self.test.slug]), {"access_code":"ABCD1234"})
        self.assertContains(response, "https://www.youtube-nocookie.com/embed/abcdefghijk")
        self.assertContains(response, "iframe")
        self.assertEqual(video_embed_url(video.media_url), "https://www.youtube-nocookie.com/embed/abcdefghijk")

    def test_teacher_pages_require_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
