"""Dynamic Gemini learning content generation, caching, fallback, and grading."""

import http.client
import json
import os
import re
import urllib.error
import urllib.request

from django.conf import settings
from django.db import transaction

from .learning_config import (
    COMPANY_STYLES,
    GEMINI_ENDPOINT,
    GEMINI_MAX_RETRIES,
    GEMINI_TIMEOUT_SECONDS,
    LEVEL_DEFINITIONS,
    MAX_QUESTIONS_PER_LEVEL,
    MIN_QUESTIONS_PER_LEVEL,
    NON_CODING_SKILLS,
    PASS_MARK_PERCENT,
    QUESTIONS_PER_LEVEL,
    ROLE_FLAVORS,
)
from .models import LearningContent, Question, Skill


class LearningGenerationError(Exception):
    """Raised when both Gemini generation and seed fallback are unavailable."""


_UPPERCASE_SKILLS = {
    "sql": "SQL",
    "dbms": "DBMS",
    "oops": "OOPs",
    "dsa": "DSA",
    "os": "OS",
    "cn": "CN",
    "html": "HTML",
    "css": "CSS",
    "nlp": "NLP",
    "rest api": "REST API",
    "power bi": "Power BI",
    "aws": "AWS",
    "gcp": "GCP",
    "ml": "ML",
    "ai": "AI",
}

_STOP_WORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "that",
        "with",
        "this",
        "from",
        "into",
        "are",
        "was",
        "were",
        "will",
        "your",
        "have",
        "has",
        "not",
        "but",
        "can",
        "use",
        "used",
        "using",
        "when",
        "where",
        "which",
        "what",
        "how",
        "why",
        "one",
        "two",
        "all",
        "any",
        "each",
    }
)


def normalize_skill_name(skill_name):
    return re.sub(r"\s+", " ", (skill_name or "").strip().lower())


def display_skill_name(skill_name):
    norm = normalize_skill_name(skill_name)
    if norm in _UPPERCASE_SKILLS:
        return _UPPERCASE_SKILLS[norm]
    return norm.title() if norm else "Skill"


def get_or_create_skill(skill_name):
    norm = normalize_skill_name(skill_name)
    display = display_skill_name(norm)
    supports_coding = norm not in NON_CODING_SKILLS
    skill_obj, _ = Skill.objects.get_or_create(
        name=norm,
        defaults={
            "display_name": display,
            "supports_coding": supports_coding,
        },
    )
    return skill_obj


def get_gemini_api_key():
    return (
        getattr(settings, "GEMINI_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
    ).strip()


def call_gemini_raw(prompt, json_mode=True):
    """Call Gemini REST API and return raw text response, or None on error."""
    api_key = get_gemini_api_key()
    if not api_key:
        return None

    generation_config = {"temperature": 0.35}
    if json_mode:
        generation_config["responseMimeType"] = "application/json"

    payload = json.dumps(
        {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        f"{GEMINI_ENDPOINT}?key={api_key}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=GEMINI_TIMEOUT_SECONDS) as response:
            body = json.loads(response.read().decode("utf-8"))
        candidates = body.get("candidates") or []
        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
        text = parts[0].get("text", "").strip() if parts else ""
        return text or None
    except (
        urllib.error.URLError,
        urllib.error.HTTPError,
        http.client.HTTPException,
        OSError,
        TimeoutError,
        ValueError,
        KeyError,
        IndexError,
    ):
        return None


def _strip_code_fences(text):
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.DOTALL)
    return cleaned.strip()


def _parse_json_object(raw_text):
    if not raw_text:
        return None
    cleaned = _strip_code_fences(raw_text)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(cleaned[start : end + 1])
                return parsed if isinstance(parsed, dict) else None
            except json.JSONDecodeError:
                return None
        return None


def _normalize_question_type(raw_type, supports_coding=True):
    val = (raw_type or "").strip().lower().replace("-", "_").replace(" ", "_")
    mapping = {
        "mcq": "mcq",
        "multiple_choice": "mcq",
        "short_answer": "short_answer",
        "short": "short_answer",
        "concept": "short_answer",
        "predict_output": "predict_output",
        "output": "predict_output",
        "output_prediction": "predict_output",
        "write_code": "write_code",
        "code": "write_code",
        "coding": "write_code",
    }
    normalized = mapping.get(val)
    if not normalized:
        return None
    if normalized == "write_code" and not supports_coding:
        return "short_answer"
    return normalized


def _resolve_mcq_answer(raw_answer, options):
    ans = str(raw_answer or "").strip()
    if not ans or not options:
        return None
    for opt in options:
        if ans.lower() == opt.lower():
            return opt
    # Handle letter answers such as "A", "B)", "Option C"
    letter_match = re.match(r"^(?:option\s+)?([a-d])(?:[.)])?$", ans, flags=re.IGNORECASE)
    if letter_match:
        idx = ord(letter_match.group(1).upper()) - ord("A")
        if 0 <= idx < len(options):
            return options[idx]
    # Handle numeric index 1..4
    if ans.isdigit():
        idx = int(ans) - 1
        if 0 <= idx < len(options):
            return options[idx]
    return None


def validate_learning_payload(data, skill_name, level, supports_coding=True):
    """Validate and normalize Gemini's JSON response against our strict schema."""
    if not isinstance(data, dict):
        return None

    learn = data.get("learn_content")
    if not isinstance(learn, dict):
        return None

    explanation = str(learn.get("explanation") or "").strip()
    if not explanation:
        return None

    title = str(learn.get("title") or "").strip() or (
        f"{display_skill_name(skill_name)} — {LEVEL_DEFINITIONS[level]['name']}"
    )
    example = str(learn.get("example") or "").strip()
    raw_takeaways = learn.get("key_takeaways")
    key_takeaways = (
        [str(item).strip() for item in raw_takeaways if str(item).strip()][:5]
        if isinstance(raw_takeaways, list)
        else []
    )

    raw_questions = data.get("questions")
    if not isinstance(raw_questions, list) or len(raw_questions) < MIN_QUESTIONS_PER_LEVEL:
        return None

    validated_questions = []
    default_difficulty = LEVEL_DEFINITIONS[level]["difficulty"]

    for item in raw_questions[:MAX_QUESTIONS_PER_LEVEL]:
        if not isinstance(item, dict):
            return None

        q_type = _normalize_question_type(item.get("type"), supports_coding=supports_coding)
        if not q_type:
            return None

        q_text = str(item.get("question") or "").strip()
        q_expl = str(item.get("explanation") or "").strip()
        q_hint = str(item.get("hint") or "").strip()
        q_diff = str(item.get("difficulty") or default_difficulty).strip() or default_difficulty
        q_snippet = str(item.get("code_snippet") or "").strip()
        q_example = str(item.get("example") or "").strip()
        q_topic = str(item.get("topic") or "").strip() or display_skill_name(skill_name)

        if not q_text or not q_expl or not q_hint:
            return None

        raw_options = item.get("options")
        if q_type == "mcq":
            if not isinstance(raw_options, list):
                return None
            options = [str(opt).strip() for opt in raw_options if str(opt).strip()]
            if len(options) < 2:
                return None
            correct = _resolve_mcq_answer(item.get("correct_answer"), options)
            if not correct:
                return None
        else:
            options = []
            correct = str(item.get("correct_answer") or "").strip()
            if not correct:
                return None

        validated_questions.append(
            {
                "type": q_type,
                "question": q_text,
                "code_snippet": q_snippet,
                "options": options,
                "correct_answer": correct,
                "explanation": q_expl,
                "example": q_example,
                "hint": q_hint,
                "difficulty": q_diff,
                "topic": q_topic,
            }
        )

    if len(validated_questions) < MIN_QUESTIONS_PER_LEVEL:
        return None

    return {
        "learn_content": {
            "title": title,
            "explanation": explanation,
            "example": example,
            "key_takeaways": key_takeaways,
        },
        "questions": validated_questions,
    }


def _build_generation_prompt(skill_display, company, role, level, supports_coding):
    level_meta = LEVEL_DEFINITIONS[level]
    company_style = COMPANY_STYLES.get(company, {}).get(
        "style", f"{company} technical placement style."
    )
    role_flavor = ROLE_FLAVORS.get(role, f"{role} practical engineering skills.")

    allowed_types = (
        "mcq, short_answer, predict_output, write_code"
        if supports_coding
        else "mcq, short_answer, predict_output (do NOT use write_code for this non-coding tool)"
    )

    return f"""You are an expert technical placement trainer preparing a student from scratch to interview readiness.

Target Skill: {skill_display}
Target Company: {company} ({company_style})
Target Job Role: {role} ({role_flavor})
Level {level} — {level_meta['name']}: {level_meta['description']}

Generate a complete, structured learning module with:
1. "learn_content": A clear "Learn first" mini-lesson for Level {level} so a student learns the concepts before answering questions.
   - "title": short module title
   - "explanation": beginner-friendly, clear explanation tailored to Level {level} ({level_meta['name']}), {role}, and {company}
   - "example": a concrete, easy-to-follow worked example (include short code/query/formula where relevant)
   - "key_takeaways": 3 concise bullet strings
2. "questions": Exactly {QUESTIONS_PER_LEVEL} questions mixing types from [{allowed_types}].
   - Include at least 2 "mcq" questions, at least 1 "short_answer", at least 1 "predict_output" (include "code_snippet" to trace), and {"at least 1 'write_code' task" if supports_coding and level >= 2 else "relevant practical questions"}.
   - Every question MUST have:
     - "type": one of "mcq", "short_answer", "predict_output", "write_code"
     - "question": clear prompt (do not duplicate the code snippet inside "question" if placed in "code_snippet")
     - "code_snippet": string (required for "predict_output", optional starter code for "write_code", "" otherwise)
     - "options": array of 4 concise option strings for "mcq", or [] for other types
     - "correct_answer": exact matching option string for "mcq", or concise model answer/code for other types
     - "explanation": simple 1-3 sentence explanation of why the answer is correct
     - "example": brief supporting example (or "" if not needed)
     - "hint": a helpful non-spoiler nudge
     - "difficulty": "{level_meta['difficulty']}"
     - "topic": short sub-topic name inside {skill_display} (2-4 words)

Return STRICT valid JSON ONLY (no markdown fences, no commentary) matching this exact structure:
{{
  "learn_content": {{
    "title": "...",
    "explanation": "...",
    "example": "...",
    "key_takeaways": ["...", "...", "..."]
  }},
  "questions": [
    {{
      "type": "mcq",
      "question": "...",
      "code_snippet": "",
      "options": ["...", "...", "...", "..."],
      "correct_answer": "...",
      "explanation": "...",
      "example": "...",
      "hint": "...",
      "difficulty": "{level_meta['difficulty']}",
      "topic": "..."
    }}
  ]
}}"""


def save_learning_content(
    skill_obj,
    company,
    role,
    level,
    validated_payload,
    source="gemini",
    is_seed=False,
):
    """Persist validated learning content and questions in the database."""
    learn = validated_payload["learn_content"]
    questions_data = validated_payload["questions"]

    with transaction.atomic():
        LearningContent.objects.filter(
            skill=skill_obj,
            company=company,
            role=role,
            level=level,
        ).delete()

        lc = LearningContent.objects.create(
            skill=skill_obj,
            company=company,
            role=role,
            level=level,
            title=learn["title"][:200],
            explanation=learn["explanation"],
            example=learn.get("example", ""),
            key_takeaways=learn.get("key_takeaways", []),
            source=source,
            is_seed=is_seed,
        )

        Question.objects.bulk_create(
            [
                Question(
                    skill=skill_obj.name,
                    learning_content=lc,
                    question_type=q["type"],
                    question_text=q["question"],
                    code_snippet=q.get("code_snippet", ""),
                    options=q.get("options", []),
                    expected_answer=q["correct_answer"][:100],
                    correct_answer=q["correct_answer"],
                    explanation=q["explanation"],
                    example=q.get("example", ""),
                    hint=q["hint"],
                    difficulty=q.get("difficulty", LEVEL_DEFINITIONS[level]["difficulty"]),
                    topic=q.get("topic", skill_obj.display_name)[:120],
                    order=idx,
                )
                for idx, q in enumerate(questions_data, start=1)
            ]
        )

    return LearningContent.objects.prefetch_related("questions").get(id=lc.id)


def get_or_generate_learning_content(
    skill_name, company, role, level, force_regenerate=False
):
    """
    Return (LearningContent, is_fallback, notice_message).
    Checks DB cache by (skill, company, role, level), calls Gemini with retries,
    and falls back to curated seed DB content if Gemini fails.
    """
    skill_obj = get_or_create_skill(skill_name)

    if not force_regenerate:
        cached = (
            LearningContent.objects.filter(
                skill=skill_obj,
                company=company,
                role=role,
                level=level,
            )
            .prefetch_related("questions")
            .first()
        )
        if cached and cached.questions.exists():
            return cached, False, None

    if get_gemini_api_key():
        prompt = _build_generation_prompt(
            skill_obj.display_name,
            company,
            role,
            level,
            skill_obj.supports_coding,
        )
        for _ in range(1 + GEMINI_MAX_RETRIES):
            raw_text = call_gemini_raw(prompt, json_mode=True)
            parsed = _parse_json_object(raw_text)
            validated = validate_learning_payload(
                parsed,
                skill_obj.name,
                level,
                supports_coding=skill_obj.supports_coding,
            )
            if validated:
                saved = save_learning_content(
                    skill_obj,
                    company,
                    role,
                    level,
                    validated,
                    source="gemini",
                    is_seed=False,
                )
                return saved, False, None

    # Gemini missing, failed, or returned invalid JSON after retries -> DB seed fallback
    seed_lc = (
        LearningContent.objects.filter(
            skill=skill_obj,
            company="__seed__",
            role="__seed__",
            level=level,
            is_seed=True,
        )
        .prefetch_related("questions")
        .first()
    )
    if seed_lc and seed_lc.questions.exists():
        notice = (
            "Gemini AI generation is unavailable right now — loaded curated offline "
            "training content so you can keep learning."
        )
        return seed_lc, True, notice

    raise LearningGenerationError(
        f"Could not generate Level {level} content for {skill_obj.display_name}. "
        "Please check your GEMINI_API_KEY or internet connection and click Retry."
    )


def _evaluate_open_answer_locally(question, answer_text):
    """Deterministic fallback evaluator when Gemini is unavailable."""
    model_ans = (question.correct_answer or question.expected_answer or "").strip()
    user_ans = (answer_text or "").strip()

    if question.question_type == "predict_output":
        norm_user = re.sub(r"\s+", " ", user_ans.replace("'", '"')).strip().lower()
        norm_model = re.sub(r"\s+", " ", model_ans.replace("'", '"')).strip().lower()
        if norm_user == norm_model:
            return 10, "Exact output match! Well done."
        if norm_model and norm_model in norm_user:
            return 8, "Your answer includes the expected output."
        model_tokens = [t for t in re.findall(r"[a-z0-9_]+", norm_model) if t]
        user_tokens = set(re.findall(r"[a-z0-9_]+", norm_user))
        if model_tokens:
            overlap = sum(1 for t in model_tokens if t in user_tokens) / len(model_tokens)
            score = round(overlap * 8)
            if score >= 6:
                return score, "Close output prediction! Review exact formatting in the model answer."
            return score, "Output does not match expected result. Trace each line carefully."
        return 0, "Output does not match the expected result."

    # short_answer or write_code
    model_words = [
        w
        for w in re.findall(r"[a-z0-9_]+", f"{model_ans} {question.explanation}".lower())
        if len(w) >= 3 and w not in _STOP_WORDS
    ]
    unique_model_words = list(dict.fromkeys(model_words))
    user_lower = user_ans.lower()
    user_words = set(re.findall(r"[a-z0-9_]+", user_lower))
    word_count = len(user_ans.split())

    if question.question_type == "write_code":
        code_signals = ["def ", "class ", "return", "select ", "from ", "where ", "for ", "if ", "=", "(", ")"]
        has_code_structure = any(sig in user_lower for sig in code_signals)
        model_key_tokens = [
            w for w in re.findall(r"[a-z0-9_]+", model_ans.lower()) if len(w) >= 2
        ]
        unique_code_tokens = list(dict.fromkeys(model_key_tokens))
        matched = sum(1 for tok in unique_code_tokens if tok in user_words)
        ratio = (matched / len(unique_code_tokens)) if unique_code_tokens else 0.0
        raw_score = round(ratio * 8 + (2 if has_code_structure else 0))
        score = max(0, min(10, raw_score))
        if word_count < 2 and len(user_ans) < 8:
            score = min(score, 2)
        if score >= 6:
            return score, "Good implementation! Compare edge cases and structure with the model solution."
        return score, "Your code is missing key logic or syntax elements. Compare with the model answer below."

    # short_answer
    if not unique_model_words:
        score = 7 if word_count >= 5 else 3
    else:
        matched = sum(1 for w in unique_model_words if w in user_words)
        coverage = matched / max(1, min(len(unique_model_words), 6))
        length_bonus = 2 if word_count >= 8 else (1 if word_count >= 4 else 0)
        score = max(0, min(10, round(coverage * 8) + length_bonus))
        if word_count < 3 and model_ans.lower() not in user_lower:
            score = min(score, 3)

    if score >= 6:
        return score, "Good explanation covering the core idea. Review the model answer for extra precision."
    return score, "Partially there, but key concepts are missing. Study the model answer and explanation below."


def evaluate_learning_answer(question, answer_text):
    """
    Evaluate a student's answer.
    Returns (is_correct, score_out_of_10, feedback).
    MCQs are graded directly in Python; open-ended and code answers use Gemini
    (with deterministic fallback if Gemini is unavailable).
    """
    cleaned_answer = (answer_text or "").strip()

    if question.question_type == "mcq":
        correct = (question.correct_answer or "").strip()
        is_correct = cleaned_answer.lower() == correct.lower()
        score = 10 if is_correct else 0
        feedback = (
            "Correct! Nice job."
            if is_correct
            else f"Incorrect. The correct answer is \"{correct}\"."
        )
        return is_correct, score, feedback

    if get_gemini_api_key():
        prompt = (
            "You are grading a technical placement assessment answer.\n"
            f"Skill: {question.skill}\n"
            f"Question Type: {question.question_type}\n"
            f"Question: {question.question_text}\n"
            + (f"Code Snippet:\n{question.code_snippet}\n" if question.code_snippet else "")
            + f"Model Answer: {question.correct_answer}\n"
            f"Student Answer: {cleaned_answer}\n\n"
            'Return ONLY valid JSON with keys "score" (integer 0 to 10) and '
            '"feedback" (1-2 short, constructive sentences telling the student what was right or missing).'
        )
        for _ in range(1 + GEMINI_MAX_RETRIES):
            parsed = _parse_json_object(call_gemini_raw(prompt, json_mode=True))
            if parsed and isinstance(parsed.get("score"), (int, float)):
                score = max(0, min(10, int(round(parsed["score"]))))
                feedback = str(parsed.get("feedback") or "").strip()
                if feedback:
                    return score >= round(PASS_MARK_PERCENT / 10), score, feedback

    score, feedback = _evaluate_open_answer_locally(question, cleaned_answer)
    return score >= round(PASS_MARK_PERCENT / 10), score, feedback
