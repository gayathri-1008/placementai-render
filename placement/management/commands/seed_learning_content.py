"""Management command to load curated offline learning modules into the database."""

from django.core.management.base import BaseCommand

from placement.learning_service import (
    get_or_create_skill,
    save_learning_content,
    validate_learning_payload,
)
from placement.seed_data import SEED_MODULES


class Command(BaseCommand):
    help = "Load curated offline seed learning content and questions for common skills."

    def handle(self, *args, **options):
        loaded_modules = 0
        loaded_questions = 0

        for skill_name, levels in SEED_MODULES.items():
            skill_obj = get_or_create_skill(skill_name)
            for level, payload in levels.items():
                validated = validate_learning_payload(
                    payload,
                    skill_obj.name,
                    level,
                    supports_coding=skill_obj.supports_coding,
                )
                if not validated:
                    self.stderr.write(
                        self.style.ERROR(
                            f"Seed validation failed for {skill_obj.name} level {level}."
                        )
                    )
                    continue
                lc = save_learning_content(
                    skill_obj,
                    company="__seed__",
                    role="__seed__",
                    level=level,
                    validated_payload=validated,
                    source="seed",
                    is_seed=True,
                )
                loaded_modules += 1
                loaded_questions += lc.questions.count()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {loaded_modules} learning module(s) and {loaded_questions} question(s) "
                f"across {len(SEED_MODULES)} skill(s)."
            )
        )
