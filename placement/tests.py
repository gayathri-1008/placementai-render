import json
from unittest.mock import patch

from django.contrib import admin
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from django.core.management import call_command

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


class PlacementFlowTests(TestCase):
    def test_seeded_questions_and_admin_registration(self):
        self.assertGreaterEqual(Question.objects.count(), 24)
        self.assertEqual(
            list(Company.objects.values_list("name", flat=True)),
            ["TCS", "Wipro", "Infosys"],
        )
        for model in (
            Company,
            ResumeUpload,
            MissingSkill,
            Question,
            AssessmentAnswer,
            AssessmentAttempt,
            InterviewAnswer,
            RoadmapItem,
            Score,
        ):
            self.assertIn(model, admin.site._registry)

    def test_home_renders_original_sections(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        for marker in (
            'id="front"',
            'id="resume"',
            'id="coding"',
            'id="interview"',
            'id="dashboard"',
            'id="targetCompany"',
            "Start Placement Journey",
        ):
            self.assertIn(marker, html)

    def test_full_placement_workflow_builtin(self):
        resume_file = SimpleUploadedFile(
            "resume.txt",
            b"Skilled in Python, Django, SQL, and Git.",
            content_type="text/plain",
        )
        missing_company_resp = self.client.post(
            "/api/resume/analyze/",
            {"resumeFile": resume_file, "role": "Python Developer"},
        )
        self.assertEqual(missing_company_resp.status_code, 400)
        self.assertEqual(
            missing_company_resp.json()["error"], "Please select a company first."
        )

        resume_file.seek(0)
        analyze_resp = self.client.post(
            "/api/resume/analyze/",
            {"resumeFile": resume_file, "company": "TCS", "role": "Python Developer"},
        )
        self.assertEqual(analyze_resp.status_code, 200)
        analyze_data = analyze_resp.json()
        self.assertEqual(analyze_data["role"], "Python Developer")
        self.assertEqual(analyze_data["resumeScore"], 50)
        self.assertEqual(
            analyze_data["missingSkills"], ["flask", "rest api", "testing", "oops"]
        )
        self.assertEqual(ResumeUpload.objects.count(), 1)
        self.assertEqual(ResumeUpload.objects.first().company.name, "TCS")
        self.assertEqual(MissingSkill.objects.count(), 4)
        self.assertGreaterEqual(RoadmapItem.objects.count(), 1)

        seen_questions = set()
        for index in range(4):
            questions_resp = self.client.get("/api/assessment/questions/")
            self.assertEqual(questions_resp.status_code, 200)
            questions = questions_resp.json()["questions"]
            self.assertEqual(len(questions), 1)
            question = questions[0]
            self.assertIn(question["skill"], analyze_data["missingSkills"])
            self.assertNotIn(question["id"], seen_questions)
            seen_questions.add(question["id"])
            submit_resp = self.client.post(
                "/api/assessment/submit/",
                data=json.dumps(
                    {
                        "questionId": question["id"],
                        "answer": (
                            "Flask is a lightweight web framework"
                            if question["skill"] == "flask"
                            else "short"
                        ),
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(submit_resp.status_code, 200)
            if index < 3:
                self.assertTrue(submit_resp.json()["hasNext"])
                next_resp = self.client.get("/api/assessment/questions/?next=1")
                self.assertEqual(next_resp.status_code, 200)
                self.assertEqual(len(next_resp.json()["questions"]), 1)
            else:
                self.assertFalse(submit_resp.json()["hasNext"])
                self.assertTrue(submit_resp.json()["completed"])

        self.assertEqual(AssessmentAnswer.objects.count(), 4)

        start_resp = self.client.post(
            "/api/mock-interview/",
            data=json.dumps({}),
            content_type="application/json",
        )
        self.assertEqual(start_resp.status_code, 200)
        self.assertFalse(start_resp.json()["useGemini"])

        for step in range(3):
            ans_resp = self.client.post(
                "/api/mock-interview/answer/",
                data=json.dumps(
                    {
                        "answer": "Flask is a micro web framework and encapsulation hides internal state."
                    }
                ),
                content_type="application/json",
            )
            self.assertEqual(ans_resp.status_code, 200)
            if step < 2:
                self.assertFalse(ans_resp.json()["finished"])
            else:
                self.assertTrue(ans_resp.json()["finished"])
                self.assertIsNotNone(ans_resp.json()["interviewScore"])

        self.assertEqual(InterviewAnswer.objects.count(), 3)

        roadmap_resp = self.client.get("/api/roadmap/")
        self.assertEqual(roadmap_resp.status_code, 200)
        self.assertGreaterEqual(len(roadmap_resp.json()["items"]), 4)

        dashboard_resp = self.client.get("/api/dashboard/")
        self.assertEqual(dashboard_resp.status_code, 200)
        dash = dashboard_resp.json()
        self.assertEqual(dash["resumeScore"], 50)
        self.assertEqual(dash["assessmentPercent"], 25)
        self.assertIsNotNone(dash["interviewPercent"])
        self.assertGreater(dash["overallScore"], 0)

    @patch("placement.views._call_gemini")
    def test_gemini_interview_mode(self, mock_gemini):
        mock_gemini.side_effect = [
            "Explain how Python generators work.",
            json.dumps(
                {
                    "score": 88,
                    "feedback": "Clear explanation of lazy evaluation.",
                    "next_question": "What is the GIL in Python?",
                }
            ),
            json.dumps(
                {
                    "score": 90,
                    "feedback": "Accurate summary of thread synchronization.",
                    "next_question": "How do you optimize SQL queries?",
                }
            ),
            json.dumps(
                {
                    "score": 92,
                    "feedback": "Good coverage of indexing and query plans.",
                }
            ),
        ]
        with self.settings(GEMINI_API_KEY="test-key"):
            start_resp = self.client.post(
                "/api/mock-interview/",
                data=json.dumps({}),
                content_type="application/json",
            )
            self.assertEqual(start_resp.status_code, 200)
            self.assertTrue(start_resp.json()["useGemini"])
            self.assertEqual(
                start_resp.json()["question"], "Explain how Python generators work."
            )

            for idx in range(3):
                resp = self.client.post(
                    "/api/mock-interview/answer/",
                    data=json.dumps({"answer": "Detailed technical response."}),
                    content_type="application/json",
                )
                self.assertEqual(resp.status_code, 200)
                if idx == 2:
                    self.assertTrue(resp.json()["finished"])
                    self.assertEqual(resp.json()["interviewScore"], 90)


class AssessmentScenarioTests(TestCase):
    def setUp(self):
        self.company = Company.objects.get(name="TCS")

    def create_resume(self, missing_skills):
        resume = ResumeUpload.objects.create(
            company=self.company,
            target_job_role="Python Developer",
            uploaded_file="resumes/test.txt",
            extracted_text="Python SQL Django Git",
            resume_match_percent=50,
        )
        MissingSkill.objects.bulk_create(
            [
                    MissingSkill(resume_upload=resume, skill_name=skill)
                    for skill in missing_skills
            ]
        )
        Score.objects.create(
            resume_upload=resume,
            resume_match=50,
            overall=20,
        )
        self.client.session["resume_upload_id"] = resume.id
        self.client.session.save()
        return resume

    def start_assessment(self):
        response = self.client.get("/api/assessment/questions/")
        self.assertEqual(response.status_code, 200)
        return response.json()

    def submit_answer(self, question_id, answer):
        return self.client.post(
            "/api/assessment/submit/",
            data=json.dumps({"questionId": question_id, "answer": answer}),
            content_type="application/json",
        )

    def test_random_missing_skill_and_question_are_selected(self):
        self.create_resume(["flask", "testing"])
        flask_question = Question.objects.get(skill="flask")
        testing_question = Question.objects.get(skill="testing")
        with patch(
            "placement.views.random.choice",
            side_effect=["testing", testing_question],
        ):
            data = self.start_assessment()
        self.assertEqual(data["question"]["skill"], "testing")
        self.assertEqual(data["question"]["id"], testing_question.id)
        self.assertNotEqual(data["question"]["id"], flask_question.id)

    def test_one_missing_skill_and_no_missing_skills(self):
        resume = self.create_resume(["flask"])
        data = self.start_assessment()
        self.assertEqual(data["question"]["skill"], "flask")
        self.assertEqual(data["total"], 1)

        resume.missing_skills.all().delete()
        self.client.session.pop("assessment_session", None)
        self.client.session.save()
        empty_data = self.start_assessment()
        self.assertEqual(empty_data["questions"], [])
        self.assertIn("No assessment questions", empty_data["message"])

    def test_missing_skill_without_questions_is_handled_gracefully(self):
        self.create_resume(["unknown skill"])
        data = self.start_assessment()
        self.assertEqual(data["questions"], [])
        self.assertIn("No assessment questions", data["message"])

    def test_multiple_questions_do_not_repeat_within_attempt(self):
        self.create_resume(["flask"])
        first = Question.objects.get(skill="flask")
        second = Question.objects.create(
            skill="flask",
            question_text="How do Flask blueprints organize an application?",
            expected_answer="blueprint",
        )
        with patch(
            "placement.views.random.choice",
            side_effect=["flask", first],
        ):
            first_data = self.start_assessment()
        self.assertEqual(first_data["question"]["id"], first.id)
        submit = self.submit_answer(first.id, "web framework")
        self.assertEqual(submit.status_code, 200)
        with patch(
            "placement.views.random.choice",
            side_effect=["flask", second],
        ):
            next_data = self.client.get(
                    "/api/assessment/questions/?next=1"
            ).json()
        self.assertEqual(next_data["question"]["id"], second.id)

    def test_refresh_returns_the_current_question(self):
        self.create_resume(["flask"])
        first_data = self.start_assessment()
        refreshed = self.client.get("/api/assessment/questions/").json()
        self.assertEqual(
            refreshed["question"]["id"], first_data["question"]["id"]
        )
        self.assertEqual(refreshed["questionNumber"], 1)

    def test_empty_correct_incorrect_and_duplicate_answer_records(self):
        self.create_resume(["flask"])
        first = Question.objects.get(skill="flask")
        Question.objects.create(
            skill="flask",
            question_text="How do Flask blueprints organize an application?",
            expected_answer="blueprint",
        )
        with patch(
            "placement.views.random.choice",
            side_effect=["flask", first],
        ):
            data = self.start_assessment()
        question_id = data["question"]["id"]

        empty = self.submit_answer(question_id, "   ")
        self.assertEqual(empty.status_code, 400)
        self.assertEqual(AssessmentAnswer.objects.count(), 0)

        correct = self.submit_answer(question_id, "Flask is a web framework")
        self.assertEqual(correct.status_code, 200)
        self.assertTrue(correct.json()["correct"])
        self.assertEqual(correct.json()["score"], 1)

        duplicate = self.submit_answer(question_id, "Flask is a web framework")
        self.assertEqual(duplicate.status_code, 200)
        self.assertEqual(AssessmentAnswer.objects.count(), 1)

        incorrect = self.submit_answer(question_id, "A long but unrelated sentence")
        self.assertEqual(incorrect.status_code, 200)
        self.assertFalse(incorrect.json()["correct"])
        self.assertEqual(AssessmentAnswer.objects.count(), 1)
        self.assertEqual(AssessmentAnswer.objects.get().score, 0)

    def test_second_attempt_starts_new_and_dashboard_uses_latest_score(self):
        self.create_resume(["flask"])
        first = self.start_assessment()
        first_submit = self.submit_answer(first["question"]["id"], "web framework")
        self.assertTrue(first_submit.json()["completed"])
        self.assertEqual(first_submit.json()["assessmentPercent"], 100)

        second = self.start_assessment()
        self.assertEqual(AssessmentAttempt.objects.count(), 2)
        second_submit = self.submit_answer(
            second["question"]["id"], "unrelated answer"
        )
        self.assertTrue(second_submit.json()["completed"])
        dashboard = self.client.get("/api/dashboard/").json()
        self.assertEqual(dashboard["assessmentPercent"], 0)
        self.assertEqual(dashboard["assessmentScore"], 0)
        self.assertEqual(dashboard["assessmentTotal"], 1)

    def test_found_skills_are_not_selected(self):
        self.create_resume(["flask"])
        data = self.start_assessment()
        self.assertEqual(data["question"]["skill"], "flask")
        self.assertNotEqual(data["question"]["skill"], "python")


def _fake_gemini_module_json(skill, level, include_write_code=True):
    q_types = ["mcq", "mcq", "short_answer", "predict_output", "write_code" if include_write_code else "short_answer"]
    questions = []
    for idx, q_type in enumerate(q_types, start=1):
        questions.append(
            {
                "type": q_type,
                "question": f"{skill} L{level} Q{idx} ({q_type})?",
                "code_snippet": "print(42)" if q_type == "predict_output" else "",
                "options": ["Option A", "Option B", "Option C", "Option D"] if q_type == "mcq" else [],
                "correct_answer": "Option A" if q_type == "mcq" else ("42" if q_type == "predict_output" else f"{skill} core concept"),
                "explanation": f"Explanation for {skill} L{level} Q{idx}.",
                "example": f"Example for {skill} L{level} Q{idx}.",
                "hint": f"Hint for {skill} Q{idx}.",
                "difficulty": "basics" if level == 1 else ("intermediate" if level == 2 else "company_level"),
                "topic": f"{skill} topic {idx}",
            }
        )
    return json.dumps(
        {
            "learn_content": {
                "title": f"{skill.title()} Level {level}",
                "explanation": f"Learn {skill} at level {level} from scratch.",
                "example": f"# {skill} example\nprint('hello')",
                "key_takeaways": ["Point 1", "Point 2", "Point 3"],
            },
            "questions": questions,
        }
    )


class LearningAssessmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_learning_content")

    def test_seed_command_loaded_13_skills_and_39_modules(self):
        self.assertGreaterEqual(Skill.objects.count(), 13)
        self.assertEqual(LearningContent.objects.filter(is_seed=True).count(), 39)

    def test_home_renders_new_learning_assessment_ui(self):
        html = self.client.get("/").content.decode("utf-8")
        self.assertIn("Learning Assessment", html)
        self.assertIn('id="learningSkillSidebar"', html)
        self.assertIn('id="nextMockInterviewBtn"', html)

    @patch("placement.learning_service.call_gemini_raw")
    def test_gemini_malformed_json_retries_and_caches(self, mock_gemini):
        resume_file = SimpleUploadedFile(
            "resume.txt",
            b"Skilled in Python, Django, SQL, Git.",
            content_type="text/plain",
        )
        self.client.post(
            "/api/resume/analyze/",
            {"resumeFile": resume_file, "company": "TCS", "role": "Python Developer"},
        )
        # 2 malformed responses, then 1 valid JSON on the 3rd attempt
        mock_gemini.side_effect = [
            "not valid json",
            '{"learn_content": {"explanation": "only"}, "questions": []}',
            _fake_gemini_module_json("flask", 1),
        ]
        with self.settings(GEMINI_API_KEY="fake-key"):
            resp = self.client.get("/api/learning/level/?skill=flask&level=1")
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertFalse(data["isFallback"])
            self.assertEqual(data["source"], "gemini")
            self.assertEqual(len(data["questions"]), 5)
            self.assertEqual(mock_gemini.call_count, 3)

            # Second request must hit DB cache without calling Gemini again
            resp2 = self.client.get("/api/learning/level/?skill=flask&level=1")
            self.assertEqual(resp2.status_code, 200)
            self.assertEqual(mock_gemini.call_count, 3)

    def test_fallback_seed_and_retry_error_for_unseeded_skill(self):
        resume_file = SimpleUploadedFile(
            "resume.txt",
            b"Skilled in Python, SQL.",
            content_type="text/plain",
        )
        # Data Analyst missing: excel, power bi, statistics, pandas, numpy, tableau
        self.client.post(
            "/api/resume/analyze/",
            {"resumeFile": resume_file, "company": "Infosys", "role": "Data Analyst"},
        )
        with self.settings(GEMINI_API_KEY=""):
            # Seeded skill ('statistics') falls back cleanly to DB seed content
            seeded_resp = self.client.get("/api/learning/level/?skill=statistics&level=1")
            self.assertEqual(seeded_resp.status_code, 200)
            self.assertTrue(seeded_resp.json()["isFallback"])
            self.assertEqual(len(seeded_resp.json()["questions"]), 5)

            # Unseeded skill ('excel') returns 503 retryable error when Gemini fails
            unseeded_resp = self.client.get("/api/learning/level/?skill=excel&level=1")
            self.assertEqual(unseeded_resp.status_code, 503)
            self.assertTrue(unseeded_resp.json()["retryable"])

    def _complete_skill_levels(self, skill, include_fail_then_retry=False):
        for level in (1, 2, 3):
            if level > 1 and include_fail_then_retry and level == 2:
                # Level 2 must be locked before Level 1 passes? Checked by caller before L1 pass.
                pass

            lvl_resp = self.client.get(f"/api/learning/level/?skill={skill}&level={level}")
            self.assertEqual(lvl_resp.status_code, 200, f"{skill} L{level}: {lvl_resp.content}")
            lvl_data = lvl_resp.json()
            questions = lvl_data["questions"]

            # Mark learn card read and verify persistence on refresh
            self.client.post(
                "/api/learning/learn-complete/",
                data=json.dumps({"skill": skill, "level": level}),
                content_type="application/json",
            )

            # Fail intentionally on L2 first if requested, then retry
            if include_fail_then_retry and level == 2:
                for q in questions:
                    ans_resp = self.client.post(
                        "/api/learning/answer/",
                        data=json.dumps({
                            "skill": skill,
                            "level": level,
                            "questionId": q["id"],
                            "action": "skip",
                        }),
                        content_type="application/json",
                    )
                    self.assertEqual(ans_resp.status_code, 200)
                self.assertFalse(ans_resp.json()["levelPassed"])
                # Level 3 must remain locked
                locked_resp = self.client.get(f"/api/learning/level/?skill={skill}&level=3")
                self.assertEqual(locked_resp.status_code, 403)

                retry_resp = self.client.post(
                    "/api/learning/retry/",
                    data=json.dumps({"skill": skill, "level": level}),
                    content_type="application/json",
                )
                self.assertEqual(retry_resp.status_code, 200)

            # Now answer all questions accurately using DB model answers for deterministic test pass
            last_res = None
            for idx, q in enumerate(questions):
                q_obj = Question.objects.get(id=q["id"])
                ans_resp = self.client.post(
                    "/api/learning/answer/",
                    data=json.dumps({
                        "skill": skill,
                        "level": level,
                        "questionId": q["id"],
                        "answer": q_obj.correct_answer,
                        "action": "submit",
                    }),
                    content_type="application/json",
                )
                self.assertEqual(ans_resp.status_code, 200)
                last_res = ans_resp.json()
                self.assertTrue(last_res["modelAnswer"])
                self.assertTrue(last_res["explanation"])

                if idx == 0:
                    # Verify refresh mid-level preserves learnCompleted and submitted answer
                    self.client.post(
                        "/api/learning/navigate/",
                        data=json.dumps({"skill": skill, "level": level, "questionIndex": 1}),
                        content_type="application/json",
                    )
                    refreshed = self.client.get(f"/api/learning/level/?skill={skill}&level={level}").json()
                    self.assertTrue(refreshed["progress"]["learnCompleted"])
                    self.assertEqual(refreshed["progress"]["currentQuestionIndex"], 1)
                    self.assertTrue(refreshed["questions"][0]["submitted"])

            self.assertTrue(last_res["levelCompleted"])
            self.assertTrue(last_res["levelPassed"])

    @patch("placement.views._call_gemini", return_value="Explain your strongest project.")
    @patch("placement.learning_service.call_gemini_raw")
    def test_three_company_role_combinations_end_to_end(self, mock_gemini, mock_interview_gemini):
        def dynamic_gemini_side_effect(prompt, json_mode=True):
            # Grading prompt
            if "Student Answer:" in prompt:
                return json.dumps({"score": 9, "feedback": "Accurate technical explanation."})
            # Generation prompt: extract skill and level
            skill = "skill"
            for line in prompt.splitlines():
                if line.startswith("Target Skill:"):
                    skill = line.split(":", 1)[1].strip().lower()
            lvl = 1
            if "Level 2 —" in prompt:
                lvl = 2
            elif "Level 3 —" in prompt:
                lvl = 3
            non_coding = skill in {"excel", "power bi", "tableau"}
            return _fake_gemini_module_json(skill, lvl, include_write_code=not non_coding)

        mock_gemini.side_effect = dynamic_gemini_side_effect

        combos = [
            ("TCS", "Python Developer", b"Python Django SQL Git"),
            ("Infosys", "Data Analyst", b"Python SQL"),
            ("Wipro", "AI Engineer", b"Python Pandas NumPy"),
        ]

        with self.settings(GEMINI_API_KEY="test-key"):
            for company, role, resume_bytes in combos:
                resume_file = SimpleUploadedFile(
                    "resume.txt", resume_bytes, content_type="text/plain"
                )
                analyze_resp = self.client.post(
                    "/api/resume/analyze/",
                    {"resumeFile": resume_file, "company": company, "role": role},
                )
                self.assertEqual(analyze_resp.status_code, 200)
                missing = analyze_resp.json()["missingSkills"]
                self.assertGreater(len(missing), 0)

                path_resp = self.client.get("/api/learning/path/")
                self.assertEqual(path_resp.status_code, 200)
                path_data = path_resp.json()
                self.assertEqual(path_data["company"], company)
                self.assertEqual(path_data["role"], role)
                self.assertEqual([s["name"] for s in path_data["skills"]], missing)
                self.assertFalse(path_data["allCompleted"])

                # Level 2 is locked before passing Level 1
                locked = self.client.get(f"/api/learning/level/?skill={missing[0]}&level=2")
                self.assertEqual(locked.status_code, 403)

                for idx, skill in enumerate(missing):
                    self._complete_skill_levels(skill, include_fail_then_retry=(idx == 0))
                    summary = self.client.get(f"/api/learning/summary/?skill={skill}").json()
                    self.assertTrue(summary["completed"])
                    self.assertEqual(len(summary["levels"]), 3)

                # Non-coding check for Data Analyst Excel skill
                if role == "Data Analyst":
                    excel_l2 = self.client.get("/api/learning/level/?skill=excel&level=2").json()
                    self.assertFalse(
                        any(q["type"] == "write_code" for q in excel_l2["questions"])
                    )

                final_path = self.client.get("/api/learning/path/").json()
                self.assertTrue(final_path["allCompleted"])

                # State persists after page refresh
                state_data = self.client.get("/api/state/").json()
                self.assertEqual(state_data["company"], company)
                self.assertEqual(state_data["role"], role)
                self.assertTrue(state_data["learningAllCompleted"])
                self.assertIsNotNone(state_data["assessmentPercent"])

                # Mock interview still works cleanly once unlocked
                iv_start = self.client.post(
                    "/api/mock-interview/",
                    data=json.dumps({}),
                    content_type="application/json",
                )
                self.assertEqual(iv_start.status_code, 200)

    def test_analyze_returns_missing_skills_and_restore_endpoint_works(self):
        resume_file = SimpleUploadedFile(
            "resume.txt", b"Python Django SQL Git", content_type="text/plain"
        )
        analyze_resp = self.client.post(
            "/api/resume/analyze/",
            {"resumeFile": resume_file, "company": "TCS", "role": "Python Developer"},
        )
        self.assertEqual(analyze_resp.status_code, 200)
        analyze_json = analyze_resp.json()
        self.assertEqual(analyze_json["company"], "TCS")
        self.assertEqual(analyze_json["role"], "Python Developer")
        self.assertEqual(analyze_json["missingSkills"], ["flask", "rest api", "testing", "oops"])
        self.assertEqual(analyze_json["missing_skills"], ["flask", "rest api", "testing", "oops"])

        # Clear all resumes so DB/session has none, then verify /api/learning/restore/ recovers from backup
        ResumeUpload.objects.all().delete()
        self.client.session.flush()

        path_err = self.client.get("/api/learning/path/")
        self.assertEqual(path_err.status_code, 400)

        restore_resp = self.client.post(
            "/api/learning/restore/",
            data=json.dumps({
                "company": "TCS",
                "role": "Python Developer",
                "missingSkills": ["flask", "rest api", "testing"],
                "resumeScore": 62,
            }),
            content_type="application/json",
        )
        self.assertEqual(restore_resp.status_code, 200)
        restored = restore_resp.json()
        self.assertEqual(restored["company"], "TCS")
        self.assertEqual(restored["role"], "Python Developer")
        self.assertEqual([s["name"] for s in restored["skills"]], ["flask", "rest api", "testing"])

