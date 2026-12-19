from django.db import models
from django.db.models import Q


class Company(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name_plural = "companies"
        ordering = ["id"]

    def __str__(self):
        return self.name


class ResumeUpload(models.Model):
    company = models.ForeignKey(
        Company,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resume_uploads",
    )
    target_job_role = models.CharField(max_length=100)
    uploaded_file = models.FileField(upload_to="resumes/")
    extracted_text = models.TextField()
    resume_match_percent = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.target_job_role} resume ({self.created_at:%Y-%m-%d})"


class MissingSkill(models.Model):
    resume_upload = models.ForeignKey(
        ResumeUpload, on_delete=models.CASCADE, related_name="missing_skills"
    )
    skill_name = models.CharField(max_length=100)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return self.skill_name


class Skill(models.Model):
    name = models.CharField(max_length=100, unique=True)
    display_name = models.CharField(max_length=120, blank=True)
    supports_coding = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.display_name or self.name


class LearningContent(models.Model):
    skill = models.ForeignKey(
        Skill, on_delete=models.CASCADE, related_name="learning_contents"
    )
    company = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    level = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=200, blank=True)
    explanation = models.TextField()
    example = models.TextField(blank=True)
    key_takeaways = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=20, default="gemini")
    is_seed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["skill", "company", "role", "level"],
                name="unique_learning_content_cache",
            )
        ]
        ordering = ["skill__name", "level", "id"]

    def __str__(self):
        return f"{self.skill.name} | {self.company} | {self.role} | L{self.level}"


class Question(models.Model):
    skill = models.CharField(max_length=100)
    learning_content = models.ForeignKey(
        LearningContent,
        on_delete=models.CASCADE,
        related_name="questions",
        null=True,
        blank=True,
    )
    question_type = models.CharField(max_length=30, default="short_answer")
    question_text = models.TextField()
    code_snippet = models.TextField(blank=True)
    options = models.JSONField(default=list, blank=True)
    expected_answer = models.CharField(max_length=100, blank=True)
    correct_answer = models.TextField(blank=True)
    explanation = models.TextField(blank=True)
    example = models.TextField(blank=True)
    hint = models.TextField(blank=True)
    difficulty = models.CharField(max_length=30, default="basics")
    topic = models.CharField(max_length=120, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["skill", "question_text"],
                condition=Q(learning_content__isnull=True),
                name="unique_skill_question",
            )
        ]
        ordering = ["order", "id"]

    def __str__(self):
        return f"{self.skill}: {self.question_text[:80]}"


class UserProgress(models.Model):
    STATUS_NOT_STARTED = "not_started"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_PASSED = "passed"
    STATUS_FAILED = "failed"

    resume_upload = models.ForeignKey(
        ResumeUpload,
        on_delete=models.CASCADE,
        related_name="learning_progress",
    )
    company = models.CharField(max_length=100)
    role = models.CharField(max_length=100)
    skill = models.ForeignKey(
        Skill,
        on_delete=models.CASCADE,
        related_name="user_progress",
    )
    level = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=20, default=STATUS_NOT_STARTED)
    score = models.PositiveSmallIntegerField(default=0)
    best_score = models.PositiveSmallIntegerField(default=0)
    earned_points = models.PositiveIntegerField(default=0)
    total_points = models.PositiveIntegerField(default=0)
    answered_count = models.PositiveSmallIntegerField(default=0)
    total_questions = models.PositiveSmallIntegerField(default=0)
    current_question_index = models.PositiveSmallIntegerField(default=0)
    learn_completed = models.BooleanField(default=False)
    attempt_number = models.PositiveSmallIntegerField(default=1)
    weak_topics = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["resume_upload", "skill", "level"],
                name="unique_resume_skill_level_progress",
            )
        ]
        ordering = ["skill__name", "level", "id"]

    def __str__(self):
        return f"Resume #{self.resume_upload_id} | {self.skill.name} L{self.level}: {self.status} ({self.score}%)"


class LearningAnswer(models.Model):
    user_progress = models.ForeignKey(
        UserProgress,
        on_delete=models.CASCADE,
        related_name="answers",
    )
    question = models.ForeignKey(
        Question,
        on_delete=models.CASCADE,
        related_name="learning_answers",
    )
    attempt_number = models.PositiveSmallIntegerField(default=1)
    answer_text = models.TextField(blank=True)
    is_correct = models.BooleanField(default=False)
    is_skipped = models.BooleanField(default=False)
    score_out_of_10 = models.PositiveSmallIntegerField(default=0)
    feedback = models.TextField(blank=True)
    hint_used = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user_progress", "question", "attempt_number"],
                name="unique_progress_question_attempt_answer",
            )
        ]
        ordering = ["question__order", "id"]

    def __str__(self):
        return f"Progress #{self.user_progress_id} Q#{self.question_id} ({self.score_out_of_10}/10)"


class AssessmentAttempt(models.Model):
    resume_upload = models.ForeignKey(
        ResumeUpload,
        on_delete=models.CASCADE,
        related_name="assessment_attempts",
    )
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    correct_count = models.PositiveSmallIntegerField(default=0)
    total_count = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["started_at", "id"]

    def __str__(self):
        return f"Assessment attempt #{self.id} for resume #{self.resume_upload_id}"


class AssessmentAnswer(models.Model):
    resume_upload = models.ForeignKey(
        ResumeUpload,
        on_delete=models.CASCADE,
        related_name="assessment_answers",
        null=True,
        blank=True,
    )
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    assessment_attempt = models.ForeignKey(
        AssessmentAttempt,
        on_delete=models.SET_NULL,
        related_name="answers",
        null=True,
        blank=True,
    )
    answer_text = models.TextField(blank=True)
    score = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["assessment_attempt", "question"],
                name="unique_attempt_assessment_answer",
            )
        ]

    def __str__(self):
        return f"Assessment answer: {self.question.skill}"


class InterviewAnswer(models.Model):
    resume_upload = models.ForeignKey(
        ResumeUpload,
        on_delete=models.CASCADE,
        related_name="interview_answers",
        null=True,
        blank=True,
    )
    question = models.ForeignKey(Question, on_delete=models.PROTECT)
    answer_text = models.TextField()
    score = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Interview answer: {self.question.skill}"


class RoadmapItem(models.Model):
    resume_upload = models.ForeignKey(
        ResumeUpload, on_delete=models.CASCADE, related_name="roadmap_items"
    )
    text = models.TextField()
    position = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["position", "id"]

    def __str__(self):
        return self.text[:100]


class Score(models.Model):
    resume_upload = models.OneToOneField(
        ResumeUpload,
        on_delete=models.CASCADE,
        related_name="score",
        null=True,
        blank=True,
    )
    resume_match = models.PositiveSmallIntegerField(default=0)
    assessment = models.PositiveSmallIntegerField(null=True, blank=True)
    interview = models.PositiveSmallIntegerField(null=True, blank=True)
    overall = models.PositiveSmallIntegerField(default=0)

    def update_overall(self):
        self.overall = round(
            self.resume_match * 0.40
            + (self.assessment or 0) * 0.30
            + (self.interview or 0) * 0.30
        )
        self.save(update_fields=["assessment", "interview", "overall"])

    def __str__(self):
        return f"Scores for resume #{self.resume_upload_id}"
