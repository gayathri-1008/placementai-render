from django.db import migrations, models
import django.db.models.deletion


QUESTION_DATA = [
    ("python", "What is the difference between a list and a tuple in Python?", "tuple"),
    ("java", "What is the difference between ArrayList and LinkedList?", "arraylist"),
    ("javascript", "Explain the difference between let, const, and var.", "let"),
    ("html", "What does HTML stand for?", "hypertext"),
    ("css", "What is the difference between margin and padding?", "margin"),
    ("sql", "What is the difference between WHERE and HAVING?", "group"),
    ("git", "What is the difference between git pull and git fetch?", "fetch"),
    ("dsa", "Which data structure follows FIFO?", "queue"),
    ("oops", "Name and explain one pillar of object-oriented programming.", "encapsulation"),
    ("django", "What is Django used for?", "web"),
    ("flask", "What is Flask used for?", "web"),
    ("rest api", "What does REST stand for?", "representational"),
    ("testing", "Why are automated tests important?", "bug"),
    ("machine learning", "Give a simple example of supervised machine learning.", "label"),
    ("deep learning", "How does deep learning differ from traditional machine learning?", "neural"),
    ("tensorflow", "What is TensorFlow commonly used for?", "neural"),
    ("pytorch", "What is PyTorch commonly used for?", "tensor"),
    ("nlp", "What is natural language processing?", "language"),
    ("pandas", "What is a Pandas DataFrame?", "table"),
    ("numpy", "What is NumPy commonly used for?", "array"),
    ("excel", "What is a pivot table used for?", "summar"),
    ("power bi", "What is Power BI used for?", "visual"),
    ("statistics", "What is the difference between mean and median?", "mean"),
    ("tableau", "What is Tableau used for?", "visual"),
]


def seed_questions(apps, schema_editor):
    Question = apps.get_model("placement", "Question")
    Question.objects.using(schema_editor.connection.alias).bulk_create(
        [
            Question(skill=skill, question_text=text, expected_answer=answer)
            for skill, text, answer in QUESTION_DATA
        ]
    )


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Question",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("skill", models.CharField(max_length=100)),
                ("question_text", models.TextField()),
                ("expected_answer", models.CharField(blank=True, max_length=100)),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="ResumeUpload",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("target_job_role", models.CharField(max_length=100)),
                ("uploaded_file", models.FileField(upload_to="resumes/")),
                ("extracted_text", models.TextField()),
                ("resume_match_percent", models.PositiveSmallIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
        ),
        migrations.CreateModel(
            name="RoadmapItem",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("text", models.TextField()),
                ("position", models.PositiveSmallIntegerField(default=0)),
                ("resume_upload", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="roadmap_items", to="placement.resumeupload")),
            ],
            options={"ordering": ["position", "id"]},
        ),
        migrations.CreateModel(
            name="Score",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("resume_match", models.PositiveSmallIntegerField(default=0)),
                ("assessment", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("interview", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("overall", models.PositiveSmallIntegerField(default=0)),
                ("resume_upload", models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="score", to="placement.resumeupload")),
            ],
        ),
        migrations.CreateModel(
            name="MissingSkill",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("skill_name", models.CharField(max_length=100)),
                ("resume_upload", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="missing_skills", to="placement.resumeupload")),
            ],
            options={"ordering": ["id"]},
        ),
        migrations.CreateModel(
            name="InterviewAnswer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("answer_text", models.TextField()),
                ("score", models.PositiveSmallIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="placement.question")),
                ("resume_upload", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="interview_answers", to="placement.resumeupload")),
            ],
        ),
        migrations.CreateModel(
            name="AssessmentAnswer",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("answer_text", models.TextField(blank=True)),
                ("score", models.PositiveSmallIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("question", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to="placement.question")),
                ("resume_upload", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name="assessment_answers", to="placement.resumeupload")),
            ],
        ),
        migrations.AddConstraint(
            model_name="question",
            constraint=models.UniqueConstraint(fields=("skill", "question_text"), name="unique_skill_question"),
        ),
        migrations.AddConstraint(
            model_name="assessmentanswer",
            constraint=models.UniqueConstraint(fields=("resume_upload", "question"), name="unique_resume_assessment_answer"),
        ),
        migrations.RunPython(seed_questions, migrations.RunPython.noop),
    ]
