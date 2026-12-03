import json
from django import forms
from .models import Test

class TestForm(forms.ModelForm):
    class Meta:
        model = Test
        fields = ["title", "description", "certificate_background"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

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
