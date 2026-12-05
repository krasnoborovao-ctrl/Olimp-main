from urllib.parse import parse_qs, urlparse
import re

from django.shortcuts import get_object_or_404, render, redirect
from django.utils import timezone

from .models import Candidate, Question, Submission, Test


def _availability_error(test, now):
    if test.starts_at and now < test.starts_at:
        return "Тест ещё не начался. Попробуйте снова после указанного времени начала."
    if test.ends_at and now >= test.ends_at:
        return "Время прохождения теста закончилось. Ответы больше не принимаются."
    return ""


def _video_embed_url(url):
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().removeprefix("www.")
        if host in {"youtube.com", "m.youtube.com", "youtube-nocookie.com"}:
            video_id = parse_qs(parsed.query).get("v", [""])[0]
            if parsed.path.startswith(("/embed/", "/shorts/", "/live/")):
                parts = parsed.path.split("/")
                video_id = parts[2] if len(parts) > 2 else ""
            if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                return f"https://www.youtube-nocookie.com/embed/{video_id}"
        elif host == "youtu.be":
            video_id = parsed.path.strip("/").split("/")[0]
            if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                return f"https://www.youtube-nocookie.com/embed/{video_id}"
        elif host in {"vimeo.com", "player.vimeo.com"}:
            match = re.search(r"\d{6,12}", parsed.path)
            if match:
                return f"https://player.vimeo.com/video/{match.group(0)}"
    except (TypeError, ValueError):
        pass
    return ""


def _grade_submission(candidate, questions, post_data):
    answers = {}
    score = 0
    max_score = 0
    for question in questions:
        key = str(question.id)
        max_score += question.points
        if question.answer_type == Question.SINGLE:
            answer = post_data.get(f"q_{key}", "").strip()
            correct_answer = str(question.correct_answer).strip()
            is_correct = answer == correct_answer
        elif question.answer_type == Question.MULTIPLE:
            answer = post_data.getlist(f"q_{key}")
            correct = question.correct_answer if isinstance(question.correct_answer, list) else [question.correct_answer]
            is_correct = set(answer) == {str(value) for value in correct}
        elif question.answer_type == Question.MATCHING:
            answer = {left: post_data.get(f"q_{key}_{index}", "") for index, left in enumerate(question.pairs.keys())}
            correct = {str(left): str(right) for left, right in question.correct_answer.items()}
            is_correct = answer == correct
        else:
            answer = post_data.get(f"q_{key}", "").strip()
            is_correct = answer.casefold() == str(question.correct_answer).strip().casefold()
        answers[key] = answer
        if is_correct:
            score += question.points
    return Submission.objects.create(candidate=candidate, answers=answers, score=score, max_score=max_score)


def take_test(request, slug):
    test = get_object_or_404(Test.objects.prefetch_related("questions"), slug=slug)
    now = timezone.now()
    error = _availability_error(test, now)

    if request.method == "POST" and "access_code" in request.POST:
        code = request.POST.get("access_code", "").strip().upper()
        candidate = Candidate.objects.filter(test=test, access_code=code).first()
        if not candidate:
            return render(request, "tests_app/assessment_take_test.html", {
                "test": test, "error": "Ключ не найден. Проверьте его и попробуйте снова.",
            })

        existing = Submission.objects.filter(candidate=candidate).first()
        if existing:
            return redirect("certificate", code=code)

        started_submission = request.POST.get("started") == "1"
        # A participant who started before the deadline can submit the current answers at timeout.
        if error and not (started_submission and test.ends_at and now >= test.ends_at):
            return render(request, "tests_app/assessment_take_test.html", {"test": test, "error": error})

        questions = list(test.questions.all())
        if not questions:
            return render(request, "tests_app/assessment_take_test.html", {
                "test": test, "error": "Учитель ещё не добавил вопросы в тест.",
            })

        if not started_submission:
            for question in questions:
                question.video_embed_url = _video_embed_url(question.media_url) if question.media_type == "video" else ""
            return render(request, "tests_app/assessment_take_test.html", {
                "test": test, "candidate": candidate, "questions": questions,
            })

        _grade_submission(candidate, questions, request.POST)
        return redirect("certificate", code=code)

    return render(request, "tests_app/assessment_take_test.html", {"test": test, "error": error})


def certificate(request, code):
    candidate = get_object_or_404(Candidate.objects.select_related("test"), access_code=code)
    test = candidate.test
    submission = get_object_or_404(Submission.objects.select_related("candidate__test"), candidate=candidate)
    now = timezone.now()
    candidate_count = Candidate.objects.filter(test=test).count()
    submitted_count = Submission.objects.filter(candidate__test=test).count()

    # For scheduled tests, awards are published at the scheduled closing time. For
    # tests without a deadline, wait until every registered participant has submitted.
    awards_ready = now >= test.ends_at if test.ends_at else submitted_count >= candidate_count
    if not awards_ready:
        return render(request, "tests_app/awards_pending.html", {"candidate": candidate, "test": test})

    higher_scores = Submission.objects.filter(candidate__test=test, score__gt=submission.score).count()
    rank = higher_scores + 1
    award = {1: "Диплом I степени", 2: "Диплом II степени", 3: "Диплом III степени"}.get(rank, "Сертификат участника")
    return render(request, "tests_app/certificate.html", {
        "candidate": candidate, "submission": submission, "rank": rank, "award": award,
    })
