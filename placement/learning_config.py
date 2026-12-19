"""Central configuration constants for the dynamic Learning Assessment."""

PASS_MARK_PERCENT = 60

QUESTIONS_PER_LEVEL = 6
MIN_QUESTIONS_PER_LEVEL = 5
MAX_QUESTIONS_PER_LEVEL = 8

GEMINI_MAX_RETRIES = 2
GEMINI_TIMEOUT_SECONDS = 30
GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-2.5-flash:generateContent"
)

QUESTION_TYPES = ("mcq", "short_answer", "predict_output", "write_code")

# Skills where writing executable code is generally not applicable (e.g. spreadsheets/BI tools).
NON_CODING_SKILLS = frozenset({"excel", "power bi", "tableau"})

LEVEL_DEFINITIONS = {
    1: {
        "number": 1,
        "name": "Basics",
        "difficulty": "basics",
        "description": "Learn from absolute zero: core concepts, terminology, and simple examples.",
    },
    2: {
        "number": 2,
        "name": "Intermediate",
        "difficulty": "intermediate",
        "description": "Practical usage, common patterns, debugging, and small applied tasks.",
    },
    3: {
        "number": 3,
        "name": "Company Level",
        "difficulty": "company_level",
        "description": "Interview-style questions and coding challenges matched to your target company.",
    },
}

COMPANY_STYLES = {
    "TCS": {
        "label": "TCS (NQT / Digital / Prime)",
        "style": (
            "NQT / Digital / Prime style: focus on strong fundamentals, "
            "output prediction, common edge cases, and clean basic coding."
        ),
    },
    "Infosys": {
        "label": "Infosys (InfyTQ / Power Programmer)",
        "style": (
            "InfyTQ / Power Programmer style: focus on logical reasoning, "
            "structured problem solving, and deep conceptual understanding."
        ),
    },
    "Wipro": {
        "label": "Wipro (NLTH / Elite)",
        "style": (
            "NLTH / Elite style: focus on aptitude-linked technical questions, "
            "core CS/language concepts, and practical coding basics."
        ),
    },
}

ROLE_FLAVORS = {
    "Python Developer": (
        "Python-specific idioms, standard library, backend/API frameworks, "
        "testing, and practical Python coding."
    ),
    "Software Developer": (
        "DSA, OOPs, DBMS, Operating Systems, and Computer Networks fundamentals "
        "with clean problem-solving code."
    ),
    "AI Engineer": (
        "Machine learning basics, Python data/ML libraries, model training, "
        "evaluation concepts, and applied neural/NLP workflows."
    ),
    "Data Analyst": (
        "SQL querying, Excel formulas/pivots, pandas data manipulation, "
        "statistics, and clear data visualization reasoning."
    ),
}

SEED_COMMON_SKILLS = (
    "python",
    "oops",
    "sql",
    "dbms",
    "flask",
    "django",
    "rest api",
    "testing",
    "git",
    "dsa",
    "machine learning",
    "pandas",
    "statistics",
)
