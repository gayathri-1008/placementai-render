const state = {
    company: "",
    role: "",
    foundSkills: [],
    missingSkills: [],
    resumeScore: 0,
    assessmentScore: null,
    assessmentTotal: null,
    interviewScore: null,
    useGemini: false,
    learningAllCompleted: false
};

const learningState = {
    pathData: null,
    activeSkill: null,
    activeLevel: 1,
    viewMode: "level", // "level" | "result" | "summary"
    levelData: null,
    summaryData: null,
    currentQuestionIndex: 0,
    showLearnCard: true,
    hintsByQid: {},
    draftAnswers: {},
    isLoading: false,
    isSubmitting: false,
    error: null,
    lastResultPayload: null
};

async function apiRequest(url, options = {}) {
    const headers = { ...(options.headers || {}) };
    if (!(options.body instanceof FormData)) {
        headers["Content-Type"] = "application/json";
    }
    if (options.method && options.method !== "GET") {
        headers["X-CSRFToken"] = document.querySelector('meta[name="csrf-token"]').content;
    }

    const response = await fetch(url, { ...options, headers });
    let data = {};
    try {
        data = await response.json();
    } catch (_) {
        data = {};
    }
    if (!response.ok) {
        const err = new Error(data.error || "The request could not be completed.");
        err.status = response.status;
        err.retryable = Boolean(data.retryable);
        throw err;
    }
    return data;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[character]);
}

const ANALYSIS_STORAGE_KEY = "placementai_analysis_v1";

function saveAnalysisBackup(payload) {
    try {
        localStorage.setItem(ANALYSIS_STORAGE_KEY, JSON.stringify({
            company: payload.company || "",
            role: payload.role || "",
            foundSkills: payload.foundSkills || [],
            missingSkills: payload.missingSkills || payload.missing_skills || [],
            resumeScore: payload.resumeScore || 0
        }));
    } catch (_) {
        // Ignore storage quota or private-browsing failures
    }
}

function loadAnalysisBackup() {
    try {
        const raw = localStorage.getItem(ANALYSIS_STORAGE_KEY);
        if (!raw) return null;
        const parsed = JSON.parse(raw);
        if (!parsed || !parsed.company || !parsed.role || !Array.isArray(parsed.missingSkills)) {
            return null;
        }
        return parsed;
    } catch (_) {
        return null;
    }
}

function updateMockUnlockButton(allCompleted) {
    state.learningAllCompleted = Boolean(allCompleted);
    const btn = document.getElementById("nextMockInterviewBtn");
    const hint = document.getElementById("mockUnlockHint");
    if (!btn || !hint) return;

    // Button stays clickable so students can confirm before skipping incomplete modules
    btn.disabled = false;
    if (allCompleted) {
        hint.textContent = "All missing skills completed — Mock Interview is ready!";
    } else if (state.missingSkills && state.missingSkills.length > 0) {
        hint.textContent = "Complete Levels 1–3 (60%+) for every missing skill, or click Next to continue anyway.";
    } else {
        hint.textContent = state.role
            ? "No missing skills detected — Mock Interview is ready."
            : "";
    }
}

function handleNextMockInterview() {
    if (state.learningAllCompleted || (state.role && (!state.missingSkills || state.missingSkills.length === 0))) {
        showPage("interview");
        return;
    }
    if (window.confirm("You haven't completed all skills. Continue anyway?")) {
        showPage("interview");
    }
}

function loadAssessment() {
    return initLearningAssessment(true);
}

async function analyzeResume() {
    const fileInput = document.getElementById("resumeFile");
    const file = fileInput.files[0];
    const company = document.getElementById("targetCompany").value;
    const role = document.getElementById("role").value;
    const result = document.getElementById("resumeResult");

    if (!company) {
        result.textContent = "Please select a company first.";
        return;
    }

    if (!file) {
        result.textContent = "Please upload a PDF or TXT resume first.";
        return;
    }

    result.textContent = "Analyzing resume...";

    try {
        const formData = new FormData();
        formData.append("resumeFile", file);
        formData.append("company", company);
        formData.append("role", role);
        const data = await apiRequest("/api/resume/analyze/", {
            method: "POST",
            body: formData
        });

        state.company = data.company || company;
        state.role = data.role;
        state.foundSkills = data.foundSkills;
        state.missingSkills = data.missingSkills || data.missing_skills || [];
        state.resumeScore = data.resumeScore;
        state.assessmentScore = null;
        state.assessmentTotal = null;
        state.interviewScore = null;

        saveAnalysisBackup({
            company: state.company,
            role: state.role,
            foundSkills: state.foundSkills,
            missingSkills: state.missingSkills,
            resumeScore: state.resumeScore
        });

        // Reset cached learning UI state for the newly analyzed resume
        learningState.pathData = null;
        learningState.activeSkill = null;
        learningState.levelData = null;
        learningState.summaryData = null;
        learningState.hintsByQid = {};
        learningState.draftAnswers = {};

        updateMockUnlockButton(state.missingSkills.length === 0);

        result.innerHTML = `
            <b>Match Score: ${data.resumeScore}%</b> (${escapeHTML(state.company)} · ${escapeHTML(data.role)})<br><br>
            <b>Found:</b> ${escapeHTML(data.foundSkills.join(", ") || "None")}<br>
            <b>Missing:</b> ${escapeHTML(state.missingSkills.join(", ") || "None")}<br><br>
            ${state.missingSkills.length
                ? `<b>Next step:</b> Complete your personalized Learning Assessment (Levels 1–3) for every missing skill.<br>
                   <button type="button" onclick="showPage('coding');">Start Assessment</button>`
                : `<b>Great work!</b> No required skills are missing from this resume.<br>
                   <button type="button" onclick="showPage('interview');">Proceed to Mock Interview</button>`}
        `;

        await updateDashboard();
    } catch (error) {
        result.textContent = "Error: " + error.message;
    }
}

async function fetchLearningPathWithBackup() {
    try {
        return await apiRequest("/api/learning/path/");
    } catch (error) {
        if (error.status === 400) {
            const backup = loadAnalysisBackup();
            if (backup) {
                return await apiRequest("/api/learning/restore/", {
                    method: "POST",
                    body: JSON.stringify(backup)
                });
            }
        }
        throw error;
    }
}

async function initLearningAssessment(forceReload = false) {
    const sidebar = document.getElementById("learningSkillSidebar");
    const main = document.getElementById("learningMain");
    if (!sidebar || !main) return;

    if (!forceReload && learningState.pathData && learningState.levelData) {
        renderLearningView();
        return;
    }

    learningState.isLoading = true;
    learningState.error = null;
    main.innerHTML = `
        <div class="loading-box">
            <div class="spinner"></div>
            <p>Building your personalized learning path...</p>
        </div>
    `;

    try {
        const pathData = await fetchLearningPathWithBackup();
        learningState.pathData = pathData;
        state.company = pathData.company;
        state.role = pathData.role;
        state.missingSkills = pathData.skills.map(s => s.name);
        saveAnalysisBackup({
            company: state.company,
            role: state.role,
            foundSkills: state.foundSkills,
            missingSkills: state.missingSkills,
            resumeScore: state.resumeScore
        });
        updateMockUnlockButton(pathData.allCompleted);

        if (!pathData.skills.length) {
            learningState.isLoading = false;
            learningState.activeSkill = null;
            renderLearningHeader(pathData);
            sidebar.innerHTML = `<p class="muted-text">No missing skills found.</p>`;
            main.innerHTML = `
                <div class="learn-card">
                    <div class="learn-eyebrow">All Covered</div>
                    <h3>Your resume matches all core skills for ${escapeHTML(pathData.role)}</h3>
                    <p>You can proceed directly to the Mock Interview.</p>
                    <button type="button" onclick="showPage('interview')">Go to Mock Interview</button>
                </div>
            `;
            return;
        }

        // Preserve selected skill if still in path, otherwise pick first incomplete skill
        const existing = pathData.skills.find(s => s.name === learningState.activeSkill);
        const firstIncomplete = pathData.skills.find(s => s.status !== "completed");
        const targetSkill = existing || firstIncomplete || pathData.skills[0];
        await selectLearningSkill(targetSkill.name, false);
    } catch (error) {
        learningState.isLoading = false;
        learningState.error = error.message;
        sidebar.innerHTML = "";
        if (error.status === 400) {
            main.innerHTML = `
                <div class="learn-card">
                    <div class="learn-eyebrow">Resume Required</div>
                    <h3>Analyze your resume first</h3>
                    <p>Select your target company and role and upload your resume to build your personalized learning path.</p>
                    <button type="button" onclick="showPage('resume')">Go to Resume Upload</button>
                </div>
            `;
            return;
        }
        main.innerHTML = `
            <div class="error-box">
                <b>Could not load Learning Assessment</b>
                <p>${escapeHTML(error.message)}</p>
                <button type="button" onclick="initLearningAssessment(true)">Retry</button>
            </div>
        `;
    }
}

function renderLearningHeader(pathData) {
    const metaEl = document.getElementById("learningMeta");
    const overallWrap = document.getElementById("learningOverallBar");
    const overallText = document.getElementById("learningOverallText");
    const overallStatus = document.getElementById("learningOverallStatus");
    const overallFill = document.getElementById("learningOverallFill");

    if (metaEl && pathData) {
        metaEl.innerHTML = `
            <span class="meta-pill">${escapeHTML(pathData.companyLabel || pathData.company)}</span>
            <span class="meta-pill">${escapeHTML(pathData.role)}</span>
            <span class="meta-pill">Pass Mark: ${pathData.passMark}%</span>
        `;
    }
    if (overallWrap && pathData) {
        overallWrap.hidden = false;
        const doneCount = pathData.skills.filter(s => s.status === "completed").length;
        overallText.textContent = `Learning Path Progress: ${pathData.overallProgressPercent}%`;
        overallStatus.textContent = `${doneCount} of ${pathData.skills.length} skills completed`;
        overallFill.style.width = `${pathData.overallProgressPercent}%`;
    }
}

async function refreshLearningPathOnly() {
    const pathData = await apiRequest("/api/learning/path/");
    learningState.pathData = pathData;
    updateMockUnlockButton(pathData.allCompleted);
    renderLearningHeader(pathData);
    renderSkillSidebar();
    return pathData;
}

function renderSkillSidebar() {
    const sidebar = document.getElementById("learningSkillSidebar");
    const pathData = learningState.pathData;
    if (!sidebar || !pathData) return;

    renderLearningHeader(pathData);

    sidebar.innerHTML = pathData.skills.map(skill => {
        const isActive = skill.name === learningState.activeSkill;
        return `
            <button type="button"
                    class="skill-nav-item ${isActive ? "active" : ""}"
                    onclick="selectLearningSkill('${escapeHTML(skill.name).replace(/'/g, "\\'")}', true)">
                <div class="skill-nav-top">
                    <span class="skill-nav-name">${escapeHTML(skill.displayName)}</span>
                    <span class="skill-status-badge badge-${escapeHTML(skill.status)}">${escapeHTML(skill.statusLabel)}</span>
                </div>
                <div class="bar"><div style="width:${skill.progressPercent}%"></div></div>
                <div class="skill-nav-meta">
                    <span>${skill.passedLevels}/3 levels passed</span>
                    <span>${skill.progressPercent}%</span>
                </div>
            </button>
        `;
    }).join("");
}

async function selectLearningSkill(skillName, refreshPathFirst = true) {
    learningState.activeSkill = skillName;
    learningState.error = null;
    learningState.lastResultPayload = null;

    if (refreshPathFirst) {
        try {
            await refreshLearningPathOnly();
        } catch (err) {
            console.error(err);
        }
    } else {
        renderSkillSidebar();
    }

    const skillObj = learningState.pathData?.skills.find(s => s.name === skillName);
    if (!skillObj) return;

    if (skillObj.status === "completed") {
        await loadSkillSummary(skillName);
        return;
    }

    const nextLevelObj = skillObj.levels.find(l => l.unlocked && !l.passed) || skillObj.levels[0];
    await loadLearningLevel(skillName, nextLevelObj.level, false, false);
}

async function loadLearningLevel(skillName, level, forceRegenerate = false, refreshPathAfter = true) {
    learningState.activeSkill = skillName;
    learningState.activeLevel = level;
    learningState.viewMode = "level";
    learningState.isLoading = true;
    learningState.error = null;
    learningState.lastResultPayload = null;
    renderSkillSidebar();
    renderLearningView();

    const params = new URLSearchParams({
        skill: skillName,
        level: String(level)
    });
    if (forceRegenerate) {
        params.set("force_regenerate", "1");
    }

    try {
        const data = await apiRequest(`/api/learning/level/?${params.toString()}`);
        learningState.levelData = data;
        learningState.isLoading = false;
        learningState.currentQuestionIndex = data.progress.currentQuestionIndex || 0;
        learningState.showLearnCard = !data.progress.learnCompleted;

        // Restore any saved hints
        for (const q of data.questions) {
            if (q.hint) {
                learningState.hintsByQid[q.id] = q.hint;
            }
        }

        if (data.progress.attemptFinished) {
            learningState.viewMode = "result";
        } else {
            learningState.viewMode = "level";
        }

        if (refreshPathAfter) {
            await refreshLearningPathOnly();
        }
        renderLearningView();
    } catch (error) {
        learningState.isLoading = false;
        learningState.error = error.message;
        renderLearningView();
    }
}

async function loadSkillSummary(skillName) {
    learningState.activeSkill = skillName;
    learningState.viewMode = "summary";
    learningState.isLoading = true;
    learningState.error = null;
    renderSkillSidebar();
    renderLearningView();

    try {
        const data = await apiRequest(`/api/learning/summary/?skill=${encodeURIComponent(skillName)}`);
        learningState.summaryData = data;
        learningState.isLoading = false;
        updateMockUnlockButton(data.allSkillsCompleted);
        renderLearningView();
    } catch (error) {
        learningState.isLoading = false;
        learningState.error = error.message;
        renderLearningView();
    }
}

function renderLevelTabs() {
    const skillObj = learningState.pathData?.skills.find(s => s.name === learningState.activeSkill);
    if (!skillObj) return "";

    const levelTabsHtml = skillObj.levels.map(lvl => {
        const isActive = learningState.viewMode !== "summary" && learningState.activeLevel === lvl.level;
        const lockLabel = lvl.unlocked ? "" : "🔒 ";
        let statusText = "Not started";
        if (!lvl.unlocked) {
            statusText = `Locked · Pass L${lvl.level - 1} (${learningState.pathData.passMark}%+)`;
        } else if (lvl.passed) {
            statusText = `Passed · ${lvl.bestScore}%`;
        } else if (lvl.status === "failed") {
            statusText = `Failed (${lvl.score}%) · Retry`;
        } else if (lvl.status === "in_progress") {
            statusText = `In progress (${lvl.answeredCount}/${lvl.totalQuestions || "?"})`;
        }

        const safeSkill = escapeHTML(skillObj.name).replace(/'/g, "\\'");
        return `
            <button type="button"
                    class="level-tab ${isActive ? "active" : ""} ${lvl.unlocked ? "" : "locked"}"
                    ${lvl.unlocked ? `onclick="loadLearningLevel('${safeSkill}', ${lvl.level}, false)"` : "disabled"}>
                <div class="level-tab-title">
                    <span>${lockLabel}Level ${lvl.level}: ${escapeHTML(lvl.name)}</span>
                    ${lvl.passed ? "<span>✓</span>" : ""}
                </div>
                <div class="level-tab-sub">${escapeHTML(statusText)}</div>
            </button>
        `;
    }).join("");

    const safeSkill = escapeHTML(skillObj.name).replace(/'/g, "\\'");
    const isSummaryActive = learningState.viewMode === "summary";
    const summaryTabHtml = `
        <button type="button"
                class="level-tab ${isSummaryActive ? "active" : ""}"
                onclick="loadSkillSummary('${safeSkill}')">
            <div class="level-tab-title">
                <span>Skill Summary</span>
                ${skillObj.status === "completed" ? "<span>★</span>" : ""}
            </div>
            <div class="level-tab-sub">${skillObj.passedLevels}/3 levels · Weak topics</div>
        </button>
    `;

    return `<div class="level-tabs">${levelTabsHtml}${summaryTabHtml}</div>`;
}

function formatQuestionTypeLabel(qType) {
    const labels = {
        mcq: "Multiple Choice",
        short_answer: "Concept Answer",
        predict_output: "Predict Output",
        write_code: "Write Code"
    };
    return labels[qType] || "Question";
}

function renderLearningView() {
    const main = document.getElementById("learningMain");
    if (!main || !learningState.activeSkill) return;

    const tabsHtml = renderLevelTabs();

    if (learningState.isLoading) {
        const skillObj = learningState.pathData?.skills.find(s => s.name === learningState.activeSkill);
        const label = skillObj ? skillObj.displayName : learningState.activeSkill;
        main.innerHTML = `
            ${tabsHtml}
            <div class="loading-box">
                <div class="spinner"></div>
                <p><b>Preparing ${escapeHTML(label)} — Level ${learningState.activeLevel}...</b></p>
                <p class="muted-text">Generating tailored Learn-first lesson and ${escapeHTML(learningState.pathData?.company || "")} style questions.</p>
            </div>
        `;
        return;
    }

    if (learningState.error) {
        const safeSkill = escapeHTML(learningState.activeSkill).replace(/'/g, "\\'");
        main.innerHTML = `
            ${tabsHtml}
            <div class="error-box">
                <b>Unable to load this module</b>
                <p>${escapeHTML(learningState.error)}</p>
                <button type="button" onclick="loadLearningLevel('${safeSkill}', ${learningState.activeLevel}, false)">Retry</button>
            </div>
        `;
        return;
    }

    if (learningState.viewMode === "summary" && learningState.summaryData) {
        main.innerHTML = tabsHtml + renderSkillSummaryHtml(learningState.summaryData);
        return;
    }

    const data = learningState.levelData;
    if (!data) {
        main.innerHTML = tabsHtml;
        return;
    }

    const safeSkill = escapeHTML(data.skill).replace(/'/g, "\\'");
    const fallbackHtml = data.isFallback ? `
        <div class="fallback-banner">
            <span>${escapeHTML(data.fallbackNotice || "Loaded curated offline module.")}</span>
            <button type="button" class="secondary" onclick="loadLearningLevel('${safeSkill}', ${data.level}, true)">
                Retry AI Generation
            </button>
        </div>
    ` : "";

    if (learningState.viewMode === "result") {
        main.innerHTML = tabsHtml + fallbackHtml + renderLevelResultHtml(data);
        return;
    }

    if (learningState.showLearnCard) {
        main.innerHTML = tabsHtml + fallbackHtml + renderLearnFirstCardHtml(data);
        return;
    }

    main.innerHTML = tabsHtml + fallbackHtml + renderQuestionCardHtml(data);
}

function renderLearnFirstCardHtml(data) {
    const learn = data.learnContent;
    const takeaways = (learn.keyTakeaways || []).length
        ? `<ul class="takeaways-list">${learn.keyTakeaways.map(t => `<li>${escapeHTML(t)}</li>`).join("")}</ul>`
        : "";
    const exampleHtml = learn.example
        ? `<div class="feedback-section"><b>Worked Example</b><pre class="code-block">${escapeHTML(learn.example)}</pre></div>`
        : "";

    const btnLabel = data.progress.learnCompleted
        ? "Return to Level Questions"
        : `Start Level ${data.level} Questions (${data.questions.length})`;

    return `
        <div class="learn-card">
            <div class="learn-eyebrow">Learn First · ${escapeHTML(data.displayName)} · Level ${data.level} (${escapeHTML(data.levelMeta.name)})</div>
            <h3>${escapeHTML(learn.title)}</h3>
            <p class="learn-explanation">${escapeHTML(learn.explanation)}</p>
            ${exampleHtml}
            ${takeaways ? `<b>Key Takeaways</b>${takeaways}` : ""}
            <button type="button" onclick="startLevelQuestions()">${escapeHTML(btnLabel)}</button>
        </div>
    `;
}

function renderQuestionCardHtml(data) {
    const questions = data.questions || [];
    const idx = Math.max(0, Math.min(learningState.currentQuestionIndex, questions.length - 1));
    const q = questions[idx];
    if (!q) return `<div class="error-box">No questions found for this level.</div>`;

    const answeredCount = questions.filter(item => item.submitted || item.skipped).length;
    const progressPct = questions.length ? Math.round((answeredCount / questions.length) * 100) : 0;
    const isFinalized = q.submitted; // Once submitted, locked for this attempt
    const isLast = idx === questions.length - 1;
    const allAnsweredNow = answeredCount >= questions.length;
    const currentDraft = q.submitted
        ? q.userAnswer
        : (learningState.draftAnswers[q.id] ?? (q.userAnswer || ""));

    let inputHtml = "";
    if (q.type === "mcq") {
        inputHtml = `
            <div class="mcq-options">
                ${(q.options || []).map((opt, optIdx) => {
                    const checked = currentDraft === opt ? "checked" : "";
                    const disabled = isFinalized ? "disabled" : "";
                    return `
                        <label class="mcq-option">
                            <input type="radio"
                                   name="mcq_${q.id}"
                                   value="${optIdx}"
                                   ${checked}
                                   ${disabled}
                                   onchange="saveMcqDraftAnswer(${q.id}, ${optIdx})">
                            <span>${escapeHTML(opt)}</span>
                        </label>
                    `;
                }).join("")}
            </div>
        `;
    } else {
        const isCodeStyle = q.type === "write_code" || q.type === "predict_output";
        const placeholder = q.type === "write_code"
            ? "Write your code solution here..."
            : q.type === "predict_output"
                ? "Enter the exact predicted output..."
                : "Write a clear, concise answer...";
        inputHtml = `
            <textarea id="learningAnswerInput"
                      class="${isCodeStyle ? "code-input" : ""}"
                      placeholder="${placeholder}"
                      oninput="saveDraftAnswer(${q.id}, this.value)"
                      ${isFinalized ? "disabled" : ""}>${escapeHTML(currentDraft)}</textarea>
        `;
    }

    const hintText = learningState.hintsByQid[q.id];
    const hintHtml = hintText
        ? `<div class="hint-box"><b>Hint:</b> ${escapeHTML(hintText)}</div>`
        : "";

    let feedbackHtml = "";
    if (q.submitted || q.skipped) {
        const cls = q.skipped
            ? "feedback-skipped"
            : (q.isCorrect ? "feedback-correct" : "feedback-incorrect");
        const headline = q.skipped
            ? "Question Skipped"
            : (q.isCorrect
                ? `Correct! (${q.scoreOutOf10}/10)`
                : `Needs Review (${q.scoreOutOf10}/10)`);
        const modelBlock = (q.type === "write_code" || q.type === "predict_output" || String(q.modelAnswer || "").includes("\n"))
            ? `<pre class="code-block">${escapeHTML(q.modelAnswer || "")}</pre>`
            : `<p><code>${escapeHTML(q.modelAnswer || "")}</code></p>`;

        feedbackHtml = `
            <div class="feedback-card ${cls}">
                <b>${headline}</b>
                <p>${escapeHTML(q.feedback || "")}</p>
                <div class="feedback-section">
                    <b>Model Answer:</b>
                    ${modelBlock}
                </div>
                <div class="feedback-section">
                    <b>Explanation:</b>
                    <p>${escapeHTML(q.explanation || "")}</p>
                </div>
                ${q.example ? `
                    <div class="feedback-section">
                        <b>Example:</b>
                        <pre class="code-block">${escapeHTML(q.example)}</pre>
                    </div>` : ""}
            </div>
        `;
    }

    const nextActionHtml = allAnsweredNow && isLast
        ? `<button type="button" onclick="openLevelResults()">View Level Results</button>`
        : `<button type="button" onclick="navigateQuestion(${idx + 1})" ${isLast ? "disabled" : ""}>Next Question</button>`;

    return `
        <div class="question-card">
            <div class="question-header">
                <div>
                    <b>Question ${idx + 1} of ${questions.length}</b>
                    <span class="muted-text"> · ${answeredCount}/${questions.length} answered</span>
                </div>
                <div class="question-badges">
                    <span class="type-badge">${escapeHTML(formatQuestionTypeLabel(q.type))}</span>
                    <span class="topic-badge">${escapeHTML(q.topic)}</span>
                    <button type="button" class="secondary" onclick="toggleLearnCard(true)">Review Lesson</button>
                </div>
            </div>
            <div class="bar"><div style="width:${progressPct}%"></div></div>

            <div class="question-prompt">${escapeHTML(q.question)}</div>
            ${q.codeSnippet ? `<pre class="code-block">${escapeHTML(q.codeSnippet)}</pre>` : ""}

            ${inputHtml}
            ${hintHtml}

            <div class="question-controls">
                <div class="question-controls-group">
                    <button type="button" class="secondary" onclick="navigateQuestion(${idx - 1})" ${idx === 0 ? "disabled" : ""}>Previous</button>
                    <button type="button" class="secondary" onclick="requestQuestionHint(${q.id})" ${!q.hasHint ? "disabled" : ""}>Hint</button>
                    <button type="button" class="secondary" onclick="submitLearningAnswer('skip')" ${isFinalized || learningState.isSubmitting ? "disabled" : ""}>Skip</button>
                </div>
                <div class="question-controls-group">
                    <button type="button" onclick="submitLearningAnswer('submit')" ${isFinalized || learningState.isSubmitting ? "disabled" : ""}>
                        ${learningState.isSubmitting ? "Evaluating..." : "Submit Answer"}
                    </button>
                    ${nextActionHtml}
                </div>
            </div>

            ${feedbackHtml}
        </div>
    `;
}

function renderLevelResultHtml(data) {
    const prog = data.progress;
    const score = prog.score;
    const passed = score >= data.passMark || prog.passed;
    const safeSkill = escapeHTML(data.skill).replace(/'/g, "\\'");

    const weakHtml = (prog.weakTopics && prog.weakTopics.length)
        ? `<div class="weak-topics-list">${prog.weakTopics.map(t => `<span class="weak-topic-pill">${escapeHTML(t)}</span>`).join("")}</div>`
        : `<p class="muted-text">No weak topics in this level!</p>`;

    const reviewRows = (data.questions || []).map((q, idx) => {
        const badgeClass = q.skipped
            ? "badge-in_progress"
            : (q.isCorrect ? "badge-passed" : "badge-failed");
        const statusLabel = q.skipped
            ? "Skipped (0/10)"
            : (q.isCorrect ? `Passed (${q.scoreOutOf10}/10)` : `Missed (${q.scoreOutOf10}/10)`);
        return `
            <div class="question">
                <div class="question-header">
                    <b>Q${idx + 1}: ${escapeHTML(q.topic)}</b>
                    <span class="skill-status-badge ${badgeClass}">${statusLabel}</span>
                </div>
                <p>${escapeHTML(q.question)}</p>
                <p><b>Model Answer:</b> <code>${escapeHTML(q.modelAnswer || "")}</code></p>
                <p><b>Explanation:</b> ${escapeHTML(q.explanation || "")}</p>
            </div>
        `;
    }).join("");

    let primaryCta = "";
    if (passed && data.level < 3) {
        primaryCta = `<button type="button" onclick="loadLearningLevel('${safeSkill}', ${data.level + 1}, false)">Continue to Level ${data.level + 1}</button>`;
    } else if (passed && data.level === 3) {
        primaryCta = `<button type="button" onclick="loadSkillSummary('${safeSkill}')">View Skill Summary</button>`;
    }

    return `
        <div class="level-result-card">
            <div class="learn-eyebrow">${escapeHTML(data.displayName)} · Level ${data.level} Result (Attempt #${prog.attemptNumber})</div>
            <h3>${passed ? `Level ${data.level} Passed! (${score}%)` : `Score: ${score}% — Need ${data.passMark}% to Pass`}</h3>
            <p>${passed
                ? (data.level < 3
                    ? `Great work! Level ${data.level + 1} is now unlocked.`
                    : `Awesome! You completed all 3 levels for ${escapeHTML(data.displayName)}.`)
                : `Review the explanations below and retry Level ${data.level} to unlock the next level.`}</p>

            <b>Topics to Review</b>
            ${weakHtml}

            <div class="question-controls-group">
                ${primaryCta}
                <button type="button" class="secondary" onclick="retryLearningLevel('${safeSkill}', ${data.level})">Retry Level ${data.level}</button>
                <button type="button" class="secondary" onclick="toggleLearnCard(true)">Review Lesson</button>
            </div>

            <div style="margin-top: 18px;">
                <b>Question-by-Question Explanations</b>
                ${reviewRows}
            </div>
        </div>
    `;
}

function renderSkillSummaryHtml(summary) {
    const levelCards = summary.levels.map(lvl => `
        <div class="summary-level-card">
            <div class="skill-nav-top">
                <b>Level ${lvl.level}: ${escapeHTML(lvl.name)}</b>
                <span class="skill-status-badge badge-${lvl.passed ? "passed" : escapeHTML(lvl.status)}">
                    ${lvl.passed ? "Passed" : escapeHTML(lvl.status.replace("_", " "))}
                </span>
            </div>
            <h2>${lvl.bestScore}%</h2>
            <p class="muted-text">Best score · Attempts: ${lvl.attemptNumber}</p>
        </div>
    `).join("");

    const weakHtml = summary.weakTopics.length
        ? `<div class="weak-topics-list">${summary.weakTopics.map(t => `<span class="weak-topic-pill">${escapeHTML(t)}</span>`).join("")}</div>`
        : `<p>Strong mastery across all topics in ${escapeHTML(summary.displayName)}!</p>`;

    const nextIncompleteSkill = learningState.pathData?.skills.find(
        s => s.name !== summary.skill && s.status !== "completed"
    );
    let nextButtonHtml = "";
    if (nextIncompleteSkill) {
        const safeNext = escapeHTML(nextIncompleteSkill.name).replace(/'/g, "\\'");
        nextButtonHtml = `<button type="button" onclick="selectLearningSkill('${safeNext}', true)">Next Skill: ${escapeHTML(nextIncompleteSkill.displayName)}</button>`;
    } else if (summary.allSkillsCompleted) {
        nextButtonHtml = `<button type="button" onclick="showPage('interview')">Proceed to Mock Interview</button>`;
    }

    return `
        <div class="skill-summary-card">
            <div class="learn-eyebrow">Skill Summary · ${escapeHTML(summary.company)} · ${escapeHTML(summary.role)}</div>
            <h3>${escapeHTML(summary.displayName)} — Overall Score: ${summary.overallScore}%</h3>
            <p>${summary.completed
                ? "All 3 levels completed! You are ready on this skill."
                : `${summary.passedLevels} of 3 levels passed so far.`}</p>

            <div class="summary-grid">${levelCards}</div>

            <b>Weak Topics to Revise</b>
            ${weakHtml}

            <div class="question-controls-group">
                ${nextButtonHtml}
            </div>
        </div>
    `;
}

function saveDraftAnswer(questionId, value) {
    learningState.draftAnswers[questionId] = value;
}

function saveMcqDraftAnswer(questionId, optIdx) {
    const q = learningState.levelData?.questions?.find(item => item.id === questionId);
    if (q && Array.isArray(q.options) && q.options[optIdx] !== undefined) {
        learningState.draftAnswers[questionId] = q.options[optIdx];
    }
}

function toggleLearnCard(show) {
    learningState.viewMode = "level";
    learningState.showLearnCard = show;
    renderLearningView();
}

async function startLevelQuestions() {
    const data = learningState.levelData;
    if (!data) return;
    if (!data.progress.learnCompleted) {
        try {
            await apiRequest("/api/learning/learn-complete/", {
                method: "POST",
                body: JSON.stringify({ skill: data.skill, level: data.level })
            });
            data.progress.learnCompleted = true;
            await refreshLearningPathOnly();
        } catch (error) {
            console.error(error);
        }
    }
    learningState.viewMode = "level";
    learningState.showLearnCard = false;
    renderLearningView();
}

async function navigateQuestion(newIndex) {
    const data = learningState.levelData;
    if (!data || !data.questions.length) return;
    const bounded = Math.max(0, Math.min(newIndex, data.questions.length - 1));
    learningState.currentQuestionIndex = bounded;
    learningState.viewMode = "level";
    learningState.showLearnCard = false;
    renderLearningView();

    try {
        await apiRequest("/api/learning/navigate/", {
            method: "POST",
            body: JSON.stringify({
                skill: data.skill,
                level: data.level,
                questionIndex: bounded
            })
        });
    } catch (error) {
        console.error(error);
    }
}

async function requestQuestionHint(questionId) {
    const data = learningState.levelData;
    if (!data) return;
    if (learningState.hintsByQid[questionId]) {
        renderLearningView();
        return;
    }
    try {
        const res = await apiRequest("/api/learning/hint/", {
            method: "POST",
            body: JSON.stringify({
                skill: data.skill,
                level: data.level,
                questionId
            })
        });
        learningState.hintsByQid[questionId] = res.hint;
        renderLearningView();
    } catch (error) {
        alert(error.message);
    }
}

async function submitLearningAnswer(action) {
    const data = learningState.levelData;
    if (!data || learningState.isSubmitting) return;

    const q = data.questions[learningState.currentQuestionIndex];
    if (!q) return;

    let answer = "";
    if (action !== "skip") {
        if (q.type === "mcq") {
            const checked = document.querySelector(`input[name="mcq_${q.id}"]:checked`);
            if (checked && Array.isArray(q.options) && q.options[Number(checked.value)] !== undefined) {
                answer = q.options[Number(checked.value)];
            } else {
                answer = learningState.draftAnswers[q.id] || "";
            }
        } else {
            const box = document.getElementById("learningAnswerInput");
            answer = box ? box.value.trim() : (learningState.draftAnswers[q.id] || "").trim();
        }
        if (!answer) {
            alert("Please enter or select an answer first, or click Skip.");
            return;
        }
        learningState.draftAnswers[q.id] = answer;
    }

    learningState.isSubmitting = true;
    renderLearningView();

    try {
        const res = await apiRequest("/api/learning/answer/", {
            method: "POST",
            body: JSON.stringify({
                skill: data.skill,
                level: data.level,
                questionId: q.id,
                answer,
                action,
                hintUsed: Boolean(learningState.hintsByQid[q.id])
            })
        });

        q.submitted = !res.skipped;
        q.skipped = res.skipped;
        q.userAnswer = answer;
        q.isCorrect = res.isCorrect;
        q.scoreOutOf10 = res.scoreOutOf10;
        q.feedback = res.feedback;
        q.modelAnswer = res.modelAnswer;
        q.explanation = res.explanation;
        q.example = res.example;

        data.progress.answeredCount = res.answeredCount;
        data.progress.score = res.levelScore;
        data.progress.attemptFinished = res.levelCompleted;
        if (res.levelCompleted) {
            data.progress.passed = res.levelPassed;
            data.progress.bestScore = Math.max(data.progress.bestScore || 0, res.levelScore);
            data.progress.weakTopics = res.weakTopics || [];
        }

        learningState.isSubmitting = false;
        learningState.lastResultPayload = res;

        await refreshLearningPathOnly();
        await updateDashboard();

        if (action === "skip" && !res.levelCompleted && learningState.currentQuestionIndex < data.questions.length - 1) {
            await navigateQuestion(learningState.currentQuestionIndex + 1);
        } else if (action === "skip" && res.levelCompleted) {
            learningState.viewMode = "result";
            renderLearningView();
        } else {
            renderLearningView();
        }
    } catch (error) {
        learningState.isSubmitting = false;
        renderLearningView();
        alert(error.message);
    }
}

function openLevelResults() {
    learningState.viewMode = "result";
    renderLearningView();
}

async function retryLearningLevel(skillName, level) {
    try {
        await apiRequest("/api/learning/retry/", {
            method: "POST",
            body: JSON.stringify({ skill: skillName, level })
        });
        learningState.draftAnswers = {};
        await loadLearningLevel(skillName, level, false);
    } catch (error) {
        alert(error.message);
    }
}

async function startInterview() {
    const questionBox = document.getElementById("interviewQuestion");
    const answerBox = document.getElementById("interviewAnswer");
    const submitButton = document.getElementById("evaluateInterviewButton");

    document.getElementById("interviewResult").textContent = "";
    answerBox.value = "";
    answerBox.disabled = true;
    submitButton.disabled = true;
    questionBox.textContent = "Starting interview...";

    try {
        const data = await apiRequest("/api/mock-interview/", {
            method: "POST",
            body: JSON.stringify({})
        });
        state.useGemini = data.useGemini;
        displayInterviewQuestion(data.question);
    } catch (error) {
        console.error("Could not start the interview:", error);
        questionBox.textContent = "Could not start the interview. Please try again.";
    }
}

function displayInterviewQuestion(question) {
    document.getElementById("interviewQuestion").textContent = question;
    document.getElementById("interviewAnswer").disabled = false;
    document.getElementById("evaluateInterviewButton").disabled = false;
    document.getElementById("interviewAnswer").focus();
}

async function evaluateInterview() {
    const answerBox = document.getElementById("interviewAnswer");
    const answer = answerBox.value.trim();
    const result = document.getElementById("interviewResult");

    if (!answer) {
        result.textContent = "Please write your answer first.";
        return;
    }

    result.textContent = "Evaluating answer...";

    try {
        const data = await apiRequest("/api/mock-interview/answer/", {
            method: "POST",
            body: JSON.stringify({ answer })
        });
        result.textContent = data.feedback || data.message || "Answer received.";
        if (data.finished) {
            state.interviewScore = data.interviewScore;
            finishInterview();
        } else {
            answerBox.value = "";
            displayInterviewQuestion(data.nextQuestion);
        }
    } catch (error) {
        result.textContent = error.message;
    }
}

function finishInterview() {
    const answerBox = document.getElementById("interviewAnswer");
    answerBox.disabled = true;
    document.getElementById("evaluateInterviewButton").disabled = true;
    document.getElementById("interviewQuestion").textContent =
        "Mock interview completed.";
    document.getElementById("interviewResult").innerHTML =
        "<b>Interview finished.</b> Review your answers and continue to the learning roadmap.";
    updateDashboard();
}

async function loadRoadmap() {
    const container = document.getElementById("roadmapContent");
    try {
        const data = await apiRequest("/api/roadmap/");
        container.innerHTML = data.items.map(item => `
            <div class="roadmap-item">
                <b>${escapeHTML(item.heading)}</b>
                <p>${escapeHTML(item.text)}</p>
            </div>
        `).join("");
    } catch (error) {
        container.textContent = error.message;
    }
}

async function updateDashboard() {
    const container = document.getElementById("skills");
    let data;
    try {
        data = await apiRequest("/api/dashboard/");
    } catch (error) {
        console.error("Could not refresh dashboard scores:", error);
        return;
    }
    state.company = data.company || state.company;
    state.resumeScore = data.resumeScore;
    state.missingSkills = data.missingSkills;
    state.assessmentScore = data.assessmentScore;
    state.assessmentTotal = data.assessmentTotal;
    state.interviewScore = data.interviewScore;
    updateMockUnlockButton(data.learningAllCompleted);

    const assessmentPercent = data.assessmentPercent;
    const interviewPercent = data.interviewPercent;
    const overallScore = data.overallScore;

    container.innerHTML = `
        <article class="card"><p>Resume Match</p><h2>${data.resumeScore || 0}%</h2><div class="bar"><div style="width:${data.resumeScore || 0}%"></div></div></article>
        <article class="card"><p>Missing Skills</p><h2>${data.missingSkills.length}</h2><div class="bar"><div style="width:${Math.min(data.missingSkills.length * 10, 100)}%"></div></div></article>
        <article class="card"><p>Learning Assessment</p><h2>${assessmentPercent === null ? "-" : assessmentPercent + "%"}</h2><div class="bar"><div style="width:${assessmentPercent || 0}%"></div></div></article>
        <article class="card"><p>Interview</p><h2>${interviewPercent === null ? "-" : interviewPercent + "%"}</h2><div class="bar"><div style="width:${interviewPercent || 0}%"></div></div></article>
        <article class="card overall-card"><p>Overall Performance</p><h2>${overallScore}%</h2><div class="bar"><div style="width:${overallScore}%"></div></div></article>
    `;
}

async function loadState() {
    try {
        const data = await apiRequest("/api/state/");
        state.company = data.company || "";
        state.role = data.role || "";
        state.foundSkills = data.foundSkills;
        state.missingSkills = data.missingSkills || data.missing_skills || [];
        state.resumeScore = data.resumeScore;
        state.assessmentScore = data.assessmentScore;
        state.assessmentTotal = data.assessmentTotal;
        state.interviewScore = data.interviewScore;
        if (data.company) document.getElementById("targetCompany").value = data.company;
        if (data.role) document.getElementById("role").value = data.role;
        if (state.company && state.role) {
            saveAnalysisBackup({
                company: state.company,
                role: state.role,
                foundSkills: state.foundSkills,
                missingSkills: state.missingSkills,
                resumeScore: state.resumeScore
            });
        }
        updateMockUnlockButton(data.learningAllCompleted);
        await updateDashboard();
    } catch (error) {
        console.error("Could not load saved placement data:", error);
    }
}

function resolveHashPage() {
    const hashPage = window.location.hash.replace("#", "");
    return ["front", "dashboard", "resume", "coding", "interview"].includes(hashPage)
        ? hashPage
        : "front";
}

function showPage(pageId) {
    document.querySelectorAll(".page").forEach(page => {
        page.classList.toggle("active-page", page.id === pageId);
    });

    document.body.classList.toggle("sidebar-hidden", pageId !== "front");

    document.querySelectorAll(".nav-link").forEach(link => {
        link.classList.remove("active");
    });

    const links = document.querySelectorAll(".nav-link");
    const pageIndex = {
        resume: 0,
        coding: 1,
        interview: 2,
        dashboard: 3,
        front: -1
    };
    if (links[pageIndex[pageId]]) {
        links[pageIndex[pageId]].classList.add("active");
    }

    if (window.location.hash !== `#${pageId}`) {
        history.pushState({ page: pageId }, "", `#${pageId}`);
    }
    document.title = `${pageId === "dashboard"
        ? "Dashboard"
        : pageId === "front"
            ? "PlacementAI"
        : pageId === "resume"
            ? "Resume Upload"
            : pageId === "coding"
                ? "Learning Assessment"
                : "Mock Interview & Roadmap"} | PlacementAI`;

    if (pageId === "coding") {
        initLearningAssessment(false);
    } else if (pageId === "interview" && state.role) {
        loadRoadmap();
    } else if (pageId === "dashboard") {
        updateDashboard();
    }

    window.scrollTo({ top: 0, behavior: "smooth" });
}

document.addEventListener("DOMContentLoaded", () => {
    loadState();
    showPage(resolveHashPage());
});

window.addEventListener("hashchange", () => {
    showPage(resolveHashPage());
});

window.addEventListener("popstate", () => {
    showPage(resolveHashPage());
});
