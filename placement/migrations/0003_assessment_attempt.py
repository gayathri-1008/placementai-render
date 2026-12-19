from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("placement", "0002_company_and_resumeupload_company"),
    ]

    operations = [
        migrations.CreateModel(
            name="AssessmentAttempt",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("completed_at", models.DateTimeField(null=True, blank=True)),
                ("correct_count", models.PositiveSmallIntegerField(default=0)),
                ("total_count", models.PositiveSmallIntegerField(default=0)),
                (
                    "resume_upload",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="assessment_attempts",
                        to="placement.resumeupload",
                    ),
                ),
            ],
            options={
                "ordering": ["started_at", "id"],
            },
        ),
        migrations.AddField(
            model_name="assessmentanswer",
            name="assessment_attempt",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="answers",
                to="placement.assessmentattempt",
            ),
        ),
        migrations.RemoveConstraint(
            model_name="assessmentanswer",
            name="unique_resume_assessment_answer",
        ),
        migrations.AddConstraint(
            model_name="assessmentanswer",
            constraint=models.UniqueConstraint(
                fields=("assessment_attempt", "question"),
                name="unique_attempt_assessment_answer",
            ),
        ),
    ]
