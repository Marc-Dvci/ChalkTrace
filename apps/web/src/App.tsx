import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { api } from "./api";
import { describeMotionState, describeVelocityTrend, velocityAt } from "./motion";
import type {
  AttemptResult,
  ChallengeResult,
  Concept,
  DemoPayload,
  EducatorAudit,
  HintResult,
  LessonRelease,
  ProofCard,
  ProofVerification,
  SourceSpan,
  TeachBackResult,
  View
} from "./types";

type IconName = "learn" | "map" | "build" | "trace" | "audit" | "check" | "source" | "wifi" | "arrow" | "shield" | "spark";

const iconPaths: Record<IconName, string> = {
  learn: "M5 4h10a3 3 0 0 1 3 3v11H8a3 3 0 0 1-3-3V4Zm3 4h7M8 12h5",
  map: "m4 6 5-2 6 2 5-2v14l-5 2-6-2-5 2V6Zm5-2v14m6-12v14",
  build: "M4 7h16M7 4v6m10-6v6M5 12h4v4H5v-4Zm10 0h4v4h-4v-4ZM10 18h4",
  trace: "M6 5h12M6 12h12M6 19h12M8 3v4m8 3v4M10 17v4",
  audit: "M9 3h6v4H9V3ZM5 7h14v14H5V7Zm4 7 2 2 4-4",
  check: "m5 12 4 4L19 6",
  source: "M6 3h9l4 4v14H6V3Zm9 0v5h4M9 12h7M9 16h5",
  wifi: "M3 9a14 14 0 0 1 18 0M6 13a9 9 0 0 1 12 0m-8 4a3 3 0 0 1 4 0M12 20h.01",
  arrow: "M5 12h14m-5-5 5 5-5 5",
  shield: "M12 3 4.5 6v5.5c0 4.7 3.2 8 7.5 9.5 4.3-1.5 7.5-4.8 7.5-9.5V6L12 3Zm-3 9 2 2 4-5",
  spark: "m12 3 1.3 4.7L18 9l-4.7 1.3L12 15l-1.3-4.7L6 9l4.7-1.3L12 3Zm6 12 .7 2.3L21 18l-2.3.7L18 21l-.7-2.3L15 18l2.3-.7L18 15Z"
};

function Icon({ name, size = 20 }: { name: IconName; size?: number }) {
  return (
    <svg className="icon" width={size} height={size} viewBox="0 0 24 24" aria-hidden="true">
      <path d={iconPaths[name]} />
    </svg>
  );
}

const focusableSelector = [
  "button:not([disabled])",
  "a[href]",
  "input:not([disabled])",
  "textarea:not([disabled])",
  "select:not([disabled])",
  '[tabindex]:not([tabindex="-1"])'
].join(",");

function useDialogFocus<T extends HTMLElement>(onClose: () => void) {
  const dialogRef = useRef<T>(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    const previouslyFocused = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    const dialog = dialogRef.current;
    const initialTarget = dialog?.querySelector<HTMLElement>(focusableSelector) ?? dialog;
    initialTarget?.focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab" || !dialog) return;
      const focusable = Array.from(dialog.querySelectorAll<HTMLElement>(focusableSelector));
      if (!focusable.length) {
        event.preventDefault();
        dialog.focus();
        return;
      }
      const first = focusable[0]!;
      const last = focusable[focusable.length - 1]!;
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      previouslyFocused?.focus();
    };
  }, []);

  return dialogRef;
}

export { describeMotionState } from "./motion";

export function proofVerificationMatches(card: ProofCard, verification: ProofVerification) {
  return Boolean(
    verification.valid
    && card.attestation
    && verification.proof_id === card.proof_id
    && verification.object_hash === card.object_hash
    && verification.verification_policy === card.verification_policy
    && verification.algorithm === card.attestation.algorithm
    && verification.key_id === card.attestation.key_id
  );
}

/**
 * Every released lesson must carry its own current attestation over its exact bytes; a card
 * without a matching verified identity is never presented as verified.
 */
export function releaseVerificationMatches(demo: DemoPayload, verification: ProofVerification) {
  if (!proofVerificationMatches(demo.proof_card, verification)) return false;
  const lessons = demo.lessons ?? [];
  const verified = verification.lessons ?? [];
  if (lessons.length === 0) return true;
  return lessons.every((lesson) => {
    const match = verified.find((entry) => entry.lesson_id === lesson.lesson_id);
    return Boolean(match && proofVerificationMatches(lesson.proof_card, match));
  });
}

const navItems: Array<{ id: View; label: string; icon: IconName }> = [
  { id: "learn", label: "Learn", icon: "learn" },
  { id: "map", label: "Course map", icon: "map" },
  { id: "build", label: "Build & verify", icon: "build" },
  { id: "trace", label: "Evidence trace", icon: "trace" },
  { id: "instructor", label: "Instructor", icon: "audit" }
];

function errorMessage(reason: unknown, fallback: string) {
  return reason instanceof Error && reason.message ? reason.message : fallback;
}

function activityTitle(activityId?: string) {
  if (!activityId) return "Next verified activity";
  const titles: Record<string, string> = {
    activity_sign_contrast: "Direction/sign contrast",
    activity_graph_transfer: "Velocity-graph transfer",
    activity_accel_definition: "Acceleration definition"
  };
  return titles[activityId] ?? activityId.replaceAll("_", " ");
}

/**
 * Resolve the lesson a view should render. The released workspace ships several verified
 * lessons; older projections that predate the lesson registry still deliver exactly one.
 */
export function resolveLesson(demo: DemoPayload, lessonId: string | null): LessonRelease {
  const lessons = demo.lessons ?? [];
  return (
    lessons.find((lesson) => lesson.lesson_id === lessonId)
    ?? lessons[0]
    ?? {
      lesson_id: "lesson_current",
      activity_id: demo.next_activity?.activity_id ?? "activity_sign_contrast",
      title: "When negative acceleration speeds you up",
      subtitle: "Compare velocity and acceleration signs across motion, graph, and symbolic representations.",
      duration_min: 8,
      concept_id: "con_sign_reasoning",
      item: demo.current_item,
      artifact: demo.artifact,
      proof_card: demo.proof_card
    }
  );
}

function LoadingScreen() {
  return (
    <main className="loading-screen" aria-live="polite">
      <div className="brand-mark large"><span>CT</span></div>
      <div className="loading-line"><i /><i /><i /></div>
      <p>Opening your learning workspace…</p>
    </main>
  );
}

function EmptyError({ message, retry }: { message: string; retry: () => void }) {
  return (
    <main className="error-screen">
      <div className="error-code">Course state is safe</div>
      <h1>ChalkTrace could not open this workspace.</h1>
      <p>{message}</p>
      <button className="button primary" onClick={retry}>Try again</button>
    </main>
  );
}

function App() {
  const [demo, setDemo] = useState<DemoPayload | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [view, setView] = useState<View>("learn");
  const [online, setOnline] = useState(navigator.onLine);
  const [offlineReady, setOfflineReady] = useState(false);
  const [proofOpen, setProofOpen] = useState(false);
  const [proofValid, setProofValid] = useState<boolean | null>(null);
  const [guideOpen, setGuideOpen] = useState(false);
  const [selectedSource, setSelectedSource] = useState<SourceSpan | null>(null);
  const [selectedConcept, setSelectedConcept] = useState<Concept | null>(null);
  const [nestedModalOpen, setNestedModalOpen] = useState(false);
  const [attempt, setAttempt] = useState<AttemptResult | null>(null);
  const [activeLessonId, setActiveLessonId] = useState<string | null>(null);
  const sessionId = useMemo(() => {
    const stored = window.sessionStorage.getItem("chalktrace-session");
    if (stored) return stored;
    const created = `workspace_${crypto.randomUUID()}`;
    window.sessionStorage.setItem("chalktrace-session", created);
    return created;
  }, []);
  const navigate = (nextView: View) => {
    setView(nextView);
    window.scrollTo({ top: 0, behavior: "smooth" });
    requestAnimationFrame(() => document.getElementById("main-content")?.focus({ preventScroll: true }));
  };

  const load = () => {
    setLoadError(null);
    setProofValid(null);
    Promise.all([api.demo(sessionId), api.verifyProof()])
      .then(([payload, proofResult]) => {
        const verified = releaseVerificationMatches(payload, proofResult);
        if (!verified) {
          throw new Error("A released learning object does not have a current trusted release attestation.");
        }
        setProofValid(true);
        setSelectedConcept(payload.concepts.find((concept) => concept.concept_id === "con_sign_reasoning") ?? payload.concepts[0] ?? null);
        setDemo(payload);
        void api.offlineReady().then(setOfflineReady).catch(() => setOfflineReady(false));
      })
      .catch((error: unknown) => setLoadError(error instanceof Error ? error.message : "Unknown error"));
  };

  useEffect(load, []);
  const applyChallengeOutcome = async (outcome: ChallengeResult) => {
    await api.revokeCachedPaths(outcome.revoked_cache_paths);
    const refreshed = await api.demo(sessionId);
    setDemo(refreshed);
    if (outcome.status === "withdrawn" || outcome.status === "corrected") setAttempt(null);
  };
  useEffect(() => {
    const refreshOfflineState = () => {
      void api.offlineReady().then(setOfflineReady).catch(() => setOfflineReady(false));
    };
    const goOnline = () => { setOnline(true); refreshOfflineState(); };
    const goOffline = () => { setOnline(false); refreshOfflineState(); };
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    navigator.serviceWorker?.addEventListener("controllerchange", refreshOfflineState);
    void navigator.serviceWorker?.ready.then(refreshOfflineState);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
      navigator.serviceWorker?.removeEventListener("controllerchange", refreshOfflineState);
    };
  }, []);

  if (loadError) return <EmptyError message={loadError} retry={load} />;
  if (!demo) return <LoadingScreen />;
  const modalOpen = proofOpen || selectedSource !== null || nestedModalOpen;
  const activeLesson = resolveLesson(demo, activeLessonId);
  const passedChecks = activeLesson.proof_card.checks.filter((check) => check.status === "pass").length;
  const requiredChecks = activeLesson.proof_card.checks.length;
  const openLesson = (lessonId: string) => {
    setActiveLessonId(lessonId);
    setAttempt(null);
  };

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Primary navigation" inert={modalOpen ? true : undefined} aria-hidden={modalOpen || undefined}>
        <button className="brand" onClick={() => navigate("learn")} aria-label="ChalkTrace home">
          <span className="brand-mark"><span>CT</span></span>
          <span className="brand-name">ChalkTrace</span>
        </button>

        <div className="course-switcher">
          <div className="course-icon">EM</div>
          <div><strong>{demo.course_title}</strong><span>Synthetic judge workspace</span></div>
          <span className={`course-mode ${proofValid === false ? "blocked" : ""}`}>{proofValid === null ? "Checking" : proofValid ? "Verified" : "Blocked"}</span>
        </div>

        <nav>
          <p className="nav-label">Study</p>
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-item ${view === item.id ? "active" : ""}`}
              onClick={() => navigate(item.id)}
              aria-current={view === item.id ? "page" : undefined}
            >
              <Icon name={item.icon} />
              <span>{item.label}</span>
              {item.id === "learn" && <small>Active</small>}
              {item.id === "build" && <small>{passedChecks}/{requiredChecks}</small>}
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <div className={`connection ${online ? "online" : "offline"}`}>
            <Icon name="wifi" size={17} />
            <span>{online ? offlineReady ? "Online · offline copy ready" : "Online · preparing offline copy" : offlineReady ? "Offline · lesson ready" : "Offline · reload unavailable"}</span>
          </div>
          <div className="learner-chip"><span>M</span><div><strong>{demo.learner_name}</strong><small>Learner profile</small></div></div>
        </div>
      </aside>

      <div className="workspace" inert={modalOpen ? true : undefined} aria-hidden={modalOpen || undefined}>
        {!online && offlineReady && (
          <div className="offline-banner" role="status">
            <Icon name="wifi" size={17} />
            Offline mode: the cached lesson, simulation, sources, and ProofCard are ready. Connected actions resume automatically.
          </div>
        )}
        {!online && !offlineReady && <div className="offline-banner warning" role="alert"><Icon name="wifi" size={17} />This page remains usable, but it was not fully cached; do not reload until the connection returns.</div>}
        <header className="topbar">
          <div className="crumb"><span>{demo.course_title}</span><b>/</b><strong>{view === "learn" ? "Active lesson" : navItems.find((item) => item.id === view)?.label}</strong></div>
          <div className="top-actions">
            <button className="quiet-button" onClick={() => setGuideOpen((open) => !open)} aria-expanded={guideOpen}><Icon name="spark" size={17} /> Product tour</button>
            <button className="proof-pill" onClick={() => setProofOpen(true)} aria-label={proofValid ? "Open verified ProofCard" : "Open ProofCard verification status"}>
              <Icon name="shield" size={17} />
              <span>{proofValid === null ? "Verifying proof" : proofValid ? "Proof verified" : "Proof not attested"}</span>
              <small>{passedChecks}/{requiredChecks} checks</small>
            </button>
          </div>
        </header>

        <main id="main-content" tabIndex={-1}>
          {view === "learn" && <LearnView key={activeLesson.lesson_id} demo={demo} lesson={activeLesson} onSelectLesson={openLesson} sessionId={sessionId} online={online} attempt={attempt} onAttempt={setAttempt} onOpenProof={() => setProofOpen(true)} onOpenSource={setSelectedSource} onNavigate={navigate} onChallengeOutcome={applyChallengeOutcome} onModalChange={setNestedModalOpen} proofValid={proofValid} />}
          {view === "map" && <MapView demo={demo} selected={selectedConcept} onSelect={setSelectedConcept} onOpenSource={setSelectedSource} onNavigate={navigate} onStartLesson={openLesson} />}
          {view === "build" && <BuildView demo={demo} lesson={activeLesson} onSelectLesson={setActiveLessonId} proofValid={proofValid} onOpenProof={() => setProofOpen(true)} />}
          {view === "trace" && <TraceView demo={demo} sessionId={sessionId} online={online} proofValid={proofValid} attempt={attempt} onOpenProof={() => setProofOpen(true)} onOpenSource={setSelectedSource} onChallengeOutcome={applyChallengeOutcome} onModalChange={setNestedModalOpen} />}
          {view === "instructor" && <InstructorView demo={demo} online={online} onOpenSource={setSelectedSource} onNavigate={navigate} />}
        </main>
      </div>

      {guideOpen && <div inert={modalOpen ? true : undefined} aria-hidden={modalOpen || undefined}><ProductTour view={view} onNavigate={navigate} onClose={() => setGuideOpen(false)} /></div>}
      {proofOpen && <ProofDrawer card={activeLesson.proof_card} valid={proofValid} onClose={() => setProofOpen(false)} />}
      {selectedSource && <SourceDrawer source={selectedSource} onClose={() => setSelectedSource(null)} />}
    </div>
  );
}

function ProductTour({ view, onNavigate, onClose }: { view: View; onNavigate: (view: View) => void; onClose: () => void }) {
  const steps: Array<{ view: View; label: string }> = [
    { view: "learn", label: "Try the learner experience" },
    { view: "map", label: "Open a cited concept" },
    { view: "build", label: "Inspect a real rejection" },
    { view: "trace", label: "Follow source to next action" },
    { view: "instructor", label: "Review the instructor queue" }
  ];
  const index = Math.max(0, steps.findIndex((step) => step.view === view));
  const next = steps[(index + 1) % steps.length]!;
  return (
    <aside className="demo-guide" aria-label="Product tour">
      <button className="close" onClick={onClose} aria-label="Close product tour">×</button>
      <div className="eyebrow"><Icon name="spark" size={15} /> Product tour · {index + 1}/{steps.length}</div>
      <strong>{steps[index]?.label}</strong>
      <p>See how course evidence becomes a verified, adaptive learning path.</p>
      <button onClick={() => onNavigate(next.view)}>Next: {next.label} <Icon name="arrow" size={16} /></button>
    </aside>
  );
}

export function LearnView({
  demo,
  lesson,
  onSelectLesson,
  sessionId,
  online,
  attempt,
  onAttempt,
  onOpenProof,
  onOpenSource,
  onNavigate,
  onChallengeOutcome,
  onModalChange,
  proofValid
}: {
  demo: DemoPayload;
  lesson?: LessonRelease;
  onSelectLesson?: (lessonId: string) => void;
  sessionId: string;
  online: boolean;
  attempt: AttemptResult | null;
  onAttempt: (attempt: AttemptResult | null) => void;
  onOpenProof: () => void;
  onOpenSource: (source: SourceSpan) => void;
  onNavigate: (view: View) => void;
  onChallengeOutcome: (outcome: ChallengeResult) => Promise<void>;
  onModalChange?: (open: boolean) => void;
  proofValid: boolean | null;
}) {
  const [selected, setSelected] = useState<string | null>(null);
  const [hint, setHint] = useState<HintResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [challengeOpen, setChallengeOpen] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [scenarioMatchesQuestion, setScenarioMatchesQuestion] = useState(true);
  const activeLesson = lesson ?? resolveLesson(demo, null);
  const item = activeLesson.item;
  const lessons = demo.lessons ?? [];
  const lessonSources = demo.sources.filter((source) => item.source_span_ids.includes(source.span_id));
  const passedChecks = activeLesson.proof_card.checks.filter((check) => check.status === "pass").length;
  const requiredChecks = activeLesson.proof_card.checks.length;
  const selectedDecision = attempt?.decision_card.alternatives.find((candidate) => candidate.activity_id === attempt.decision_card.selected_activity_id);
  const nextActivityId = attempt?.decision_card.selected_activity_id ?? demo.next_activity.activity_id;
  const nextActivityTitle = activityTitle(nextActivityId);
  const nextActivityReason = attempt?.decision_card.learner_explanation ?? demo.next_activity.reason;
  const nextActivitySuccess = selectedDecision?.predicted_success ?? demo.next_activity.target_p_correct;
  const nextActivityInterval = selectedDecision?.success_interval;

  useEffect(() => {
    onModalChange?.(challengeOpen);
    return () => onModalChange?.(false);
  }, [challengeOpen, onModalChange]);

  const submit = async () => {
    if (!online || !selected || busy || !scenarioMatchesQuestion) return;
    setBusy(true);
    setActionError(null);
    try {
      onAttempt(await api.attempt(sessionId, item.item_id, selected));
    } catch (reason) {
      setActionError(errorMessage(reason, "We could not check this attempt. Your selection is still here; please try again."));
    } finally {
      setBusy(false);
    }
  };

  const nextHint = async () => {
    if (!online || busy) return;
    setBusy(true);
    setActionError(null);
    try {
      setHint(await api.hint(sessionId, item.item_id));
    } catch (reason) {
      setActionError(errorMessage(reason, "We could not load the next hint. Please try again."));
    } finally {
      setBusy(false);
    }
  };

  const reset = async () => {
    if (busy) return;
    setActionError(null);
    if (!online) {
      setSelected(null);
      onAttempt(null);
      setHint(null);
      return;
    }
    setBusy(true);
    try {
      await api.reset(sessionId);
      setSelected(null);
      onAttempt(null);
      setHint(null);
    } catch (reason) {
      setActionError(errorMessage(reason, "We could not reset the server-side attempt. Please try again."));
    } finally {
      setBusy(false);
    }
  };

  const moveChoiceFocus = (event: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    const directions: Record<string, number> = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 };
    let nextIndex = directions[event.key] === undefined ? index : (index + directions[event.key]! + item.choices.length) % item.choices.length;
    if (event.key === "Home") nextIndex = 0;
    if (event.key === "End") nextIndex = item.choices.length - 1;
    if (nextIndex === index && !["Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const nextChoice = item.choices[nextIndex];
    if (!nextChoice) return;
    setSelected(nextChoice.choice_id);
    onAttempt(null);
    setActionError(null);
    event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="radio"]')[nextIndex]?.focus();
  };

  return (
    <>
    <div className="learn-page page" inert={challengeOpen ? true : undefined} aria-hidden={challengeOpen || undefined}>
      {lessons.length > 1 && (
        <div className="lesson-switcher" role="tablist" aria-label="Released lessons">
          {lessons.map((entry) => {
            const active = entry.lesson_id === activeLesson.lesson_id;
            const entryPassed = entry.proof_card.checks.filter((check) => check.status === "pass").length;
            return (
              <button
                key={entry.lesson_id}
                role="tab"
                aria-selected={active}
                tabIndex={active ? 0 : -1}
                className={`lesson-tab ${active ? "active" : ""}`}
                onClick={() => onSelectLesson?.(entry.lesson_id)}
              >
                <strong>{entry.title}</strong>
                <small><Icon name="shield" size={13} /> {entryPassed}/{entry.proof_card.checks.length} · {entry.duration_min} min</small>
              </button>
            );
          })}
        </div>
      )}

      <section className="lesson-heading">
        <div>
          <div className="eyebrow">Course objective <span>•</span> {activeLesson.duration_min} min</div>
          <h1>{activeLesson.title}</h1>
          <p>{activeLesson.subtitle}</p>
        </div>
        <div className="lesson-heading-actions">
          <button className="why-button" onClick={() => onNavigate("trace")}><span>?</span> Why this now?</button>
          <button className={`verified-button ${proofValid === false ? "unattested" : ""}`} onClick={onOpenProof}>
            <Icon name="shield" size={18} />
            {proofValid === null ? "Verifying" : proofValid ? "Verified" : "Inspect proof"}
            <b>{passedChecks}/{requiredChecks}</b>
          </button>
        </div>
      </section>

      <div className="lesson-grid">
        <div className="lesson-main">
          <MotionExplorer key={activeLesson.lesson_id} initialVelocity={activeLesson.artifact.initial_velocity} initialAcceleration={activeLesson.artifact.acceleration} onScenarioMatchChange={setScenarioMatchesQuestion} />

          <section className="question-card" aria-labelledby="question-title">
            <div className="question-kicker"><span>01</span><div>Prediction check<small>One answer · course notation</small></div></div>
            <h2 id="question-title">{item.prompt}</h2>
            <div className="choice-list" role="radiogroup" aria-label="Answer choices">
              {item.choices.map((choice, index) => (
                <button
                  key={choice.choice_id}
                  role="radio"
                  aria-checked={selected === choice.choice_id}
                  className={`choice ${selected === choice.choice_id ? "selected" : ""}`}
                  onClick={() => { setSelected(choice.choice_id); onAttempt(null); setActionError(null); }}
                  onKeyDown={(event) => moveChoiceFocus(event, index)}
                  tabIndex={selected === null ? (index === 0 ? 0 : -1) : selected === choice.choice_id ? 0 : -1}
                >
                  <span className="choice-key">{String.fromCharCode(65 + index)}</span>
                  <span>{choice.text}</span>
                  <i>{selected === choice.choice_id ? "●" : ""}</i>
                </button>
              ))}
            </div>

            {attempt && (
              <div className={`feedback ${attempt.correct ? "correct" : "productive"}`} role="status">
                <div className="feedback-icon">{attempt.correct ? "✓" : "↗"}</div>
                <div>
                  <strong>{attempt.correct ? "Reasoning confirmed" : "Productive error detected"}</strong>
                  <p>{attempt.feedback}</p>
                  {attempt.misconception_evidence && (
                    <div className="misconception-evidence">
                      <span className="evidence-badge">Documented misconception</span>
                      <strong>{attempt.misconception_evidence.documented_family}</strong>
                      <p>{attempt.misconception_evidence.description}</p>
                      <a href={attempt.misconception_evidence.citation.url} target="_blank" rel="noreferrer">
                        {attempt.misconception_evidence.citation.authors} {attempt.misconception_evidence.citation.title}. <i>{attempt.misconception_evidence.citation.publication}</i>, {attempt.misconception_evidence.citation.locator} ({attempt.misconception_evidence.citation.year}) ↗
                      </a>
                      <small>Published research documents this misconception family; it does not endorse this item.</small>
                    </div>
                  )}
                </div>
              </div>
            )}
            {hint && (
              <div className={`hint-panel ${hint.answer_may_be_revealed ? "revealing" : "protected"}`} role="status">
                <div><span>{hint.stage.replaceAll("_", " ")}</span><small>{hint.answer_may_be_revealed ? "Worked evidence available" : "Answer remains protected"}</small></div>
                <p>{hint.content}</p>
              </div>
            )}
            {actionError && <div className="action-error" role="alert"><strong>That action did not complete.</strong><span>{actionError}</span></div>}
            {!scenarioMatchesQuestion && <div className="action-error" role="status"><strong>Exploration scenario differs from the graded question.</strong><span>Restore the {activeLesson.artifact.initial_velocity} m/s, {activeLesson.artifact.acceleration} m/s² scenario in the simulator before submitting this item.</span></div>}

            <div className="question-actions">
              <button className="button subtle" onClick={nextHint} disabled={busy || !online}><span className="bulb">✦</span>{hint ? "More help" : "Give me a hint"}</button>
              <button className="text-action" onClick={reset} disabled={busy}>Reset attempt</button>
              <button className="button primary submit" onClick={submit} disabled={!online || !selected || busy || !scenarioMatchesQuestion}>{busy ? "Checking…" : online ? scenarioMatchesQuestion ? "Check reasoning" : "Restore graded scenario" : "Connect to check"} <Icon name="arrow" size={17} /></button>
            </div>
          </section>

          {attempt?.misconception_id && (
            <section className="adaptation-card">
              <div className="adapt-icon">↳</div>
              <div><div className="eyebrow">Personalized next step</div><h3>{nextActivityTitle}</h3><p>{nextActivityReason}</p><small className="decision-meta">Decision interval {nextActivityInterval ? `${Math.round(nextActivityInterval[0] * 100)}–${Math.round(nextActivityInterval[1] * 100)}%` : "not yet estimated"} · {attempt.learning_twin.probability.data_sufficiency} evidence · {attempt.decision_card.attestation ? "session-signed" : "decision recorded"}</small></div>
              <div className="zpd"><small>Predicted success</small><strong>{Math.round(nextActivitySuccess * 100)}%</strong><span>signed selected alternative</span></div>
              <button onClick={() => onNavigate("trace")}>See decision trace <Icon name="arrow" size={16} /></button>
            </section>
          )}
        </div>

        <aside className="lesson-rail">
          <section className="rail-card evidence-card">
            <div className="rail-title"><Icon name="source" size={18} /><strong>Course evidence</strong><span>{lessonSources.length}</span></div>
            {lessonSources.map((source) => (
              <button key={source.span_id} className="source-link" onClick={() => onOpenSource(source)}>
                <span className={`source-kind ${source.media_type.startsWith("image/") ? "photo" : "doc"}`}>{source.media_type.startsWith("image/") ? "IMG" : "DOC"}</span>
                <div><strong>{source.document_title}</strong><small>{source.locator}</small></div>
                <span>↗</span>
              </button>
            ))}
          </section>

          <section className="rail-card decision-card">
            <div className="rail-title"><span className="reason-icon">◎</span><strong>Why this now?</strong></div>
            <p><strong>{nextActivityTitle}</strong><br />{nextActivityReason}</p>
            <div className="probability"><div><span style={{ width: `${nextActivitySuccess * 100}%` }} /></div><strong>{Math.round(nextActivitySuccess * 100)}%</strong></div>
            <small>{attempt ? "Signed predicted success" : "Target challenge level"} · inside your 60–80% challenge zone</small>
            <button onClick={() => onNavigate("trace")}>Open full decision <Icon name="arrow" size={15} /></button>
          </section>

          <TeachBackCard sessionId={sessionId} online={online} />

          <section className="rail-card protection-card">
            <Icon name="shield" size={22} />
            <div><strong>Answer protection active</strong><p>The artifact reports actions. The trusted grader owns correctness.</p></div>
          </section>

          <button className="challenge-link" onClick={() => setChallengeOpen(true)} disabled={!online}>⚑ {online ? "Challenge this item" : "Connect to challenge"}</button>
        </aside>
      </div>
    </div>
    {challengeOpen && <ChallengeDialog sessionId={sessionId} targetId={item.item_id} onOutcome={onChallengeOutcome} onClose={() => setChallengeOpen(false)} />}
    </>
  );
}

function TeachBackCard({ sessionId, online }: { sessionId: string; online: boolean }) {
  const [explanation, setExplanation] = useState("");
  const [result, setResult] = useState<TeachBackResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const analyze = async () => {
    if (!online || explanation.trim().length < 2 || busy) return;
    setBusy(true);
    setError(null);
    try {
      setResult(await api.teachBack(sessionId, explanation.trim()));
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Teach-back analysis failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rail-card teach-back-card" aria-labelledby="teach-back-title">
      <div className="rail-title"><Icon name="spark" size={18} /><strong id="teach-back-title">Teach it back</strong><span>Derived text only</span></div>
      <p>Explain the sign rule in your own words. Only this derived text is sent for deterministic alignment; raw voice or image data is never received.</p>
      <label htmlFor="teach-back-input">Your explanation</label>
      <textarea
        id="teach-back-input"
        value={explanation}
        onChange={(event) => { setExplanation(event.target.value); setResult(null); }}
        placeholder="For example: negative acceleration always means slowing down…"
        maxLength={4000}
        rows={3}
      />
      <button className="button primary full" onClick={analyze} disabled={!online || busy || explanation.trim().length < 2}>
        {busy ? "Aligning claims…" : online ? "Analyze explanation" : "Connect to analyze"}
      </button>
      {error && <p className="teach-error" role="alert">{error}</p>}
      {result && (
        <div className={`teach-result ${result.abstain ? "abstain" : result.claims.some((claim) => claim.status === "misconception") ? "diagnostic" : "supported"}`} aria-live="polite">
          <strong>{result.claims.some((claim) => claim.status === "misconception") ? "Smallest likely misconception" : result.abstain ? "More evidence needed" : "Claims aligned"}</strong>
          <p>{result.diagnostic_question}</p>
          <small>Deterministic course analysis · raw media not received · {result.claims.length} inspectable claim{result.claims.length === 1 ? "" : "s"}</small>
        </div>
      )}
    </section>
  );
}

function MotionExplorer({ initialVelocity, initialAcceleration, onScenarioMatchChange }: { initialVelocity: number; initialAcceleration: number; onScenarioMatchChange?: (matches: boolean) => void }) {
  const [velocity, setVelocity] = useState(initialVelocity);
  const [acceleration, setAcceleration] = useState(initialAcceleration);
  const [time, setTime] = useState(0);
  const [running, setRunning] = useState(false);
  const [prediction, setPrediction] = useState<"faster" | "slower" | null>(null);
  const raf = useRef<number | null>(null);
  const started = useRef(0);
  const scenarioMatches = velocity === initialVelocity && acceleration === initialAcceleration;

  useEffect(() => onScenarioMatchChange?.(scenarioMatches), [onScenarioMatchChange, scenarioMatches]);

  useEffect(() => {
    if (!running) return;
    started.current = performance.now() - time * 1000;
    const tick = (now: number) => {
      const next = Math.min(3, (now - started.current) / 1000);
      setTime(next);
      if (next >= 3) setRunning(false);
      else raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => { if (raf.current !== null) cancelAnimationFrame(raf.current); };
  }, [running]);

  const currentVelocity = velocityAt(velocity, acceleration, time);
  const motionState = describeMotionState(currentVelocity, acceleration);
  const position = Math.max(7, Math.min(93, 71 + (velocity * time + 0.5 * acceleration * time * time) * 3.4));
  const series = Array.from({ length: 13 }, (_, i) => velocityAt(velocity, acceleration, i / 4));
  const graphScale = Math.max(4, ...series.map(Math.abs));
  const graphY = (value: number) => 30 - (value / graphScale) * 23;
  const points = series.map((value, i) => `${6 + (i / 4) * 29},${graphY(value)}`).join(" ");
  const graphEnd = { x: 6 + 3 * 29, y: graphY(series[series.length - 1]!) };

  const restart = () => { setRunning(false); setTime(0); };
  return (
    <section className="explorer-card" aria-label="Interactive motion sign explorer">
      <div className="explorer-top">
        <div><span className="live-dot" /> Interactive model <small>deterministic seed 18472</small></div>
        <button onClick={() => { setVelocity(initialVelocity); setAcceleration(initialAcceleration); setPrediction(null); restart(); }} aria-label="Restore graded simulation scenario">↻ {scenarioMatches ? "Reset" : "Restore graded scenario"}</button>
      </div>
      <div className="explorer-body">
        <div className="simulation">
          <div className="sim-label"><span>Motion track</span><small>right is positive</small></div>
          <div className="track" aria-label={`Cart at simulation time ${time.toFixed(1)} seconds`}>
            <div className="track-arrow">positive direction →</div>
            <div className="ticks">{Array.from({ length: 9 }, (_, i) => <i key={i}><span>{i * 2 - 8}</span></i>)}</div>
            <div className="cart" style={{ left: `${position}%` }}><b><span className={motionState.direction}>{motionState.direction === "left" ? "←" : motionState.direction === "right" ? "→" : "•"}</span>{currentVelocity.toFixed(1)} m/s</b><div /><i /></div>
          </div>
          <div className="vector-row"><span className="vector velocity">velocity <b>{currentVelocity.toFixed(1)} m/s</b></span><span className="vector accel">acceleration <b>{acceleration} m/s²</b></span></div>

          <div className="prediction-row">
            <div><strong>Predict before running</strong><small>What happens to speed?</small></div>
            <button className={prediction === "faster" ? "chosen" : ""} aria-pressed={prediction === "faster"} onClick={() => setPrediction("faster")}>Speeds up</button>
            <button className={prediction === "slower" ? "chosen" : ""} aria-pressed={prediction === "slower"} onClick={() => setPrediction("slower")}>Slows down</button>
            <button className="run" disabled={!prediction || running} onClick={() => { if (time >= 3) setTime(0); setRunning(true); }}>{running ? "Running…" : "Run 3 s"} ▶</button>
          </div>
        </div>

        <div className="control-panel">
          <label><span>Initial velocity <b>{velocity} m/s</b></span><input type="range" min="-8" max="8" step="1" value={velocity} onChange={(event) => { setVelocity(Number(event.target.value)); setPrediction(null); restart(); }} /><small><i>−8</i><i>0</i><i>+8</i></small></label>
          <label><span>Acceleration <b>{acceleration} m/s²</b></span><input className="coral" type="range" min="-4" max="4" step="1" value={acceleration} onChange={(event) => { setAcceleration(Number(event.target.value)); setPrediction(null); restart(); }} /><small><i>−4</i><i>0</i><i>+4</i></small></label>
          <div className="sign-comparison">
            <span>Sign comparison</span>
            <div><b className={motionState.velocitySign}>v {motionState.velocitySymbol}</b><i>{motionState.relation}</i><b className={`${motionState.accelerationSign} coral`}>a {motionState.accelerationSymbol}</b></div>
          </div>
        </div>
      </div>

      <div className="representation-row">
        <div className="graph-panel"><div><strong>Velocity–time</strong><small>slope = acceleration</small></div><svg viewBox="0 0 100 60" role="img" aria-label={`Velocity ${describeVelocityTrend(acceleration)} linearly from ${velocity} metres per second with acceleration ${acceleration}`}><path className="axis" d="M6 4v50h90" /><path className="zero-line" d="M6 30h90" /><polyline points={points} /><circle className="graph-dot" cx={graphEnd.x} cy={graphEnd.y} r="2.4" /></svg></div>
        <div className="sign-table-panel"><div><strong>Linked sign table</strong><small>current state</small></div><div className="sign-head"><span>velocity</span><span>acceleration</span><span>speed</span></div><div className="sign-values"><b>{motionState.velocitySign}</b><b>{motionState.accelerationSign}</b><b className="result">{motionState.speedLabel}</b></div></div>
        <div className="time-panel"><div><strong>Simulation</strong><small>replayable</small></div><strong>{time.toFixed(1)}<span> s</span></strong><div><span style={{ width: `${(time / 3) * 100}%` }} /></div><small>v(t) = {currentVelocity.toFixed(1)} m/s</small></div>
      </div>
    </section>
  );
}

export function MapView({ demo, selected, onSelect, onOpenSource, onNavigate, onStartLesson }: { demo: DemoPayload; selected: Concept | null; onSelect: (concept: Concept) => void; onOpenSource: (source: SourceSpan) => void; onNavigate: (view: View) => void; onStartLesson?: (lessonId: string) => void }) {
  const byId = new Map(demo.concepts.map((concept) => [concept.concept_id, concept]));
  const citedConcepts = demo.concepts.filter((concept) => concept.source_span_ids.length > 0).length;
  const selectedLesson = (demo.lessons ?? []).find((lesson) => lesson.lesson_id === selected?.lesson_id);
  const startLesson = () => {
    if (selectedLesson) onStartLesson?.(selectedLesson.lesson_id);
    onNavigate("learn");
  };
  const selectConcept = (concept: Concept) => {
    onSelect(concept);
    if (typeof window.matchMedia === "function" && window.matchMedia("(max-width: 760px)").matches) {
      requestAnimationFrame(() => document.querySelector(".concept-detail")?.scrollIntoView({ behavior: "smooth", block: "start" }));
    }
  };
  return (
    <div className="page map-page">
      <section className="page-heading"><div><div className="eyebrow">Course intelligence</div><h1>Your course, as a learning path</h1><p>Prerequisites control what unlocks. Every node points to exact course evidence.</p></div><div className="heading-stat"><small>Concept evidence</small><strong>{citedConcepts}/{demo.concepts.length}</strong><span>{demo.sources.length} exact source regions</span></div></section>
      <div className="map-layout">
        <section className="map-canvas" aria-label="Course concept graph">
          <div className="map-legend"><span><i className="mastered" /> mastered</span><span><i className="learning" /> learning</span><span><i className="ready" /> ready</span><span>→ prerequisite</span></div>
          <svg className="edges" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
            {demo.concepts.flatMap((concept) => concept.prerequisite_ids.map((prerequisite) => {
              const from = byId.get(prerequisite);
              if (!from) return null;
              return <line key={`${prerequisite}-${concept.concept_id}`} x1={from.x} y1={from.y} x2={concept.x} y2={concept.y} />;
            }))}
          </svg>
          {demo.concepts.map((concept) => (
            <button key={concept.concept_id} style={{ left: `${concept.x}%`, top: `${concept.y}%` }} className={`concept-node ${concept.state} ${selected?.concept_id === concept.concept_id ? "selected" : ""}`} onClick={() => selectConcept(concept)} aria-pressed={selected?.concept_id === concept.concept_id}>
              <span className="node-ring" style={{ "--mastery": `${concept.mastery * 360}deg` } as React.CSSProperties}><i>{Math.round(concept.mastery * 100)}</i></span>
              <strong>{concept.title}</strong><small>{concept.source_span_ids.length} sources</small>
            </button>
          ))}
        </section>
        <aside className="concept-detail">
          {selected ? <>
            <div className="detail-state">{selected.state}<span>{Math.round(selected.mastery * 100)}% evidence</span></div>
            <h2>{selected.title}</h2><p>{selected.description}</p>
            <div className="detail-section"><small>Observable objective</small><strong>Distinguish direction from change in speed across three representations.</strong></div>
            <div className="detail-section"><small>Prerequisites</small>{selected.prerequisite_ids.length ? selected.prerequisite_ids.map((id) => <span className="tag" key={id}>{byId.get(id)?.title}</span>) : <span className="muted">No hard prerequisite</span>}</div>
            <div className="detail-section"><small>Course evidence</small>{selected.source_span_ids.map((id) => { const source = demo.sources.find((entry) => entry.span_id === id); return source ? <button className="compact-source" key={id} onClick={() => onOpenSource(source)}><Icon name="source" size={16} /><span>{source.document_title}<small>{source.locator}</small></span>↗</button> : null; })}</div>
            {selectedLesson && <div className="detail-section"><small>Released lesson</small><strong>{selectedLesson.title}</strong><span className="tag">{selectedLesson.proof_card.checks.filter((check) => check.status === "pass").length}/{selectedLesson.proof_card.checks.length} checks · {selectedLesson.duration_min} min</span></div>}
            <button className="button primary full" onClick={startLesson} disabled={!selectedLesson}>{selectedLesson ? "Start verified lesson" : "No released lesson yet"} <Icon name="arrow" size={17} /></button>
          </> : <p>Select a concept to inspect its evidence.</p>}
        </aside>
      </div>
    </div>
  );
}

const checkTitles: Record<string, string> = {
  schema: "Learning-object contract",
  source_support: "Exact source support",
  executable_correctness: "Executable physics",
  adversarial_solve: "Adversarial solve",
  hint_leakage: "Progressive-help leakage",
  accessibility: "Inclusive interaction",
  sandbox: "Constrained browser runtime"
};

export function BuildView({ demo, lesson, onSelectLesson, proofValid, onOpenProof }: { demo: DemoPayload; lesson?: LessonRelease; onSelectLesson?: (lessonId: string) => void; proofValid: boolean | null; onOpenProof: () => void }) {
  const [activeRejection, setActiveRejection] = useState(0);
  const activeLesson = lesson ?? resolveLesson(demo, null);
  const card = activeLesson.proof_card;
  const lessons = demo.lessons ?? [];
  const passedChecks = card.checks.filter((check) => check.status === "pass").length;
  const allChecksPassed = passedChecks === card.checks.length;
  const published = allChecksPassed && proofValid === true;
  const executableSummary = card.checks.find((check) => check.name === "executable_correctness")?.summary;
  const executableCases = executableSummary?.match(/[\d,]+/)?.[0] ?? "Bound suite";
  const totalChecks = lessons.reduce((sum, entry) => sum + entry.proof_card.checks.length, 0);
  const totalPassed = lessons.reduce(
    (sum, entry) => sum + entry.proof_card.checks.filter((check) => check.status === "pass").length,
    0
  );
  const pipeline = [
    {
      title: "Sources bound",
      detail: `${card.source_bindings.length} content-addressed regions`,
      kind: "source",
      status: card.source_bindings.length > 0 ? "pass" : "fail"
    },
    ...card.checks.map((check) => ({
      title: checkTitles[check.name] ?? check.name.replaceAll("_", " "),
      detail: check.summary,
      kind: "local",
      status: check.status
    })),
    {
      title: "ProofCard attestation",
      detail: proofValid === true ? "Ed25519 signature matches the exact release object" : proofValid === null ? "Release signature verification in progress" : "Release signature could not be verified",
      kind: "proof",
      status: proofValid === true ? "pass" : proofValid === null ? "indeterminate" : "fail"
    }
  ];
  const moveRejectionTab = (event: React.KeyboardEvent<HTMLButtonElement>, index: number) => {
    if (!["ArrowRight", "ArrowLeft", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const delta = event.key === "ArrowRight" ? 1 : -1;
    const nextIndex = event.key === "Home" ? 0 : event.key === "End" ? demo.rejections.length - 1 : (index + delta + demo.rejections.length) % demo.rejections.length;
    setActiveRejection(nextIndex);
    event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[nextIndex]?.focus();
  };
  return (
    <div className="page build-page">
      <section className="page-heading"><div><div className="eyebrow">Verified generation pipeline</div><h1>Every lesson earns the right to teach</h1><p>The builder proposes. Independent checks decide whether the exact learning object can reach a learner.</p></div><button className="button primary" onClick={onOpenProof}><Icon name="shield" size={18} /> Open ProofCard</button></section>
      {lessons.length > 1 && (
        <section className="released-strip" aria-label="Released learning objects">
          <div className="released-strip-head"><strong>Released learning objects</strong><span>{totalPassed}/{totalChecks} checks passed across {lessons.length} lessons</span></div>
          <div className="released-list" role="tablist" aria-label="Select a released lesson">
            {lessons.map((entry) => {
              const active = entry.lesson_id === activeLesson.lesson_id;
              const entryPassed = entry.proof_card.checks.filter((check) => check.status === "pass").length;
              const entryPublished = entryPassed === entry.proof_card.checks.length && proofValid === true;
              return (
                <button key={entry.lesson_id} role="tab" aria-selected={active} tabIndex={active ? 0 : -1} className={`released-item ${active ? "active" : ""}`} onClick={() => onSelectLesson?.(entry.lesson_id)}>
                  <span className={`released-dot ${entryPublished ? "published" : "blocked"}`} />
                  <div><strong>{entry.title}</strong><small>{entry.proof_card.proof_id}</small></div>
                  <code>{entry.proof_card.object_hash.slice(7, 19)}…</code>
                  <b>{entryPassed}/{entry.proof_card.checks.length}</b>
                </button>
              );
            })}
          </div>
        </section>
      )}
      <div className="build-grid">
        <section className="pipeline-card">
          <div className="section-title"><div><h2>{published ? "Published learning object" : "Candidate publication status"}</h2><p>{published ? `Released after every required check and attestation passed · ${activeLesson.title}` : "Delivery remains blocked until every row passes"}</p></div><span className={`accepted-badge ${published ? "" : "blocked"}`}>{proofValid === null ? "verifying" : published ? "published" : "blocked"}</span></div>
          <div className="pipeline">
            {pipeline.map(({ title, detail, kind, status }) => (
              <div className={`pipeline-step ${status}`} key={title}>
                <div className={`step-icon ${kind}`}><Icon name={kind === "source" ? "source" : kind === "proof" ? "shield" : "check"} size={17} /></div>
                <div><strong>{title}</strong><small>{detail}</small></div><span>{status}</span>
              </div>
            ))}
          </div>
          <div className="pipeline-footer"><div><span>Object hash</span><code>{card.object_hash.slice(0, 28)}…</code></div><div><span>Physics scenarios</span><strong>{executableCases}</strong></div><div><span>Policy checks</span><strong>{passedChecks}/{card.checks.length}</strong></div></div>
        </section>

        <section className="rejection-card">
          <div className="section-title"><div><div className="eyebrow rejection">Safety intercepts</div><h2>What learners never saw</h2><p>Blocking evidence remains inspectable; unsafe content never becomes practice.</p></div><span className="rejected-count">{demo.rejections.length} blocked</span></div>
          <div className="rejection-tabs" role="tablist" aria-label="Publication blocks">{demo.rejections.map((item, index) => <button id={`rejection-tab-${index}`} role="tab" aria-selected={activeRejection === index} aria-controls="rejection-panel" tabIndex={activeRejection === index ? 0 : -1} className={activeRejection === index ? "active" : ""} onClick={() => setActiveRejection(index)} onKeyDown={(event) => moveRejectionTab(event, index)} key={item.candidate_id}>{item.code === "second_defensible_answer" ? "Ambiguity blocked" : item.stage === "hint_leakage" ? "Answer leak blocked" : "Publication blocked"}</button>)}</div>
          {demo.rejections[activeRejection] && <div id="rejection-panel" role="tabpanel" aria-labelledby={`rejection-tab-${activeRejection}`} className="rejection-detail">
            <div className="failure-mark">×</div>
            <div className="failure-stage"><small>Failed stage</small><strong>{demo.rejections[activeRejection].stage.replaceAll("_", " ")}</strong><code>{demo.rejections[activeRejection].code}</code></div>
            <blockquote>“{demo.rejections[activeRejection].summary}”</blockquote>
            <div className="rejection-evidence">
              <small>Safe candidate excerpt</small>
              <p>{demo.rejections[activeRejection].public_excerpt}</p>
              <span>{demo.rejections[activeRejection].redaction_reason}</span>
              <span>Manifest: {demo.rejections[activeRejection].manifest_scope.replaceAll("_", " ")}</span>
              <span>Counterexample: {demo.rejections[activeRejection].counterexample_summary}</span>
              <code>candidate {demo.rejections[activeRejection].candidate_hash.slice(0, 28)}…</code>
              <code>evidence {demo.rejections[activeRejection].evidence_hash.slice(0, 28)}…</code>
              <code>{demo.rejections[activeRejection].blocking_check.verifier_id} · {demo.rejections[activeRejection].counterexample_id}</code>
              <ul>{demo.rejections[activeRejection].evidence_refs.map((reference) => <li key={reference}>{reference}</li>)}</ul>
            </div>
            <div className="solver-split"><div><small>Proposed claim</small><strong>One unambiguous answer</strong><span>structured proposal</span></div><div className="disagree">≠</div><div><small>Adversarial evidence</small><strong>{activeRejection === 0 ? "Alternate found" : "Answer exposed"}</strong><span>blocking evidence</span></div></div>
            <div className="rebuild-arrow"><span>blocking signal</span><i>→</i><span>rebuilt object</span><i>→</i><span>full verification</span></div>
          </div>}
        </section>
      </div>
    </div>
  );
}

function TraceView({ demo, sessionId, online, proofValid, attempt, onOpenProof, onOpenSource, onChallengeOutcome, onModalChange }: { demo: DemoPayload; sessionId: string; online: boolean; proofValid: boolean | null; attempt: AttemptResult | null; onOpenProof: () => void; onOpenSource: (source: SourceSpan) => void; onChallengeOutcome: (outcome: ChallengeResult) => Promise<void>; onModalChange?: (open: boolean) => void }) {
  const [challengeOpen, setChallengeOpen] = useState(false);
  const selectedDecision = attempt?.decision_card.alternatives.find((candidate) => candidate.activity_id === attempt.decision_card.selected_activity_id);
  const predictedSuccess = selectedDecision?.predicted_success ?? demo.next_activity.target_p_correct;
  const passedChecks = demo.proof_card.checks.filter((check) => check.status === "pass").length;
  const requiredChecks = demo.proof_card.checks.length;
  const primarySource = demo.sources[0];
  const assessmentClaim = demo.assessment_claims.find((claim) => claim.claim_id === "claim_exam_frequency");
  const eligibleCount = attempt?.decision_card.alternatives.filter((candidate) => candidate.eligible).length;
  useEffect(() => {
    onModalChange?.(challengeOpen);
    return () => onModalChange?.(false);
  }, [challengeOpen, onModalChange]);
  const trace = [
    { type: "source", title: "Course source", detail: primarySource?.document_title ?? "Course evidence unavailable", meta: `${demo.sources.length} exact regions · content-addressed`, action: primarySource ? () => onOpenSource(primarySource) : undefined },
    { type: assessmentClaim?.status === "withdrawn" ? "rejected" : "artifact", title: "Assessment signal", detail: assessmentClaim?.text ?? "No assessment estimate", meta: assessmentClaim ? `${assessmentClaim.status === "withdrawn" ? "withdrawn" : "reviewable"} · planning weight ${assessmentClaim.planning_weight.toFixed(2)} · plan revision ${demo.plan_revision}` : "not used", action: undefined },
    { type: "artifact", title: "Objective planned", detail: "Reason about velocity × acceleration signs", meta: "Course-grounded objective · declared release fixture", action: undefined },
    { type: "artifact", title: "Interactive representation", detail: "Motion + graph + sign table", meta: "Executable model · synchronized representations", action: undefined },
    { type: "verified", title: "Verification accepted", detail: `${passedChecks} of ${requiredChecks} policy checks passed`, meta: `${proofValid === null ? "attestation verification pending" : proofValid ? "Ed25519 signature valid" : "release attestation unavailable"} · exact object hash`, action: onOpenProof },
    { type: "attempt", title: attempt ? "Current learner evidence" : "Prior learner evidence", detail: attempt?.misconception_id ? "Negative acceleration interpreted as slowing" : "Direction and speed-change misconception pattern", meta: attempt ? `${attempt.label.replaceAll("_", " ")} · signed decision follows` : "course activity history", action: undefined },
    { type: "decision", title: "Next action selected", detail: activityTitle(attempt?.decision_card.selected_activity_id ?? demo.next_activity.activity_id), meta: `Transparent selection policy · predicted success ${predictedSuccess.toFixed(2)}`, action: undefined }
  ];
  return (
    <>
    <div className="page trace-page" inert={challengeOpen ? true : undefined} aria-hidden={challengeOpen || undefined}>
      <section className="page-heading"><div><div className="eyebrow">Adaptive decision trace</div><h1>See exactly why this comes next</h1><p>From course evidence to the next activity, every consequential decision is visible and challengeable.</p></div><button className="button challenge" onClick={() => setChallengeOpen(true)} disabled={!online}>⚑ {online ? "Challenge assessment claim" : "Connect to challenge"}</button></section>
      <div className="trace-layout">
        <section className="trace-card">
          <div className="trace-header"><div><span className="trace-session">Active session</span><strong>Velocity × acceleration signs</strong></div><div><small>Policy</small><code>adaptive mastery</code></div></div>
          <div className="trace-list">
            {trace.map((step, index) => <div className={`trace-step ${step.type}`} key={step.title}>
              <div className="trace-marker">{step.type === "verified" ? <Icon name="check" size={18} /> : index + 1}</div>
              <div><small>{step.title}</small><strong>{step.detail}</strong><span>{step.meta}</span></div>
              {step.action && <button onClick={step.action}>Inspect ↗</button>}
            </div>)}
          </div>
        </section>
        <aside className="trace-reason">
          {assessmentClaim && <div className={`claim-impact ${assessmentClaim.status}`} role="status"><strong>Assessment signal: {assessmentClaim.status === "withdrawn" ? "withdrawn" : "reviewable"}</strong><span>{assessmentClaim.status === "withdrawn" ? "Dependency diff applied: weight 0.18 → 0.00; next activity changed to graph transfer." : "Reviewable planning signal · challenge it at any time."}</span></div>}
          <div className="reason-score"><span>{Math.round(predictedSuccess * 100)}</span><i>%</i><div>predicted success<small>target: 60–80%</small></div></div>
          <h2>Why this now?</h2>
          <p>{attempt?.decision_card.learner_explanation ?? demo.next_activity.reason}</p>
          <dl><div><dt>Prerequisites</dt><dd><span className="pass-dot" /> ready</dd></div><div><dt>Misconception evidence</dt><dd>{attempt?.misconception_id ? "current productive error" : "course activity history"}</dd></div><div><dt>Eligible alternatives</dt><dd>{eligibleCount === undefined ? "available after an attempt" : `${eligibleCount} verified`}</dd></div><div><dt>Selection policy</dt><dd>transparent · deterministic</dd></div></dl>
          <div className="authority-note"><Icon name="shield" size={19} /><p><strong>Constrained decision policy</strong>Verification status and prerequisites constrain eligibility; the resulting session decision is separately signed.</p></div>
        </aside>
      </div>
    </div>
    {challengeOpen && <ChallengeDialog sessionId={sessionId} targetId="claim_exam_frequency" onOutcome={onChallengeOutcome} onClose={() => setChallengeOpen(false)} />}
    </>
  );
}

export function InstructorView({ demo, online, onOpenSource, onNavigate }: { demo: DemoPayload; online: boolean; onOpenSource: (source: SourceSpan) => void; onNavigate: (view: View) => void }) {
  const [audit, setAudit] = useState<EducatorAudit | null>(null);
  const [auditError, setAuditError] = useState<string | null>(null);
  const conceptTitle = (id: string) => demo.concepts.find((concept) => concept.concept_id === id)?.title ?? id.replaceAll("_", " ");
  const withdrawnCount = demo.assessment_claims.filter((claim) => claim.status === "withdrawn").length;
  const licensedSources = demo.sources.filter((source) => source.license !== null).length;

  useEffect(() => {
    let cancelled = false;
    api.educatorAudit()
      .then((result) => { if (!cancelled) setAudit(result); })
      .catch((reason: unknown) => { if (!cancelled) setAuditError(errorMessage(reason, "The course audit is unavailable right now.")); });
    return () => { cancelled = true; };
  }, []);

  return (
    <div className="page instructor-page">
      <section className="page-heading">
        <div>
          <div className="eyebrow">Course operations</div>
          <h1>Review what shapes your learners’ paths</h1>
          <p>Bind approved sources, release only verified activities, review challenges, and see withdrawals before the next learner receives the plan.</p>
        </div>
        <div className="heading-stat"><small>Plan revision</small><strong>{demo.plan_revision}</strong><span>{withdrawnCount} withdrawn claim{withdrawnCount === 1 ? "" : "s"} this session</span></div>
      </section>

      <div className="instructor-grid">
        <section className="rail-card queue-card" aria-labelledby="queue-title">
          <div className="rail-title"><Icon name="audit" size={18} /><strong id="queue-title">Challenge review queue</strong><span>{demo.assessment_claims.length}</span></div>
          {demo.assessment_claims.map((claim) => {
            const claimSource = demo.sources.find((source) => source.span_id === claim.source_span_ids[0]);
            return (
              <div className={`queue-item ${claim.status}`} key={claim.claim_id}>
                <div className="queue-status">{claim.status === "withdrawn" ? "withdrawn" : "reviewable"}</div>
                <p>{claim.text}</p>
                <small>planning weight {claim.planning_weight.toFixed(2)} · {claim.status === "withdrawn" ? "removed from every future plan" : "counts toward planning until challenged"}</small>
                <div className="queue-actions">
                  {claimSource && <button className="text-action" onClick={() => onOpenSource(claimSource)}>Cited source ↗</button>}
                  <button className="text-action" onClick={() => onNavigate("trace")}>Evidence trace ↗</button>
                </div>
              </div>
            );
          })}
          {audit && audit.withdrawn_object_ids.length > 0 && (
            <small className="queue-note">Withdrawn objects propagated to planning: {audit.withdrawn_object_ids.join(", ")}</small>
          )}
          <div className="authority-note"><Icon name="shield" size={19} /><p><strong>Read-only authority</strong>Instructor analytics never publish or withdraw content; only verifier evidence can do that.</p></div>
        </section>

        <div className="instructor-side">
          <section className="rail-card" aria-labelledby="coverage-title">
            <div className="rail-title"><Icon name="map" size={18} /><strong id="coverage-title">Coverage & bottlenecks</strong></div>
            {auditError && <p role="status">{online ? auditError : "Connect to load the live course audit."}</p>}
            {audit && (
              <dl className="instructor-facts">
                <div><dt>Objectives without a released activity</dt><dd>{audit.uncovered_objective_ids.length ? audit.uncovered_objective_ids.map(conceptTitle).join(", ") : "none"}</dd></div>
                <div><dt>Prerequisite bottlenecks</dt><dd>{audit.prerequisite_bottleneck_ids.map(conceptTitle).join(", ") || "none"}</dd></div>
                <div><dt>Assessment concentration</dt><dd>{Object.entries(audit.assessment_concentration).map(([id, count]) => `${conceptTitle(id)} (${count})`).join(", ") || "none"}</dd></div>
              </dl>
            )}
          </section>

          <section className="rail-card" aria-labelledby="health-title">
            <div className="rail-title"><Icon name="source" size={18} /><strong id="health-title">Source health</strong><span>{demo.sources.length}</span></div>
            <dl className="instructor-facts">
              <div><dt>Content-addressed regions</dt><dd>{demo.sources.length} bound · {licensedSources} with explicit license metadata</dd></div>
              {audit && <div><dt>Inaccessible or stale sources</dt><dd>{audit.inaccessible_source_ids.length + audit.stale_or_unlicensed_source_ids.length === 0 ? "none" : [...audit.inaccessible_source_ids, ...audit.stale_or_unlicensed_source_ids].join(", ")}</dd></div>}
              {audit && audit.impact_preview.changed_source_ids.length > 0 && (
                <div><dt>If {audit.impact_preview.changed_source_ids.join(", ")} changes</dt><dd>re-verify {audit.impact_preview.reverify_ids.join(", ")}</dd></div>
              )}
            </dl>
            <div className="instructor-sources">
              {demo.sources.map((source) => (
                <button key={source.span_id} className="compact-source" onClick={() => onOpenSource(source)}>
                  <Icon name="source" size={16} />
                  <span>{source.document_title}<small>{source.license ?? "Course-owned synthetic material (CC0)"}</small></span>↗
                </button>
              ))}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}

export function ProofDrawer({ card, valid, onClose }: { card: ProofCard; valid: boolean | null; onClose: () => void }) {
  const dialogRef = useDialogFocus<HTMLElement>(onClose);
  const passedChecks = card.checks.filter((check) => check.status === "pass").length;
  return (
    <div className="drawer-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <aside ref={dialogRef} className="drawer proof-drawer" role="dialog" aria-modal="true" aria-labelledby="proof-title" tabIndex={-1}>
        <button className="drawer-close" onClick={onClose} aria-label="Close ProofCard">×</button>
        <div className="proof-hero"><div className="proof-seal"><Icon name="shield" size={28} /></div><div><div className="eyebrow">ChalkTrace ProofCard</div><h2 id="proof-title">{valid ? "Exact learning object verified" : "Inspect this learning object’s evidence"}</h2><p>This receipt binds sources and checks to the bytes the learner received.</p></div></div>
        <div className={`signature-status ${valid === null ? "pending" : valid ? "valid" : "invalid"}`}><Icon name={valid ? "check" : "shield"} size={19} /><div><strong>{valid === null ? "Checking release attestation…" : valid ? "Ed25519 attestation valid" : "Release attestation could not be verified"}</strong><small>{card.attestation?.key_id ?? "No release signature is attached"}</small></div></div>
        <section className="proof-section"><div className="proof-section-title"><span>Required evidence</span><b>{passedChecks}/{card.checks.length} passed</b></div>{card.checks.map((check) => <div className={`proof-check ${check.status}`} key={check.name}><span>{check.status === "pass" ? <Icon name="check" size={15} /> : "!"}</span><div><strong>{check.name.replaceAll("_", " ")}</strong><small>{check.summary}</small></div><code>{check.code}</code></div>)}</section>
        <section className="proof-section proof-models"><div className="proof-section-title"><span>Build provenance</span></div>{card.model_ids.length > 0 ? card.model_ids.map((model) => <div key={model}><Icon name="spark" size={16} /><strong>{model}</strong><span>provider-identified proposal · independent verification required</span></div>) : <div><Icon name="shield" size={16} /><strong>Declared release fixture</strong><span>deterministic, content-addressed judge object</span></div>}</section>
        <section className="proof-section hash-section"><div><span>Object hash</span><code>{card.object_hash}</code></div><div><span>Verification policy</span><code>{card.verification_policy}</code></div><div><span>Created</span><code>{new Date(card.created_at).toLocaleString()}</code></div></section>
        <p className="proof-boundary"><Icon name="shield" size={17} />Public evidence excludes answer keys, private rationales, course text beyond cited excerpts, and hidden model reasoning.</p>
      </aside>
    </div>
  );
}

export function SourceDrawer({ source, onClose }: { source: SourceSpan; onClose: () => void }) {
  const dialogRef = useDialogFocus<HTMLElement>(onClose);
  return (
    <div className="drawer-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <aside ref={dialogRef} className="drawer source-drawer" role="dialog" aria-modal="true" aria-labelledby="source-title" tabIndex={-1}>
        <button className="drawer-close" onClick={onClose} aria-label="Close source">×</button>
        <div className="eyebrow">Immutable source span</div><h2 id="source-title">{source.document_title}</h2><p className="locator"><Icon name="source" size={17} />{source.locator}</p>
        <div className="document-preview"><div className="preview-toolbar"><span>{source.media_type}</span><strong>{Math.round(source.confidence * 100)}% extraction confidence</strong></div>{source.preview_url && <img className="document-image" src={source.preview_url} alt="Handwritten velocity and acceleration sign table" />}<blockquote><small>Extracted evidence</small>{source.text}</blockquote></div>
        <dl className="source-metadata"><div><dt>Span ID</dt><dd><code>{source.span_id}</code></dd></div><div><dt>Content hash</dt><dd><code>{source.content_hash.slice(0, 34)}…</code></dd></div><div><dt>Authority</dt><dd>Course-owned evidence</dd></div><div><dt>License</dt><dd>{source.license ?? "Synthetic course material · CC0-1.0"}</dd></div>{source.attribution_url && <div><dt>Attribution</dt><dd><a href={source.attribution_url} target="_blank" rel="noreferrer">{new URL(source.attribution_url).hostname}</a></dd></div>}</dl>
      </aside>
    </div>
  );
}

function ChallengeDialog({ sessionId, targetId, onOutcome, onClose }: { sessionId: string; targetId: string; onOutcome: (outcome: ChallengeResult) => Promise<void>; onClose: () => void }) {
  const [reason, setReason] = useState(targetId === "claim_exam_frequency" ? "The cited quiz does not establish how often this appears on the exam." : "Please try to find a defensible alternate answer or unsupported assumption.");
  const [result, setResult] = useState<ChallengeResult | null>(null);
  const [pendingOutcome, setPendingOutcome] = useState<ChallengeResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const dialogRef = useDialogFocus<HTMLElement>(onClose);
  const run = async () => {
    setBusy(true);
    setError(null);
    try {
      const outcome = pendingOutcome ?? await api.challenge(sessionId, targetId, reason.trim());
      setPendingOutcome(outcome);
      try {
        await onOutcome(outcome);
        setResult(outcome);
        setPendingOutcome(null);
      } catch (refreshFailure) {
        setError(errorMessage(refreshFailure, "The challenge was recorded, but cache revocation and the refreshed projection were not both confirmed. Retry the local update."));
      }
    } catch (failure) {
      setError(errorMessage(failure, "The challenge did not complete. The original object remains unchanged; please try again."));
    } finally {
      setBusy(false);
    }
  };
  return createPortal(
    <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section ref={dialogRef} className="challenge-modal" role="dialog" aria-modal="true" aria-labelledby="challenge-title" tabIndex={-1}>
        <button className="drawer-close" onClick={onClose} aria-label="Close challenge">×</button>
        {!result ? <>
          <div className="challenge-symbol">⚑</div><div className="eyebrow">Challenge protocol</div><h2 id="challenge-title">Make ChalkTrace try to disprove itself</h2><p>ChalkTrace freezes the exact object and reruns the checks responsible for this claim. If support fails, every dependent learning decision is rebuilt automatically.</p>
          <label htmlFor="challenge-reason">What should we challenge?</label><textarea id="challenge-reason" value={reason} onChange={(event) => { setReason(event.target.value); setError(null); }} minLength={8} maxLength={1000} />
          <div className="challenge-checks"><span><Icon name="check" size={14} /> Source entailment</span><span><Icon name="check" size={14} /> {targetId === "claim_exam_frequency" ? "Assessment inventory" : "Executable cases"}</span><span><Icon name="shield" size={14} /> Independent verification</span></div>
          {error && <div className="action-error" role="alert"><strong>{pendingOutcome ? "Challenge recorded; local update pending." : "Challenge not completed."}</strong><span>{error}</span></div>}
          <button className="button primary full" disabled={reason.trim().length < 8 || busy} onClick={run}>{busy ? "Falsification in progress…" : pendingOutcome ? "Retry local update" : "Run challenge"} <Icon name="arrow" size={17} /></button>
        </> : <div className={`challenge-result ${result.status}`}>
          <div className="result-symbol">{result.status === "withdrawn" ? "!" : result.status === "escalated" ? "?" : "✓"}</div><div className="eyebrow">Outcome · {result.status}</div><h2 id="challenge-title">{result.headline}</h2><p>{result.explanation}</p>
          <div className="result-checks">{result.checks_run.map((check) => <span key={check}><Icon name="check" size={14} />{check.replaceAll("_", " ")}</span>)}<span><Icon name="shield" size={14} />{result.model_used ? "Independent critic + verification" : "Independent verification"}</span></div>
          <div className="challenge-evidence" aria-label="Challenge verifier evidence">{result.check_results.map((check) => <div className={`proof-check ${check.status}`} key={check.name}><span>{check.status === "pass" ? <Icon name="check" size={14} /> : "!"}</span><div><strong>{check.name.replaceAll("_", " ")}</strong><small>{check.summary}</small></div><code>{check.code}</code></div>)}</div>
          {result.cache_revoked && <div className="revocation"><Icon name="shield" size={18} /><span><strong>Withdrawal persisted · plan revision {result.state_version}</strong>Browser cache revocation completed and the revised learning path was loaded for this session.</span></div>}
          {result.dependency_changes.length > 0 && <div className="result-checks">{result.dependency_changes.map((change) => <span key={change}><Icon name="arrow" size={14} />{change}</span>)}</div>}
          <small>Frozen object {result.frozen_object_hash.slice(0, 24)}… · challenge reason {result.reason_digest.slice(0, 24)}…</small>
          {error && <div className="action-error" role="alert"><strong>Refresh incomplete.</strong><span>{error}</span></div>}
          <button className="button primary full" onClick={onClose}>Return to evidence</button>
        </div>}
      </section>
    </div>,
    document.body
  );
}

export default App;
