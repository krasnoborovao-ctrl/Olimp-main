from django.test import TestCase
from django.utils import timezone
from datetime import timedelta
from unittest.mock import patch

from django.urls import reverse

from .models import Candidate, Question, Test
from .views import test_availability_message
from django.contrib.auth import get_user_model


class TestScheduleAccessTests(TestCase):
    def setUp(self):
        teacher = get_user_model().objects.create_user(username='teacher', password='password')
        self.test = Test.objects.create(
            title='Scheduled test', created_by=teacher,
            starts_at=timezone.now() + timedelta(hours=1),
            ends_at=timezone.now() + timedelta(hours=2),
        )
        self.candidate = Candidate.objects.create(
            test=self.test, full_name='Student', institution='School', access_code='SCHED123'
        )
        self.question = Question.objects.create(
            test=self.test, prompt='2 + 2?', correct_answer='4'
        )
        self.url = reverse('take_test', args=[self.test.slug])

    def test_test_is_unavailable_before_start(self):
        message = test_availability_message(self.test, now=self.test.starts_at - timedelta(seconds=1))
        self.assertIn('ещё не начался', message)

    def test_test_is_available_at_start_and_until_end(self):
        self.assertEqual(test_availability_message(self.test, now=self.test.starts_at), '')
        self.assertEqual(test_availability_message(self.test, now=self.test.ends_at - timedelta(microseconds=1)), '')

    def test_test_is_unavailable_at_end(self):
        message = test_availability_message(self.test, now=self.test.ends_at)
        self.assertIn('закончилось', message)

    @patch('tests_app.views.timezone.now')
    def test_student_cannot_get_questions_before_start(self, mock_now):
        mock_now.return_value = self.test.starts_at - timedelta(seconds=1)
        response = self.client.post(self.url, {'access_code': self.candidate.access_code})
        self.assertContains(response, 'Тест ещё не начался')
        self.assertNotContains(response, self.question.prompt)

    @patch('tests_app.views.timezone.now')
    def test_answers_are_rejected_after_end(self, mock_now):
        mock_now.return_value = self.test.ends_at
        response = self.client.post(self.url, {
            'access_code': self.candidate.access_code, 'started': '1',
            f'q_{self.question.id}': '4',
        })
        self.assertContains(response, 'Время прохождения теста закончилось')
        self.candidate.refresh_from_db()
        self.assertFalse(hasattr(self.candidate, 'submission'))
