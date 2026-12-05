import csv
import re
from urllib.parse import parse_qs, urlparse

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CandidateForm, TestForm
from .models import Candidate, Question, Submission, Test


def home(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "tests_app/home.html")


@login_required
def dashboard(request):
    tests = Test.objects.filter(created_by=request.user).prefetch_related("questions", "candidates__submission")
    return render(request, "tests_app/dashboard.html", {"tests": tests})


@login_required
def create_test(request):
    if request.method == "POST":
        form = TestForm(request.POST, request.FILES)
        if form.is_valid():
            test = form.save(commit=False)
            test.created_by = request.user
            test.save()
            messages.success(request, "Тест создан. Теперь добавьте вопросы.")
            return redirect("edit_questions", slug=test.slug)
    else:
        form = TestForm()
    return render(request, "tests_app/form.html", {"form": form, "title": "Новый тест", "submit": "Создать тест"})


@login_required
def edit_questions(request, slug):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    questions = test.questions.all()
    selected_type = request.POST.get("answer_type", "") if request.method == "POST" else ""
    if request.method == "POST":
        prompt = request.POST.get("prompt", "").strip()
        answer_type = selected_type
        valid_types = {choice[0] for choice in Question.ANSWER_TYPES}
        errors = []
        if answer_type not in valid_types:
            errors.append("Сначала выберите тип вопроса в боковом меню.")
        if not prompt:
            errors.append("Введите текст вопроса.")

        options = []
        pairs = {}
        correct_answer = ""

        if answer_type in {Question.SINGLE, Question.MULTIPLE}:
            option_fields = [
                value for value in request.POST.getlist("options")
                if value.strip()
            ]
            if answer_type == Question.SINGLE:
                options_text = option_fields[0] if option_fields else ""
            else:
                options_text = option_fields[-1] if option_fields else ""

            options = [
                line.strip()
                for line in options_text.splitlines()
                if line.strip()
            ]
            field = "correct_single" if answer_type == Question.SINGLE else "correct_multiple"
            answers = [
                line.strip()
                for line in request.POST.get(field, "").splitlines()
                if line.strip()
            ]
            if not options:
                errors.append("Добавьте минимум один вариант ответа.")
            if not answers or any(answer not in options for answer in answers):
                errors.append("Укажите правильный ответ точно как в списке вариантов.")
            elif answer_type == Question.SINGLE and len(answers) != 1:
                errors.append("Для вопроса с одним вариантом укажите ровно один правильный ответ.")
            else:
                correct_answer = answers if answer_type == Question.MULTIPLE else answers[0]

        elif answer_type == Question.MATCHING:
            for line in request.POST.get("pairs", "").splitlines():
                if "=" in line:
                    left, right = (part.strip() for part in line.split("=", 1))
                    if left and right:
                        pairs[left] = right
            if len(pairs) < 2:
                errors.append("Добавьте минимум две пары в формате: элемент слева = соответствие справа.")
            else:
                correct_answer = pairs

        elif answer_type == Question.SHORT:
            correct_answer = request.POST.get("correct_short", "").strip()
            if not correct_answer:
                errors.append("Укажите правильный ответ для автоматической проверки.")

        media_type = request.POST.get("media_type", "none")
        if media_type not in {"none", "audio", "video"}:
            media_type = "none"
        media_url = request.POST.get("media_url", "").strip()
        try:
            points = max(1, int(request.POST.get("points", "1")))
        except (TypeError, ValueError):
            points = 1

        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            Question.objects.create(
                test=test, prompt=prompt, answer_type=answer_type,
                media_type=media_type, media_url=media_url, options=options,
                pairs=pairs, correct_answer=correct_answer, points=points,
                position=(questions.count() + 1),
            )
            messages.success(request, "Вопрос добавлен. Теперь заполните следующий вопрос или вернитесь к тесту.")
            return redirect("edit_questions", slug=test.slug)

    return render(request, "tests_app/question_builder.html", {
        "test": test, "questions": questions, "answer_types": Question.ANSWER_TYPES,
        "selected_type": selected_type,
        "form_data": request.POST if request.method == "POST" else {},
    })


@login_required
def delete_question(request, slug, question_id):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    question = get_object_or_404(Question, id=question_id, test=test)
    if request.method == "POST":
        question.delete()
        messages.success(request, "Вопрос удалён.")
    return redirect("edit_questions", slug=test.slug)


@login_required
def delete_test(request, slug):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    if request.method == "POST":
        title = test.title
        test.delete()
        messages.success(request, f'Тест «{title}» и все связанные участники и результаты удалены.')
        return redirect("dashboard")
    return render(request, "tests_app/confirm_delete_test.html", {"test": test})


@login_required
def test_detail(request, slug):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    candidates = test.candidates.select_related("submission").all()
    return render(request, "tests_app/test_detail.html", {"test": test, "candidates": candidates, "candidate_form": CandidateForm()})


@login_required
def add_candidate(request, slug):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    if request.method == "POST":
        form = CandidateForm(request.POST)
        if form.is_valid():
            Candidate.objects.create(test=test, **form.cleaned_data)
            messages.success(request, "Участник добавлен. Передайте ему ссылку и ключ доступа.")
    return redirect("test_detail", slug=test.slug)


@login_required
def export_results(request, slug):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="results-{test.slug}.csv"'
    response.write("\ufeff")
    writer = csv.writer(response, delimiter=";")
    writer.writerow(["ФИО", "Учебное заведение", "ФИО наставника", "Ключ доступа", "Баллы", "Максимум", "Процент", "Место", "Диплом"])
    submissions = list(Submission.objects.filter(candidate__test=test).select_related("candidate").order_by("-score", "completed_at"))
    for sub in submissions:
        rank = 1 + sum(1 for other in submissions if other.score > sub.score)
        award = {1: "Диплом I степени", 2: "Диплом II степени", 3: "Диплом III степени"}.get(rank, "Сертификат участника")
        writer.writerow([sub.candidate.full_name, sub.candidate.institution, sub.candidate.mentor_name, sub.candidate.access_code, sub.score, sub.max_score, sub.percentage, rank if rank <= 3 else "", award])
    return response


def calculate_rank(submission):
    higher = Submission.objects.filter(candidate__test=submission.candidate.test, score__gt=submission.score).count()
    rank = higher + 1
    return rank if rank <= 3 else None


def video_embed_url(url):
    """Convert common YouTube/Vimeo share URLs to safe player URLs; direct files use <video>."""
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower().removeprefix("www.")
        if host in {"youtube.com", "m.youtube.com", "youtube-nocookie.com"}:
            video_id = parse_qs(parsed.query).get("v", [""])[0]
            if parsed.path.startswith(("/embed/", "/shorts/", "/live/")):
                video_id = parsed.path.split("/")[2] if len(parsed.path.split("/")) > 2 else ""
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


def certificate(request, code):
    candidate = get_object_or_404(Candidate.objects.select_related("test"), access_code=code)
    submission = get_object_or_404(Submission.objects.select_related("candidate__test"), candidate=candidate)
    rank = calculate_rank(submission)
    award = {1: "Диплом I степени", 2: "Диплом II степени", 3: "Диплом III степени"}.get(rank, "Сертификат участника")
    return render(request, "tests_app/certificate.html", {"candidate": candidate, "submission": submission, "rank": rank, "award": award})


def test_availability_message(test, now=None):
    """Return a user-facing reason when the test is outside its configured window."""
    now = now or timezone.now()
    if test.starts_at and now < test.starts_at:
        return "Тест ещё не начался. Попробуйте снова после указанного времени начала."
    if test.ends_at and now >= test.ends_at:
        return "Время прохождения теста закончилось. Ответы больше не принимаются."
    return ""


def take_test(request, slug):
    test = get_object_or_404(Test.objects.prefetch_related("questions"), slug=slug)
    availability_error = test_availability_message(test)

    if request.method == "POST" and "access_code" in request.POST:
        code = request.POST.get("access_code", "").strip().upper()
        candidate = Candidate.objects.filter(test=test, access_code=code).first()
        if not candidate:
            return render(request, "tests_app/take_test.html", {"test": test, "error": "Ключ не найден. Проверьте его и попробуйте снова."})
        existing = Submission.objects.filter(candidate=candidate).first()
        if existing:
            return redirect("certificate", code=code)
        if availability_error:
            return render(request, "tests_app/take_test.html", {"test": test, "error": availability_error})
        questions = list(test.questions.all())
        if not questions:
            return render(request, "tests_app/take_test.html", {"test": test, "error": "Учитель ещё не добавил вопросы в тест."})
        if request.POST.get("started") != "1":
            for question in questions:
                question.video_embed_url = video_embed_url(question.media_url) if question.media_type == "video" else ""
            return render(request, "tests_app/take_test.html", {"test": test, "candidate": candidate, "questions": questions})

        # Re-check immediately before accepting answers; a student may have kept the form open past closing time.
        availability_error = test_availability_message(test)
        if availability_error:
            return render(request, "tests_app/take_test.html", {"test": test, "error": availability_error})

        answers = {}
        score = 0
        max_score = 0
        for question in questions:
            key = str(question.id)
            max_score += question.points
            if question.answer_type == Question.SINGLE:
                answer = request.POST.get(f"q_{key}", "").strip()
                is_correct = answer == str(question.correct_answer).strip()
            elif question.answer_type == Question.MULTIPLE:
                answer = request.POST.getlist(f"q_{key}")
                correct = question.correct_answer if isinstance(question.correct_answer, list) else [question.correct_answer]
                is_correct = set(answer) == set(str(x) for x in correct)
            elif question.answer_type == Question.MATCHING:
                answer = {left: request.POST.get(f"q_{key}_{index}", "") for index, left in enumerate(question.pairs.keys())}
                is_correct = answer == {str(k): str(v) for k, v in question.correct_answer.items()}
            else:
                answer = request.POST.get(f"q_{key}", "").strip()
                expected = str(question.correct_answer).strip()
                is_correct = answer.casefold() == expected.casefold()
            answers[key] = answer
            if is_correct:
                score += question.points
        Submission.objects.create(candidate=candidate, answers=answers, score=score, max_score=max_score)
        return redirect("certificate", code=code)

    return render(request, "tests_app/take_test.html", {"test": test, "error": availability_error})