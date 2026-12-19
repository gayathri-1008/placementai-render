import http.client
import json
import os
import random
import re
import urllib.error
import urllib.request
from io import BytesIO

from django.conf import settings
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST
from django.utils import timezone
from pypdf import PdfReader

from .learning_config import (
    COMPANY_STYLES,
    LEVEL_DEFINITIONS,
    PASS_MARK_PERCENT,
    ROLE_FLAVORS,
)
from .learning_service import (
    LearningGenerationError,
    display_skill_name,
    evaluate_learning_answer,
    get_or_create_skill,
    get_or_generate_learning_content,
    normalize_skill_name,
)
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


ROLE_SKILLS = {
    "Software Developer": [
        "python",
        "java",
        "javascript",
        "html",
        "css",
        "sql",
        "git",
        "dsa",
        "oops",
    ],
    "Python Developer": [
        "python",
        "django",
        "flask",
        "sql",
        "rest api",
        "git",
        "testing",
        "oops",
    ],
    "AI Engineer": [
        "python",
        "machine learning",
        "deep learning",
        "tensorflow",
        "pytorch",
        "nlp",
        "pandas",
        "numpy",
    ],
    "Data Analyst": [
        "python",
        "sql",
        "excel",
        "power bi",
        "statistics",
        "pandas",
        "numpy",
        "tableau",
    ],
}

SKILL_PATTERNS = {
    "rest api": r"\brest(?:ful)?[\s_-]*apis?\b",
    "power bi": r"\bpower[\s_-]*bi\b",
    "oops": r"\boops?\b|\bobject[\s-]+oriented\b",
    "dsa": r"\bdsa\b|\bdata[\s-]+structures\b",
    "testing": r"\btesting\b|\bunit[\s-]+tests?\b|\bpytest\b",
}

INTERVIEW_QUESTION_COUNT = 3
GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash:generateContent"
)


def _get_gemini_api_key():
    """Return the configured Gemini API key from Django settings or environment."""
    return (
        getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    ).strip()


def _parse_json_body(request):
    """Parse a JSON request body, returning a dict or None on invalid JSON."""
    if not request.body:
        return {}
    try:
        data = json.loads(request.body.decode("utf-8"))
        return data if isinstance(data, dict) else None
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def _get_current_resume(request):
    """Resolve the active ResumeUpload for the session, falling back to latest."""
    resume_id = request.session.get("resume_upload_id")
    if resume_id:
        resume = ResumeUpload.objects.filter(id=resume_id).first()
        if resume:
            return resume
    return ResumeUpload.objects.order_by("-created_at", "-id").first()


def _get_or_create_score(resume):
    """Ensure a Score record exists for the given ResumeUpload."""
    score, _ = Score.objects.get_or_create(
        resume_upload=resume,
        defaults={
            "resume_match": resume.resume_match_percent,
            "overall": round(resume.resume_match_percent * 0.40),
        },
    )
    return score


def _skill_in_text(skill, text_lower):
    """Return True if the required skill is present in normalized resume text."""
    pattern = SKILL_PATTERNS.get(skill, rf"\b{re.escape(skill)}\b")
    return bool(re.search(pattern, text_lower))


def _extract_resume_text(uploaded_file):
    """Extract plain text from a PDF or TXT uploaded resume file."""
    filename = (uploaded_file.name or "").lower()
    raw_bytes = uploaded_file.read()
    uploaded_file.seek(0)

    if filename.endswith(".txt"):
        return raw_bytes.decode("utf-8", errors="ignore")

    if filename.endswith(".pdf"):
        reader = PdfReader(BytesIO(raw_bytes))
        pages = [(page.extract_text() or "") for page in reader.pages]
        return "\n".join(pages)

    raise ValueError("Only PDF and TXT files are supported.")


def _questions_for_skills(skills):
    """Return Question objects matching the given skill list, preserving order."""
    if not skills:
        return []
    query = Q()
    for skill in skills:
        query |= Q(skill__iexact=skill)
    by_skill = {
        q.skill.lower(): q
        for q in Question.objects.filter(learning_content__isnull=True).filter(query)
    }
    return [by_skill[s.lower()] for s in skills if s.lower() in by_skill]


def _assessment_question_groups(resume):
    """Group existing questions by missing skill, excluding found skills."""
    missing_skills = list(
        resume.missing_skills.values_list("skill_name", flat=True)
    )
    groups = {}
    for skill in missing_skills:
        questions = list(
            Question.objects.filter(
                learning_content__isnull=True, skill__iexact=skill
            ).order_by("id")
        )
        if questions:
            groups[skill.lower()] = questions
    return groups


def _assessment_session(request):
    """Return the active assessment session data, if it belongs to the current resume."""
    resume = _get_current_resume(request)
    data = request.session.get("assessment_session")
    if not data or not resume:
        return None
    attempt = AssessmentAttempt.objects.filter(
        id=data.get("attempt_id"), resume_upload=resume
    ).first()
    if not attempt or attempt.completed_at:
        request.session.pop("assessment_session", None)
        return None
    return data


def _start_assessment_attempt(request, resume):
    """Create a fresh assessment attempt and initialize its session state."""
    attempt = AssessmentAttempt.objects.create(resume_upload=resume)
    session_data = {
        "attempt_id": attempt.id,
        "used_question_ids": [],
        "current_question_id": None,
        "answered_question_ids": [],
        "feedback_by_question": {},
    }
    request.session["assessment_session"] = session_data
    return attempt, session_data


def _select_assessment_question(request, resume, session_data):
    """Randomly select a missing skill and an unused question for that skill."""
    groups = _assessment_question_groups(resume)
    used_ids = session_data.get("used_question_ids", [])
    used_id_set = set(used_ids)
    available_by_skill = {
        skill: [q for q in questions if q.id not in used_id_set]
        for skill, questions in groups.items()
    }
    available_by_skill = {
        skill: questions
        for skill, questions in available_by_skill.items()
        if questions
    }
    if not available_by_skill:
        return None

    skill = random.choice(list(available_by_skill))
    question = random.choice(available_by_skill[skill])
    used_ids.append(question.id)
    session_data["used_question_ids"] = used_ids
    session_data["current_question_id"] = question.id
    request.session["assessment_session"] = session_data
    return question


def _assessment_question_payload(resume, session_data, question):
    """Build the one-question assessment API payload."""
    groups = _assessment_question_groups(resume)
    total = len({q.id for questions in groups.values() for q in questions})
    used = session_data.get("used_question_ids", [])
    answered = session_data.get("answered_question_ids", [])
    current_id = question.id
    question_number = used.index(current_id) + 1 if current_id in used else len(used)
    progress = round((len(answered) / total) * 100) if total else 0
    remaining = total - len(used)
    feedback = session_data.get("feedback_by_question", {}).get(str(current_id))
    return {
        "questions": [
            {
                "id": question.id,
                "skill": question.skill,
                "questionText": question.question_text,
            }
        ],
        "question": {
            "id": question.id,
            "skill": question.skill,
            "questionText": question.question_text,
        },
        "questionNumber": question_number,
        "total": total,
        "progress": progress,
        "hasNext": remaining > 0,
        "answered": current_id in answered,
        "feedback": feedback,
    }


def _complete_assessment_attempt(resume, attempt):
    """Finalize an attempt, save its score, and update the dashboard score."""
    answers = attempt.answers.all()
    correct_count = sum(answer.score for answer in answers)
    total_count = attempt.total_count
    if not total_count:
        total_count = attempt.answers.count()
    attempt.correct_count = correct_count
    attempt.total_count = total_count
    attempt.completed_at = timezone.now()
    attempt.save(
        update_fields=["correct_count", "total_count", "completed_at"]
    )

    assessment_percent = (
        round((correct_count / total_count) * 100) if total_count else 0
    )
    score_obj = _get_or_create_score(resume)
    score_obj.assessment = assessment_percent
    score_obj.update_overall()
    _generate_roadmap_items(resume)
    return correct_count, total_count, assessment_percent


def _build_state_payload(resume):
    """Build the unified state and dashboard JSON payload for a ResumeUpload."""
    if not resume:
        return {
            "company": "",
            "role": "",
            "foundSkills": [],
            "missingSkills": [],
            "resumeScore": 0,
            "assessmentScore": None,
            "assessmentTotal": None,
            "interviewScore": None,
            "assessmentPercent": None,
            "interviewPercent": None,
            "overallScore": 0,
            "learningAllCompleted": False,
        }

    company_name = resume.company.name if resume.company else ""
    role = resume.target_job_role
    missing_skills = list(resume.missing_skills.values_list("skill_name", flat=True))
    required_skills = ROLE_SKILLS.get(role, [])
    missing_lower = {s.lower() for s in missing_skills}
    found_skills = [s for s in required_skills if s.lower() not in missing_lower]

    latest_attempt = (
        resume.assessment_attempts.filter(completed_at__isnull=False)
        .order_by("-completed_at", "-id")
        .first()
    )
    if latest_attempt:
        assessment_score = latest_attempt.correct_count
        assessment_total = latest_attempt.total_count
    else:
        assessment_score = None
        assessment_total = len(_questions_for_skills(missing_skills)) or None

    score_obj = Score.objects.filter(resume_upload=resume).first()
    assessment_percent = score_obj.assessment if score_obj else None
    interview_percent = score_obj.interview if score_obj else None
    overall_score = (
        score_obj.overall if score_obj else round(resume.resume_match_percent * 0.40)
    )

    path_payload = _get_learning_path_payload(resume)

    return {
        "company": company_name,
        "role": role,
        "foundSkills": found_skills,
        "missingSkills": missing_skills,
        "missing_skills": missing_skills,
        "resumeScore": resume.resume_match_percent,
        "assessmentScore": assessment_score,
        "assessmentTotal": assessment_total,
        "interviewScore": interview_percent,
        "assessmentPercent": assessment_percent,
        "interviewPercent": interview_percent,
        "overallScore": overall_score,
        "learningAllCompleted": path_payload["allCompleted"],
    }


def _select_interview_questions(resume):
    """Choose up to INTERVIEW_QUESTION_COUNT DB Question rows for mock interview."""
    selected = []
    seen_ids = set()

    if resume:
        missing = list(resume.missing_skills.values_list("skill_name", flat=True))
        for q in _questions_for_skills(missing):
            if q.id not in seen_ids:
                selected.append(q)
                seen_ids.add(q.id)
        for q in _questions_for_skills(ROLE_SKILLS.get(resume.target_job_role, [])):
            if q.id not in seen_ids and len(selected) < INTERVIEW_QUESTION_COUNT:
                selected.append(q)
                seen_ids.add(q.id)

    if len(selected) < INTERVIEW_QUESTION_COUNT:
        for q in Question.objects.filter(learning_content__isnull=True).exclude(
            id__in=seen_ids
        ):
            selected.append(q)
            seen_ids.add(q.id)
            if len(selected) >= INTERVIEW_QUESTION_COUNT:
                break

    return selected[:INTERVIEW_QUESTION_COUNT]


def _call_gemini(prompt):
    """Call the Gemini REST API and return raw text output, or None on failure."""
    api_key = _get_gemini_api_key()
    if not api_key:
        return None

    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.4},
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{GEMINI_ENDPOINT}?key={api_key}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = json.loads(response.read().decode("utf-8"))
        candidates = body.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        return parts[0].get("text", "").strip() if parts else None
    except (
        urllib.error.URLError,
        http.client.HTTPException,
        OSError,
        TimeoutError,
        ValueError,
        KeyError,
        IndexError,
    ):
        return None


def _parse_gemini_json(text):
    """Extract a JSON object from a Gemini text response if present."""
    if not text:
        return None
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL)
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def _evaluate_builtin_answer(question, answer):
    """Score a mock interview answer locally and return (score_0_to_100, feedback)."""
    normalized = answer.lower()
    words = len(answer.split())
    expected = (question.expected_answer or "").strip().lower()
    matched_keyword = bool(expected and expected in normalized)

    if matched_keyword and words >= 20:
        score = 95
        feedback = (
            f"Strong answer for {question.skill}. You covered the key concept clearly "
            "with solid supporting detail."
        )
    elif matched_keyword and words >= 8:
        score = 82
        feedback = (
            f"Good answer for {question.skill}. Adding a concrete project or code "
            "example would make it even stronger."
        )
    elif matched_keyword:
        score = 70
        feedback = (
            f"Correct core idea for {question.skill}, though a longer explanation "
            "would help in an interview."
        )
    elif words >= 15:
        score = 62
        feedback = (
            f"Reasonable explanation for {question.skill}. Be sure to mention core "
            "terminology and trade-offs directly."
        )
    elif words >= 6:
        score = 48
        feedback = (
            f"Brief response for {question.skill}. Expand with definitions and "
            "real-world use cases."
        )
    else:
        score = 25
        feedback = (
            f"Too short to evaluate {question.skill} thoroughly. Explain the concept "
            "in complete sentences."
        )
    return score, feedback


def _generate_roadmap_items(resume):
    """Build and persist RoadmapItem rows for a ResumeUpload, returning API items."""
    missing_skills = list(resume.missing_skills.values_list("skill_name", flat=True))
    weak_skills = list(
        resume.assessment_answers.filter(score=0)
        .select_related("question")
        .values_list("question__skill", flat=True)
    )
    learning_weak_topics = []
    for prog in resume.learning_progress.select_related("skill").all():
        if prog.weak_topics:
            for topic in prog.weak_topics:
                learning_weak_topics.append(f"{prog.skill.display_name}: {topic}")
    score_obj = Score.objects.filter(resume_upload=resume).first()

    items = [
        {
            "heading": f"Target Role: {resume.target_job_role}",
            "text": (
                f"Current resume match is {resume.resume_match_percent}%. "
                + (
                    f"Focus on closing {len(missing_skills)} skill gap(s): "
                    f"{', '.join(missing_skills)}."
                    if missing_skills
                    else "Your resume covers all required core skills for this role."
                )
            ),
        }
    ]

    for index, skill in enumerate(missing_skills, start=1):
        items.append(
            {
                "heading": f"Step {index}: Learn {display_skill_name(skill)}",
                "text": (
                    f"Complete Levels 1-3 for {display_skill_name(skill)} in the Learning Assessment "
                    f"and add a verifiable {skill} project or bullet point to your resume."
                ),
            }
        )

    combined_weak = list(dict.fromkeys([*weak_skills, *learning_weak_topics]))
    if combined_weak:
        items.append(
            {
                "heading": "Assessment Follow-Up",
                "text": (
                    "Review your assessment explanations and revise: "
                    f"{', '.join(combined_weak[:8])}."
                ),
            }
        )

    interview_score = score_obj.interview if score_obj else None
    items.append(
        {
            "heading": "Interview & Portfolio Readiness",
            "text": (
                f"Your latest mock interview score is {interview_score}%. "
                "Practice explaining trade-offs aloud and refine STAR project stories."
                if interview_score is not None
                else "Complete the mock interview to benchmark your technical communication."
            ),
        }
    )

    resume.roadmap_items.all().delete()
    RoadmapItem.objects.bulk_create(
        [
            RoadmapItem(
                resume_upload=resume,
                text=f"{item['heading']}\n{item['text']}",
                position=idx,
            )
            for idx, item in enumerate(items)
        ]
    )
    return items


@require_GET
@ensure_csrf_cookie
def home(request):
    """Render the single-page PlacementAI template."""
    return render(request, "index.html")


@require_GET
def state(request):
    """Return the saved placement state for initial page load."""
    resume = _get_current_resume(request)
    return JsonResponse(_build_state_payload(resume))


@require_POST
def analyze_resume(request):
    """Extract text from an uploaded resume, compute skill gaps, and persist results."""
    uploaded_file = request.FILES.get("resumeFile")
    company_name = (request.POST.get("company") or "").strip()
    role = (request.POST.get("role") or "").strip()

    if not company_name:
        return JsonResponse({"error": "Please select a company first."}, status=400)
    company = Company.objects.filter(name=company_name).first()
    if not company:
        return JsonResponse({"error": "Please select a valid company."}, status=400)
    if not uploaded_file:
        return JsonResponse(
            {"error": "Please upload a PDF or TXT resume first."}, status=400
        )
    if role not in ROLE_SKILLS:
        return JsonResponse({"error": "Please select a valid target job role."}, status=400)

    try:
        extracted_text = _extract_resume_text(uploaded_file)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception:
        return JsonResponse(
            {"error": "Could not read the uploaded resume file."}, status=400
        )

    if not extracted_text.strip():
        return JsonResponse(
            {"error": "No readable text was found in the uploaded resume."}, status=400
        )

    required_skills = ROLE_SKILLS[role]
    text_lower = extracted_text.lower()
    found_skills = [s for s in required_skills if _skill_in_text(s, text_lower)]
    missing_skills = [s for s in required_skills if s not in found_skills]
    resume_score = round((len(found_skills) / len(required_skills)) * 100)

    resume = ResumeUpload.objects.create(
        company=company,
        target_job_role=role,
        uploaded_file=uploaded_file,
        extracted_text=extracted_text,
        resume_match_percent=resume_score,
    )
    MissingSkill.objects.bulk_create(
        [
            MissingSkill(resume_upload=resume, skill_name=skill)
            for skill in missing_skills
        ]
    )
    Score.objects.create(
        resume_upload=resume,
        resume_match=resume_score,
        overall=round(resume_score * 0.40),
    )
    _generate_roadmap_items(resume)

    request.session["resume_upload_id"] = resume.id
    request.session.pop("interview_session", None)
    request.session.pop("assessment_session", None)

    return JsonResponse(
        {
            "company": company.name,
            "role": role,
            "foundSkills": found_skills,
            "missingSkills": missing_skills,
            "missing_skills": missing_skills,
            "resumeScore": resume_score,
        }
    )


@require_GET
def assessment_questions(request):
    """Return one randomly selected missing-skill question for the active attempt."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse(
            {"questions": [], "message": "Analyze your resume first."}
        )

    groups = _assessment_question_groups(resume)
    if not groups:
        return JsonResponse(
            {
                "questions": [],
                "message": "No assessment questions are available for your missing skills.",
            }
        )

    session_data = _assessment_session(request)
    attempt = None
    if session_data:
        attempt = AssessmentAttempt.objects.filter(
            id=session_data["attempt_id"], resume_upload=resume
        ).first()
    if not session_data or not attempt:
        attempt, session_data = _start_assessment_attempt(request, resume)

    current_id = session_data.get("current_question_id")
    advance = request.GET.get("next") == "1"
    answered = session_data.get("answered_question_ids", [])
    current = Question.objects.filter(id=current_id).first()

    if advance and current_id in answered:
        question = _select_assessment_question(request, resume, session_data)
    elif current and not advance:
        question = current
    elif current and advance:
        return JsonResponse(
            {"error": "Submit your current answer before continuing."}, status=400
        )
    else:
        question = _select_assessment_question(request, resume, session_data)

    if not question:
        correct_count, total_count, assessment_percent = (
            _complete_assessment_attempt(resume, attempt)
        )
        request.session.pop("assessment_session", None)
        return JsonResponse(
            {
                "questions": [],
                "completed": True,
                "score": correct_count,
                "total": total_count,
                "assessmentPercent": assessment_percent,
            }
        )

    payload = _assessment_question_payload(resume, session_data, question)
    payload["attemptId"] = attempt.id
    payload["completed"] = False
    return JsonResponse(payload)


@require_POST
def submit_assessment(request):
    """Grade submitted coding assessment answers and update stored scores."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse(
            {"error": "Analyze your resume first to take the assessment."}, status=400
        )

    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    answers_payload = payload.get("answers")
    if isinstance(answers_payload, list):
        if not answers_payload:
            return JsonResponse(
                {"error": "No assessment answers submitted."}, status=400
            )
        resume_missing = set(
            resume.missing_skills.values_list("skill_name", flat=True)
        )
        resume_missing = {skill.lower() for skill in resume_missing}
        attempt = AssessmentAttempt.objects.create(resume_upload=resume)
        correct_count = 0
        total_count = 0
        for entry in answers_payload:
            if not isinstance(entry, dict):
                continue
            question = Question.objects.filter(id=entry.get("questionId")).first()
            if not question or question.skill.lower() not in resume_missing:
                continue
            answer_text = str(entry.get("answer") or "").strip()
            expected = (question.expected_answer or "").strip().lower()
            is_correct = bool(expected and expected in answer_text.lower())
            item_score = 1 if is_correct else 0
            correct_count += item_score
            total_count += 1
            AssessmentAnswer.objects.update_or_create(
                assessment_attempt=attempt,
                question=question,
                defaults={
                    "resume_upload": resume,
                    "answer_text": answer_text,
                    "score": item_score,
                },
            )

        if total_count == 0:
            attempt.delete()
            return JsonResponse(
                {"error": "No valid assessment questions found."}, status=400
            )

        attempt.total_count = total_count
        attempt.save(update_fields=["total_count"])
        correct_count, total_count, assessment_percent = (
            _complete_assessment_attempt(resume, attempt)
        )
        return JsonResponse(
            {
                "score": correct_count,
                "total": total_count,
                "assessmentPercent": assessment_percent,
            }
        )

    session_data = _assessment_session(request)
    if not session_data:
        return JsonResponse(
            {"error": "Start an assessment before submitting an answer."}, status=400
        )
    attempt = AssessmentAttempt.objects.filter(
        id=session_data["attempt_id"], resume_upload=resume
    ).first()
    if not attempt:
        return JsonResponse({"error": "Assessment attempt not found."}, status=400)

    question_id = payload.get("questionId")
    current_id = session_data.get("current_question_id")
    if question_id != current_id:
        return JsonResponse(
            {"error": "This answer does not match the current question."}, status=400
        )
    question = Question.objects.filter(id=current_id).first()
    if not question:
        return JsonResponse({"error": "Assessment question not found."}, status=400)

    answer_text = str(payload.get("answer") or "").strip()
    if not answer_text:
        return JsonResponse({"error": "Please write your answer first."}, status=400)

    expected = (question.expected_answer or "").strip().lower()
    is_correct = bool(expected and expected in answer_text.lower())
    AssessmentAnswer.objects.update_or_create(
        assessment_attempt=attempt,
        question=question,
        defaults={
            "resume_upload": resume,
            "answer_text": answer_text,
            "score": 1 if is_correct else 0,
        },
    )
    answered_ids = set(session_data.get("answered_question_ids", []))
    answered_ids.add(question.id)
    session_data["answered_question_ids"] = list(answered_ids)
    feedback = (
        f"Correct. Your answer covers the key concept for {question.skill}."
        if is_correct
        else f"Incorrect. Include the key concept for {question.skill} in your answer."
    )
    feedback_by_question = session_data.get("feedback_by_question", {})
    feedback_by_question[str(question.id)] = feedback
    session_data["feedback_by_question"] = feedback_by_question
    request.session["assessment_session"] = session_data

    groups = _assessment_question_groups(resume)
    total = len({q.id for questions in groups.values() for q in questions})
    used_ids = set(session_data.get("used_question_ids", []))
    has_next = any(
        q.id not in used_ids
        for questions in groups.values()
        for q in questions
    )
    correct_count = sum(answer.score for answer in attempt.answers.all())
    current_total = len(answered_ids)
    if not has_next:
        attempt.total_count = total
        attempt.save(update_fields=["total_count"])
        correct_count, total_count, assessment_percent = (
            _complete_assessment_attempt(resume, attempt)
        )
        request.session.pop("assessment_session", None)
    else:
        assessment_percent = round((correct_count / current_total) * 100)

    return JsonResponse(
        {
            "score": correct_count,
            "total": total if not has_next else current_total,
            "assessmentPercent": assessment_percent,
            "correct": is_correct,
            "feedback": feedback,
            "hasNext": has_next,
            "completed": not has_next,
        }
    )


@require_POST
def start_interview(request):
    """Initialize a mock interview session using Gemini (if configured) or built-in questions."""
    resume = _get_current_resume(request)
    questions = _select_interview_questions(resume)
    if not questions:
        return JsonResponse({"error": "No interview questions are available."}, status=400)

    role = resume.target_job_role if resume else "Software Developer"
    missing_skills = (
        list(resume.missing_skills.values_list("skill_name", flat=True)) if resume else []
    )
    use_gemini = bool(_get_gemini_api_key())

    question_texts = [q.question_text for q in questions]
    if use_gemini:
        focus = ", ".join(missing_skills) if missing_skills else role
        gemini_question = _call_gemini(
            f"You are a technical interviewer for a {role} candidate. "
            f"Ask one concise first interview question focused on: {focus}. "
            "Return only the question text."
        )
        if gemini_question:
            question_texts[0] = gemini_question

    request.session["interview_session"] = {
        "resume_id": resume.id if resume else None,
        "role": role,
        "missing_skills": missing_skills,
        "use_gemini": use_gemini,
        "question_ids": [q.id for q in questions],
        "question_texts": question_texts,
        "current_index": 0,
        "scores": [],
    }

    return JsonResponse(
        {
            "useGemini": use_gemini,
            "question": question_texts[0],
        }
    )


@require_POST
def answer_interview(request):
    """Evaluate a mock interview answer, persist it, and return feedback or final score."""
    session_data = request.session.get("interview_session")
    if not session_data:
        return JsonResponse(
            {"error": "Please start the mock interview first."}, status=400
        )

    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    answer_text = str(payload.get("answer") or "").strip()
    if not answer_text:
        return JsonResponse({"error": "Please write your answer first."}, status=400)

    question_ids = session_data.get("question_ids", [])
    question_texts = session_data.get("question_texts", [])
    idx = session_data.get("current_index", 0)
    if idx >= len(question_ids):
        return JsonResponse(
            {"error": "Mock interview is already completed. Start a new one to retry."},
            status=400,
        )

    question = Question.objects.filter(id=question_ids[idx]).first()
    if not question:
        return JsonResponse({"error": "Interview question not found."}, status=400)

    resume = (
        ResumeUpload.objects.filter(id=session_data.get("resume_id")).first()
        or _get_current_resume(request)
    )
    asked_question = question_texts[idx]
    has_next = (idx + 1) < len(question_ids)

    score = None
    feedback = None
    next_question = question_texts[idx + 1] if has_next else None

    if session_data.get("use_gemini") and _get_gemini_api_key():
        next_skill = (
            Question.objects.filter(id=question_ids[idx + 1]).values_list("skill", flat=True).first()
            if has_next
            else ""
        )
        prompt = (
            f"Role: {session_data.get('role', 'Software Developer')}. "
            f"Question asked: {asked_question}\n"
            f"Candidate answer: {answer_text}\n"
            'Respond ONLY as valid JSON with keys "score" (integer 0-100), '
            '"feedback" (1-2 concise sentences)'
            + (
                f', and "next_question" (one concise technical follow-up question about {next_skill}).'
                if has_next
                else "."
            )
        )
        gemini_data = _parse_gemini_json(_call_gemini(prompt))
        if gemini_data and isinstance(gemini_data.get("score"), (int, float)):
            score = max(0, min(100, int(round(gemini_data["score"]))))
            feedback = str(gemini_data.get("feedback") or "").strip() or None
            if has_next and gemini_data.get("next_question"):
                next_question = str(gemini_data["next_question"]).strip()
                question_texts[idx + 1] = next_question

    if score is None or not feedback:
        score, feedback = _evaluate_builtin_answer(question, answer_text)

    InterviewAnswer.objects.create(
        resume_upload=resume,
        question=question,
        answer_text=answer_text,
        score=score,
    )

    scores = session_data.get("scores", [])
    scores.append(score)
    session_data["scores"] = scores
    session_data["current_index"] = idx + 1
    session_data["question_texts"] = question_texts

    if not has_next:
        avg_score = round(sum(scores) / len(scores))
        if resume:
            score_obj = _get_or_create_score(resume)
            score_obj.interview = avg_score
            score_obj.update_overall()
            _generate_roadmap_items(resume)
        request.session.pop("interview_session", None)
        return JsonResponse(
            {
                "feedback": feedback,
                "finished": True,
                "interviewScore": avg_score,
            }
        )

    request.session["interview_session"] = session_data
    return JsonResponse(
        {
            "feedback": feedback,
            "finished": False,
            "nextQuestion": next_question,
        }
    )


@require_GET
def roadmap(request):
    """Return personalized learning roadmap items for the active resume."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse(
            {"error": "Analyze your resume to generate your roadmap."}, status=400
        )

    items = _generate_roadmap_items(resume)
    return JsonResponse({"items": items})


@require_GET
def dashboard(request):
    """Return dashboard readiness metrics for the active resume."""
    resume = _get_current_resume(request)
    return JsonResponse(_build_state_payload(resume))


def _resolve_resume_missing_skill(resume, raw_skill):
    """Verify and return (missing_skill_name, Skill) for the active resume."""
    target = normalize_skill_name(raw_skill)
    if not target:
        return None, None
    missing_names = list(resume.missing_skills.values_list("skill_name", flat=True))
    for name in missing_names:
        if normalize_skill_name(name) == target:
            return name, get_or_create_skill(name)
    return None, None


def _is_level_passed(progress):
    return bool(
        progress
        and (
            progress.status == UserProgress.STATUS_PASSED
            or progress.best_score >= PASS_MARK_PERCENT
        )
    )


def _get_learning_path_payload(resume):
    """Build the full dynamic learning path across all missing skills for a resume."""
    company = resume.company.name if resume.company else "TCS"
    role = resume.target_job_role
    missing_skills = list(resume.missing_skills.values_list("skill_name", flat=True))

    progress_rows = {
        (p.skill.name, p.level): p
        for p in UserProgress.objects.filter(resume_upload=resume).select_related("skill")
    }

    skills_payload = []
    for raw_skill in missing_skills:
        skill_obj = get_or_create_skill(raw_skill)
        levels_payload = []
        passed_count = 0
        any_started = False
        partial_fraction = 0.0

        for lvl_num in (1, 2, 3):
            lvl_meta = LEVEL_DEFINITIONS[lvl_num]
            prog = progress_rows.get((skill_obj.name, lvl_num))
            prev_prog = progress_rows.get((skill_obj.name, lvl_num - 1)) if lvl_num > 1 else None
            unlocked = True if lvl_num == 1 else _is_level_passed(prev_prog)

            status = prog.status if prog else UserProgress.STATUS_NOT_STARTED
            score = prog.score if prog else 0
            best_score = prog.best_score if prog else 0
            answered_count = prog.answered_count if prog else 0
            total_questions = prog.total_questions if prog else 0
            attempt_number = prog.attempt_number if prog else 1

            if status != UserProgress.STATUS_NOT_STARTED or (prog and prog.learn_completed):
                any_started = True

            if _is_level_passed(prog):
                passed_count += 1
            elif prog and total_questions > 0 and answered_count > 0:
                partial_fraction += min(0.85, answered_count / total_questions) * 0.5

            levels_payload.append(
                {
                    "level": lvl_num,
                    "name": lvl_meta["name"],
                    "description": lvl_meta["description"],
                    "unlocked": unlocked,
                    "status": status,
                    "passed": _is_level_passed(prog),
                    "score": score,
                    "bestScore": best_score,
                    "answeredCount": answered_count,
                    "totalQuestions": total_questions,
                    "attemptNumber": attempt_number,
                }
            )

        if passed_count == 3:
            skill_status = "completed"
            skill_status_label = "Completed"
            progress_percent = 100
        elif any_started or passed_count > 0:
            skill_status = "in_progress"
            skill_status_label = "In progress"
            progress_percent = min(99, round(((passed_count + partial_fraction) / 3) * 100))
        else:
            skill_status = "not_started"
            skill_status_label = "Not started"
            progress_percent = 0

        skills_payload.append(
            {
                "name": skill_obj.name,
                "displayName": skill_obj.display_name,
                "supportsCoding": skill_obj.supports_coding,
                "status": skill_status,
                "statusLabel": skill_status_label,
                "progressPercent": progress_percent,
                "passedLevels": passed_count,
                "levels": levels_payload,
            }
        )

    all_completed = (len(skills_payload) == 0) or all(
        s["status"] == "completed" for s in skills_payload
    )
    overall_progress = (
        round(sum(s["progressPercent"] for s in skills_payload) / len(skills_payload))
        if skills_payload
        else 100
    )

    return {
        "company": company,
        "companyLabel": COMPANY_STYLES.get(company, {}).get("label", company),
        "companyStyle": COMPANY_STYLES.get(company, {}).get("style", ""),
        "role": role,
        "roleFlavor": ROLE_FLAVORS.get(role, ""),
        "passMark": PASS_MARK_PERCENT,
        "skills": skills_payload,
        "allCompleted": all_completed,
        "overallProgressPercent": overall_progress,
    }


def _sync_resume_learning_score(resume):
    """Update Score.assessment, Score.overall, and RoadmapItems from UserProgress."""
    missing_skills = list(resume.missing_skills.values_list("skill_name", flat=True))
    if not missing_skills:
        return
    progress_rows = list(UserProgress.objects.filter(resume_upload=resume))
    finished_rows = [
        p
        for p in progress_rows
        if p.status in (UserProgress.STATUS_PASSED, UserProgress.STATUS_FAILED)
    ]
    if not finished_rows:
        return

    total_slots = len(missing_skills) * 3
    score_sum = sum(p.best_score for p in progress_rows)
    assessment_percent = round(score_sum / total_slots) if total_slots else 0

    score_obj = _get_or_create_score(resume)
    score_obj.assessment = assessment_percent
    score_obj.update_overall()
    _generate_roadmap_items(resume)


def _serialize_learning_question(question, answer_obj=None, reveal_feedback=False):
    """Serialize a Question for the Learning Assessment UI."""
    payload = {
        "id": question.id,
        "type": question.question_type,
        "question": question.question_text,
        "codeSnippet": question.code_snippet,
        "options": question.options or [],
        "difficulty": question.difficulty,
        "topic": question.topic or display_skill_name(question.skill),
        "order": question.order,
        "hasHint": bool(question.hint),
        "submitted": False,
        "skipped": False,
    }
    if answer_obj and (not answer_obj.is_skipped or reveal_feedback):
        payload.update(
            {
                "submitted": not answer_obj.is_skipped,
                "skipped": answer_obj.is_skipped,
                "userAnswer": answer_obj.answer_text,
                "isCorrect": answer_obj.is_correct,
                "scoreOutOf10": answer_obj.score_out_of_10,
                "feedback": answer_obj.feedback,
                "modelAnswer": question.correct_answer or question.expected_answer,
                "explanation": question.explanation,
                "example": question.example,
                "hintUsed": answer_obj.hint_used,
            }
        )
        if answer_obj.hint_used:
            payload["hint"] = question.hint
    return payload


def _build_skill_summary_payload(resume, skill_obj):
    """Build score breakdown and weak topics for a skill across Levels 1-3."""
    progress_by_level = {
        p.level: p
        for p in UserProgress.objects.filter(resume_upload=resume, skill=skill_obj)
    }
    levels = []
    weak_topics = []
    total_best = 0
    passed_levels = 0

    for lvl_num in (1, 2, 3):
        prog = progress_by_level.get(lvl_num)
        best = prog.best_score if prog else 0
        total_best += best
        passed = _is_level_passed(prog)
        if passed:
            passed_levels += 1
        if prog and prog.weak_topics:
            weak_topics.extend(prog.weak_topics)
        levels.append(
            {
                "level": lvl_num,
                "name": LEVEL_DEFINITIONS[lvl_num]["name"],
                "status": prog.status if prog else UserProgress.STATUS_NOT_STARTED,
                "passed": passed,
                "score": prog.score if prog else 0,
                "bestScore": best,
                "attemptNumber": prog.attempt_number if prog else 1,
                "weakTopics": prog.weak_topics if prog else [],
            }
        )

    path_payload = _get_learning_path_payload(resume)
    return {
        "skill": skill_obj.name,
        "displayName": skill_obj.display_name,
        "company": path_payload["company"],
        "role": path_payload["role"],
        "overallScore": round(total_best / 3),
        "passedLevels": passed_levels,
        "completed": passed_levels == 3,
        "levels": levels,
        "weakTopics": list(dict.fromkeys(weak_topics)),
        "allSkillsCompleted": path_payload["allCompleted"],
    }


@require_GET
def learning_path(request):
    """Return the dynamic missing-skill learning path for the active resume."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse(
            {"error": "Analyze your resume first to build your learning path."},
            status=400,
        )
    return JsonResponse(_get_learning_path_payload(resume))


@require_POST
def learning_restore(request):
    """Restore an active ResumeUpload from client localStorage backup if session/DB is empty."""
    resume = _get_current_resume(request)
    if resume:
        return JsonResponse(_get_learning_path_payload(resume))

    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    company_name = str(payload.get("company") or "").strip()
    role = str(payload.get("role") or "").strip()
    missing_skills = payload.get("missingSkills") or payload.get("missing_skills") or []
    resume_score = int(payload.get("resumeScore") or 0)

    if not company_name or role not in ROLE_SKILLS or not isinstance(missing_skills, list):
        return JsonResponse({"error": "Analyze your resume first."}, status=400)

    company = Company.objects.filter(name=company_name).first()
    if not company:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)

    cleaned_skills = [
        normalize_skill_name(s) for s in missing_skills if normalize_skill_name(s)
    ]
    resume = ResumeUpload.objects.create(
        company=company,
        target_job_role=role,
        uploaded_file="resumes/restored.txt",
        extracted_text=f"Restored analysis for {company.name} {role}",
        resume_match_percent=max(0, min(100, resume_score)),
    )
    MissingSkill.objects.bulk_create(
        [
            MissingSkill(resume_upload=resume, skill_name=skill)
            for skill in cleaned_skills
        ]
    )
    Score.objects.create(
        resume_upload=resume,
        resume_match=resume.resume_match_percent,
        overall=round(resume.resume_match_percent * 0.40),
    )
    _generate_roadmap_items(resume)
    request.session["resume_upload_id"] = resume.id
    return JsonResponse(_get_learning_path_payload(resume))


@require_GET
def learning_level(request):
    """Return (or generate + cache) Learn-first content, questions, and saved progress for a level."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse(
            {"error": "Analyze your resume first to start learning."}, status=400
        )

    raw_skill = request.GET.get("skill", "")
    _, skill_obj = _resolve_resume_missing_skill(resume, raw_skill)
    if not skill_obj:
        return JsonResponse(
            {"error": "Select a valid missing skill from your resume."}, status=400
        )

    try:
        level = int(request.GET.get("level", "1"))
    except ValueError:
        level = 0
    if level not in LEVEL_DEFINITIONS:
        return JsonResponse({"error": "Level must be 1, 2, or 3."}, status=400)

    if level > 1:
        prev_prog = UserProgress.objects.filter(
            resume_upload=resume, skill=skill_obj, level=level - 1
        ).first()
        if not _is_level_passed(prev_prog):
            return JsonResponse(
                {
                    "error": f"Pass Level {level - 1} ({PASS_MARK_PERCENT}%+) to unlock Level {level}.",
                    "locked": True,
                },
                status=403,
            )

    company = resume.company.name if resume.company else "TCS"
    role = resume.target_job_role
    force_regenerate = request.GET.get("force_regenerate") == "1"

    try:
        lc, is_fallback, fallback_notice = get_or_generate_learning_content(
            skill_obj.name,
            company,
            role,
            level,
            force_regenerate=force_regenerate,
        )
    except LearningGenerationError as exc:
        return JsonResponse({"error": str(exc), "retryable": True}, status=503)

    questions = list(lc.questions.all().order_by("order", "id"))
    total_q = len(questions)
    progress, _ = UserProgress.objects.get_or_create(
        resume_upload=resume,
        skill=skill_obj,
        level=level,
        defaults={
            "company": company,
            "role": role,
            "total_questions": total_q,
            "total_points": total_q * 10,
        },
    )

    if force_regenerate:
        progress.answers.filter(attempt_number=progress.attempt_number).delete()
        progress.answered_count = 0
        progress.earned_points = 0
        progress.current_question_index = 0
        if progress.best_score < PASS_MARK_PERCENT:
            progress.score = 0
            progress.status = UserProgress.STATUS_IN_PROGRESS

    if progress.total_questions != total_q or progress.total_points != total_q * 10:
        progress.total_questions = total_q
        progress.total_points = total_q * 10
        progress.save(
            update_fields=[
                "total_questions",
                "total_points",
                "answered_count",
                "earned_points",
                "current_question_index",
                "score",
                "status",
            ]
            if force_regenerate
            else ["total_questions", "total_points"]
        )
    elif force_regenerate:
        progress.save()

    answers_by_qid = {
        ans.question_id: ans
        for ans in progress.answers.filter(attempt_number=progress.attempt_number)
    }
    level_attempt_finished = (
        progress.answered_count >= total_q
        and total_q > 0
        and progress.status in (UserProgress.STATUS_PASSED, UserProgress.STATUS_FAILED)
    )

    serialized_questions = [
        _serialize_learning_question(
            q,
            answer_obj=answers_by_qid.get(q.id),
            reveal_feedback=level_attempt_finished,
        )
        for q in questions
    ]

    path_payload = _get_learning_path_payload(resume)
    return JsonResponse(
        {
            "skill": skill_obj.name,
            "displayName": skill_obj.display_name,
            "company": company,
            "role": role,
            "level": level,
            "levelMeta": LEVEL_DEFINITIONS[level],
            "passMark": PASS_MARK_PERCENT,
            "isFallback": is_fallback,
            "fallbackNotice": fallback_notice,
            "source": lc.source,
            "learnContent": {
                "title": lc.title,
                "explanation": lc.explanation,
                "example": lc.example,
                "keyTakeaways": lc.key_takeaways or [],
            },
            "questions": serialized_questions,
            "progress": {
                "status": progress.status,
                "passed": _is_level_passed(progress),
                "score": progress.score,
                "bestScore": progress.best_score,
                "answeredCount": progress.answered_count,
                "totalQuestions": total_q,
                "currentQuestionIndex": min(
                    progress.current_question_index, max(0, total_q - 1)
                ),
                "learnCompleted": progress.learn_completed,
                "attemptNumber": progress.attempt_number,
                "weakTopics": progress.weak_topics or [],
                "attemptFinished": level_attempt_finished,
            },
            "allSkillsCompleted": path_payload["allCompleted"],
        }
    )


@require_POST
def learning_learn_complete(request):
    """Persist that the student read the Learn-first card and started level questions."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)
    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    _, skill_obj = _resolve_resume_missing_skill(resume, payload.get("skill", ""))
    level = payload.get("level")
    if not skill_obj or level not in (1, 2, 3):
        return JsonResponse({"error": "Invalid skill or level."}, status=400)

    progress = UserProgress.objects.filter(
        resume_upload=resume, skill=skill_obj, level=level
    ).first()
    if not progress:
        return JsonResponse({"error": "Load the level first."}, status=400)

    progress.learn_completed = True
    if progress.status == UserProgress.STATUS_NOT_STARTED:
        progress.status = UserProgress.STATUS_IN_PROGRESS
    progress.save(update_fields=["learn_completed", "status", "updated_at"])
    return JsonResponse({"ok": True, "learnCompleted": True, "status": progress.status})


@require_POST
def learning_hint(request):
    """Return the hint for a question in the active learning level."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)
    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    _, skill_obj = _resolve_resume_missing_skill(resume, payload.get("skill", ""))
    level = payload.get("level")
    question_id = payload.get("questionId")
    if not skill_obj or level not in (1, 2, 3) or not question_id:
        return JsonResponse({"error": "Invalid request parameters."}, status=400)

    question = (
        Question.objects.select_related("learning_content")
        .filter(
            id=question_id,
            learning_content__skill=skill_obj,
            learning_content__level=level,
        )
        .first()
    )
    if not question:
        return JsonResponse({"error": "Question not found."}, status=404)

    return JsonResponse({"hint": question.hint or "Review the Learn First example above."})


@require_POST
def learning_navigate(request):
    """Persist current question index so page refresh restores position."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)
    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    _, skill_obj = _resolve_resume_missing_skill(resume, payload.get("skill", ""))
    level = payload.get("level")
    idx = payload.get("questionIndex")
    if not skill_obj or level not in (1, 2, 3) or not isinstance(idx, int) or idx < 0:
        return JsonResponse({"error": "Invalid navigation parameters."}, status=400)

    progress = UserProgress.objects.filter(
        resume_upload=resume, skill=skill_obj, level=level
    ).first()
    if not progress:
        return JsonResponse({"error": "Level progress not found."}, status=404)

    max_idx = max(0, (progress.total_questions or 1) - 1)
    progress.current_question_index = min(idx, max_idx)
    progress.save(update_fields=["current_question_index", "updated_at"])
    return JsonResponse({"ok": True, "currentQuestionIndex": progress.current_question_index})


@require_POST
def learning_answer(request):
    """Submit or skip a learning question answer, evaluate it, and update progress."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)
    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    _, skill_obj = _resolve_resume_missing_skill(resume, payload.get("skill", ""))
    level = payload.get("level")
    question_id = payload.get("questionId")
    action = (payload.get("action") or "submit").strip().lower()
    hint_used = bool(payload.get("hintUsed"))

    if not skill_obj or level not in (1, 2, 3) or not question_id:
        return JsonResponse({"error": "Invalid submission parameters."}, status=400)

    progress = UserProgress.objects.filter(
        resume_upload=resume, skill=skill_obj, level=level
    ).first()
    if not progress:
        return JsonResponse({"error": "Load the level before submitting."}, status=400)

    question = (
        Question.objects.select_related("learning_content")
        .filter(
            id=question_id,
            learning_content__skill=skill_obj,
            learning_content__level=level,
        )
        .first()
    )
    if not question:
        return JsonResponse({"error": "Question not found for this level."}, status=404)

    total_q = progress.total_questions or question.learning_content.questions.count()
    existing_submitted = progress.answers.filter(
        attempt_number=progress.attempt_number,
        question=question,
        is_skipped=False,
    ).first()
    if existing_submitted:
        return JsonResponse(
            {"error": "This question has already been submitted in the current attempt."},
            status=400,
        )

    if action == "skip":
        LearningAnswer.objects.update_or_create(
            user_progress=progress,
            question=question,
            attempt_number=progress.attempt_number,
            defaults={
                "answer_text": "",
                "is_correct": False,
                "is_skipped": True,
                "score_out_of_10": 0,
                "feedback": "Skipped. Review the model answer and explanation below.",
                "hint_used": hint_used,
            },
        )
        is_correct = False
        score_10 = 0
        feedback = "Skipped. Review the model answer and explanation below."
        is_skipped = True
    else:
        answer_text = str(payload.get("answer") or "").strip()
        if not answer_text:
            return JsonResponse({"error": "Please enter an answer first."}, status=400)
        is_correct, score_10, feedback = evaluate_learning_answer(question, answer_text)
        LearningAnswer.objects.update_or_create(
            user_progress=progress,
            question=question,
            attempt_number=progress.attempt_number,
            defaults={
                "answer_text": answer_text,
                "is_correct": is_correct,
                "is_skipped": False,
                "score_out_of_10": score_10,
                "feedback": feedback,
                "hint_used": hint_used,
            },
        )
        is_skipped = False

    answers = list(
        progress.answers.filter(attempt_number=progress.attempt_number).select_related(
            "question"
        )
    )
    answered_count = len(answers)
    earned_points = sum(a.score_out_of_10 for a in answers)
    total_points = total_q * 10
    current_pct = round((earned_points / total_points) * 100) if total_points else 0

    level_completed = answered_count >= total_q and total_q > 0
    level_passed = False
    weak_topics = []

    progress.answered_count = answered_count
    progress.earned_points = earned_points
    progress.total_questions = total_q
    progress.total_points = total_points
    progress.learn_completed = True

    if level_completed:
        level_passed = current_pct >= PASS_MARK_PERCENT
        weak_topics = list(
            dict.fromkeys(
                [
                    (a.question.topic or display_skill_name(skill_obj.name))
                    for a in answers
                    if a.score_out_of_10 < round(PASS_MARK_PERCENT / 10) or a.is_skipped
                ]
            )
        )
        progress.score = current_pct
        progress.best_score = max(progress.best_score, current_pct)
        progress.weak_topics = weak_topics
        if level_passed or progress.best_score >= PASS_MARK_PERCENT:
            progress.status = UserProgress.STATUS_PASSED
        else:
            progress.status = UserProgress.STATUS_FAILED
        progress.save()
        _sync_resume_learning_score(resume)
    else:
        if progress.status == UserProgress.STATUS_NOT_STARTED:
            progress.status = UserProgress.STATUS_IN_PROGRESS
        progress.save()

    path_payload = _get_learning_path_payload(resume)
    skill_entry = next(
        (s for s in path_payload["skills"] if s["name"] == skill_obj.name), None
    )

    return JsonResponse(
        {
            "questionId": question.id,
            "skipped": is_skipped,
            "isCorrect": is_correct,
            "scoreOutOf10": score_10,
            "feedback": feedback,
            "modelAnswer": question.correct_answer or question.expected_answer,
            "explanation": question.explanation,
            "example": question.example,
            "answeredCount": answered_count,
            "totalQuestions": total_q,
            "currentScorePercent": current_pct,
            "levelCompleted": level_completed,
            "levelPassed": level_passed,
            "levelScore": current_pct,
            "passMark": PASS_MARK_PERCENT,
            "weakTopics": weak_topics,
            "unlockedNextLevel": bool(level_completed and level_passed and level < 3),
            "skillStatus": skill_entry["status"] if skill_entry else "in_progress",
            "allSkillsCompleted": path_payload["allCompleted"],
        }
    )


@require_POST
def learning_retry(request):
    """Start a fresh attempt for a skill level (keeping past best_score and attempt history)."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)
    payload = _parse_json_body(request)
    if payload is None:
        return JsonResponse({"error": "Invalid JSON payload."}, status=400)

    _, skill_obj = _resolve_resume_missing_skill(resume, payload.get("skill", ""))
    level = payload.get("level")
    if not skill_obj or level not in (1, 2, 3):
        return JsonResponse({"error": "Invalid skill or level."}, status=400)

    progress = UserProgress.objects.filter(
        resume_upload=resume, skill=skill_obj, level=level
    ).first()
    if not progress:
        return JsonResponse({"error": "Level progress not found."}, status=404)

    progress.attempt_number += 1
    progress.answered_count = 0
    progress.earned_points = 0
    progress.current_question_index = 0
    progress.learn_completed = False
    if progress.best_score < PASS_MARK_PERCENT:
        progress.status = UserProgress.STATUS_IN_PROGRESS
        progress.score = 0
    progress.save()

    return JsonResponse({"ok": True, "attemptNumber": progress.attempt_number})


@require_GET
def learning_summary(request):
    """Return per-level score summary and weak topics for a missing skill."""
    resume = _get_current_resume(request)
    if not resume:
        return JsonResponse({"error": "Analyze your resume first."}, status=400)

    _, skill_obj = _resolve_resume_missing_skill(resume, request.GET.get("skill", ""))
    if not skill_obj:
        return JsonResponse({"error": "Select a valid missing skill."}, status=400)

    return JsonResponse(_build_skill_summary_payload(resume, skill_obj))
