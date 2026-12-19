from django.contrib import admin

from .models import (
    AssessmentAnswer,
    AssessmentAttempt,
    Company,
    InterviewAnswer,
    LearningAnswer,
    LearningContent,
    MissingSkill,
    Question,
    ResumeUpload,
    RoadmapItem,
    Score,
    Skill,
    UserProgress,
)


admin.site.register(Company)
admin.site.register(ResumeUpload)
admin.site.register(MissingSkill)
admin.site.register(Skill)
admin.site.register(LearningContent)
admin.site.register(Question)
admin.site.register(UserProgress)
admin.site.register(LearningAnswer)
admin.site.register(AssessmentAnswer)
admin.site.register(AssessmentAttempt)
admin.site.register(InterviewAnswer)
admin.site.register(RoadmapItem)
admin.site.register(Score)
