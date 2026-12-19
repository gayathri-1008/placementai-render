from django.db import migrations, models
import django.db.models.deletion


COMPANY_NAMES = ["TCS", "Wipro", "Infosys"]


def seed_companies(apps, schema_editor):
    Company = apps.get_model("placement", "Company")
    db_alias = schema_editor.connection.alias
    for name in COMPANY_NAMES:
        Company.objects.using(db_alias).get_or_create(name=name)


class Migration(migrations.Migration):

    dependencies = [
        ("placement", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="Company",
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
                ("name", models.CharField(max_length=100, unique=True)),
            ],
            options={
                "verbose_name_plural": "companies",
                "ordering": ["id"],
            },
        ),
        migrations.AddField(
            model_name="resumeupload",
            name="company",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="resume_uploads",
                to="placement.company",
            ),
        ),
        migrations.RunPython(seed_companies, migrations.RunPython.noop),
    ]
