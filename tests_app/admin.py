from django.contrib import admin
from .models import Candidate, Question, Submission, Test

class QuestionInline(admin.TabularInline):
    model = Question
    extra = 0

class CandidateInline(admin.TabularInline):
    model = Candidate
    extra = 0
    readonly_fields = ("access_code",)

@admin.register(Test)
class TestAdmin(admin.ModelAdmin):
    list_display = ("title", "created_by", "created_at")
    inlines = [QuestionInline, CandidateInline]
    readonly_fields = ("slug",)

@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("candidate", "score", "max_score", "completed_at")
    readonly_fields = ("candidate", "answers", "score", "max_score", "completed_at")

admin.site.register(Candidate)
admin.site.register(Question)
