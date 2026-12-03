from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import TestForm
from .models import Test


@login_required
def edit_schedule(request, slug):
    test = get_object_or_404(Test, slug=slug, created_by=request.user)
    if request.method == "POST":
        form = TestForm(request.POST, request.FILES, instance=test)
        if form.is_valid():
            form.save()
            messages.success(request, "Настройки теста сохранены.")
            return redirect("test_detail", slug=test.slug)
    else:
        form = TestForm(instance=test)
    return render(request, "tests_app/form.html", {
        "form": form,
        "title": "Настройки теста",
        "submit": "Сохранить изменения",
        "help_text": f"Измените расписание теста «{test.title}». Часовой пояс будет определён по браузеру учителя.",
    })
