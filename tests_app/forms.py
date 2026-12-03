import json
from django import forms
from .models import Test

class TestForm(forms.ModelForm):
    class Meta:
        model = Test
        fields = ["title", "description", "starts_at", "ends_at", "certificate_background"]
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "starts_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "ends_at": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["starts_at"].required = False
        self.fields["ends_at"].required = False
        self.fields["starts_at"].input_formats = ["%Y-%m-%dT%H:%M"]
        self.fields["ends_at"].input_formats = ["%Y-%m-%dT%H:%M"]

    def clean(self):
        cleaned_data = super().clean()
        starts_at = cleaned_data.get("starts_at")
        ends_at = cleaned_data.get("ends_at")
        if starts_at and ends_at and ends_at <= starts_at:
            raise forms.ValidationError("Время окончания должно быть позже времени начала.")
        return cleaned_data

class QuestionJSONForm(forms.Form):
    questions_json = forms.CharField(label="Вопросы в формате JSON", widget=forms.Textarea(attrs={"rows": 18, "class": "code-input"}))

    def clean_questions_json(self):
        raw = self.cleaned_data["questions_json"]
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise forms.ValidationError(f"Ошибка JSON, строка {exc.lineno}: {exc.msg}")
        if not isinstance(data, list) or not data:
            raise forms.ValidationError("Нужен непустой JSON-массив вопросов.")
        for i, item in enumerate(data, 1):
            if not isinstance(item, dict) or not item.get("prompt"):
                raise forms.ValidationError(f"Вопрос {i}: укажите prompt.")
            if item.get("type", "short") not in {"short", "single", "multiple", "matching"}:
                raise forms.ValidationError(f"Вопрос {i}: неизвестный type.")
            if item.get("type") in {"single", "multiple"} and not isinstance(item.get("options"), list):
                raise forms.ValidationError(f"Вопрос {i}: options должен быть массивом строк.")
            if item.get("type") == "matching" and not isinstance(item.get("pairs"), dict):
                raise forms.ValidationError(f"Вопрос {i}: pairs должен быть объектом JSON.")
            if "answer" not in item:
                raise forms.ValidationError(f"Вопрос {i}: укажите answer.")
        return data

class CandidateForm(forms.Form):
    full_name = forms.CharField(label="ФИО студента", max_length=200)
    institution = forms.CharField(label="Учебное заведение", max_length=250)
    mentor_name = forms.CharField(label="ФИО наставника", max_length=200, required=False)
