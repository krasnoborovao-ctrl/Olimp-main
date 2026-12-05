from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Question, Test


@login_required
def edit_question(request, slug, question_id):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    question = get_object_or_404(Question, id=question_id, test=test)

    if request.method == "POST":
        prompt = request.POST.get("prompt", "").strip()
        answer_type = request.POST.get("answer_type", "")
        errors = []
        valid_types = {choice[0] for choice in Question.ANSWER_TYPES}

        if answer_type not in valid_types:
            errors.append("Сначала выберите тип вопроса.")
        if not prompt:
            errors.append("Введите текст вопроса.")

        options = []
        pairs = {}
        correct_answer = ""

        if answer_type in {Question.SINGLE, Question.MULTIPLE}:
            option_fields = [value for value in request.POST.getlist("options") if value.strip()]
            options_text = (
                option_fields[0] if answer_type == Question.SINGLE and option_fields
                else option_fields[-1] if option_fields
                else ""
            )
            options = [line.strip() for line in options_text.splitlines() if line.strip()]
            answer_field = "correct_single" if answer_type == Question.SINGLE else "correct_multiple"
            answers = [line.strip() for line in request.POST.get(answer_field, "").splitlines() if line.strip()]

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
            form_data = request.POST
        else:
            question.prompt = prompt
            question.answer_type = answer_type
            question.options = options
            question.pairs = pairs
            question.correct_answer = correct_answer
            question.media_type = media_type
            question.media_url = media_url
            question.points = points
            question.save()
            messages.success(request, "Вопрос сохранён.")
            return redirect("edit_questions", slug=test.slug)
    else:
        correct = question.correct_answer
        form_data = {
            "prompt": question.prompt,
            "answer_type": question.answer_type,
            "options": "\n".join(question.options or []),
            "correct_short": correct if question.answer_type == Question.SHORT else "",
            "correct_single": correct if question.answer_type == Question.SINGLE else "",
            "correct_multiple": "\n".join(correct if isinstance(correct, list) else []),
            "pairs": "\n".join(f"{left} = {right}" for left, right in (question.pairs or {}).items()),
            "media_type": question.media_type,
            "media_url": question.media_url,
            "points": question.points,
        }

    return render(request, "tests_app/question_edit.html", {
        "test": test,
        "question": question,
        "answer_types": Question.ANSWER_TYPES,
        "selected_type": form_data.get("answer_type", question.answer_type),
        "form_data": form_data,
    })
