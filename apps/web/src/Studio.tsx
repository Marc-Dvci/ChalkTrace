import { useEffect, useMemo, useState } from "react";
import type { FormEvent } from "react";
import { api } from "./api";
import type {
  AuthContext,
  CourseChallenge,
  CourseDraft,
  CourseSourceDocument,
  CourseSummary,
  PublishedCourseLesson
} from "./types";

function message(reason: unknown, fallback: string) {
  return reason instanceof Error && reason.message ? reason.message : fallback;
}

function shortHash(value: string) {
  return value.length > 28 ? `${value.slice(0, 28)}…` : value;
}

interface CourseData {
  sources: CourseSourceDocument[];
  drafts: CourseDraft[];
  lessons: PublishedCourseLesson[];
  challenges: CourseChallenge[];
}

const EMPTY_COURSE: CourseData = { sources: [], drafts: [], lessons: [], challenges: [] };

export function CourseStudio() {
  const [auth, setAuth] = useState<AuthContext | null>(null);
  const [authChecked, setAuthChecked] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [joining, setJoining] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [organizationName, setOrganizationName] = useState("");
  const [invitationCode, setInvitationCode] = useState("");
  const [courses, setCourses] = useState<CourseSummary[]>([]);
  const [selectedCourseId, setSelectedCourseId] = useState<string | null>(null);
  const [courseData, setCourseData] = useState<CourseData>(EMPTY_COURSE);
  const [courseTitle, setCourseTitle] = useState("");
  const [courseDescription, setCourseDescription] = useState("");
  const [reviewChoices, setReviewChoices] = useState<Record<string, string>>({});
  const [reviewNotes, setReviewNotes] = useState<Record<string, string>>({});
  const [resolutions, setResolutions] = useState<Record<string, string>>({});
  const [verification, setVerification] = useState<Record<string, boolean>>({});
  const [invitation, setInvitation] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const selectedCourse = useMemo(
    () => courses.find((course) => course.course_id === selectedCourseId) ?? null,
    [courses, selectedCourseId]
  );
  const canEdit = selectedCourse?.role === "owner" || selectedCourse?.role === "educator";
  const canPublish = selectedCourse?.role === "owner";

  useEffect(() => {
    let active = true;
    api.authMe()
      .then((context) => { if (active) setAuth(context); })
      .catch(() => { if (active) setAuth(null); })
      .finally(() => { if (active) setAuthChecked(true); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!auth) {
      setCourses([]);
      setSelectedCourseId(null);
      setCourseData(EMPTY_COURSE);
      return;
    }
    let active = true;
    api.courses()
      .then((items) => {
        if (!active) return;
        setCourses(items);
        setSelectedCourseId((current) => current && items.some((item) => item.course_id === current)
          ? current
          : items[0]?.course_id ?? null);
      })
      .catch((reason: unknown) => { if (active) setError(message(reason, "Courses could not be loaded.")); });
    return () => { active = false; };
  }, [auth]);

  useEffect(() => {
    if (!selectedCourseId || !selectedCourse) {
      setCourseData(EMPTY_COURSE);
      return;
    }
    let active = true;
    const request = selectedCourse.role === "learner"
      ? api.courseLessons(selectedCourseId).then((lessons) => ({
          sources: [], drafts: [], lessons, challenges: []
        }))
      : Promise.all([
          api.courseSources(selectedCourseId),
          api.courseDrafts(selectedCourseId),
          api.courseLessons(selectedCourseId),
          api.courseChallenges(selectedCourseId)
        ]).then(([sources, drafts, lessons, challenges]) => ({
          sources, drafts, lessons, challenges
        }));
    request
      .then((results) => {
        if (!active) return;
        setCourseData(results);
      })
      .catch((reason: unknown) => { if (active) setError(message(reason, "Course data could not be loaded.")); });
    return () => { active = false; };
  }, [selectedCourseId, selectedCourse]);

  async function refreshCourses(preferredId?: string) {
    const items = await api.courses();
    setCourses(items);
    setSelectedCourseId(preferredId ?? selectedCourseId ?? items[0]?.course_id ?? null);
  }

  async function refreshCourse() {
    if (!selectedCourseId || !selectedCourse) return;
    const data = selectedCourse.role === "learner"
      ? await api.courseLessons(selectedCourseId).then((lessons) => ({
          sources: [], drafts: [], lessons, challenges: []
        }))
      : await Promise.all([
          api.courseSources(selectedCourseId),
          api.courseDrafts(selectedCourseId),
          api.courseLessons(selectedCourseId),
          api.courseChallenges(selectedCourseId)
        ]).then(([sources, drafts, lessons, challenges]) => ({
          sources, drafts, lessons, challenges
        }));
    setCourseData(data);
    await refreshCourses(selectedCourseId);
  }

  async function run(label: string, action: () => Promise<void>) {
    setBusy(label);
    setError(null);
    setNotice(null);
    try {
      await action();
    } catch (reason: unknown) {
      setError(message(reason, "The operation could not be completed."));
    } finally {
      setBusy(null);
    }
  }

  function submitAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run("auth", async () => {
      const context = authMode === "login"
        ? await api.login(email, password)
        : await api.register({
            display_name: displayName,
            email,
            password,
            ...(joining ? { invitation_code: invitationCode } : { organization_name: organizationName })
          });
      setAuth(context);
      setPassword("");
      setNotice(`Signed in to ${context.organization_name}.`);
    });
  }

  function createCourse(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void run("course", async () => {
      const course = await api.createCourse(courseTitle, courseDescription);
      setCourseTitle("");
      setCourseDescription("");
      await refreshCourses(course.course_id);
      setNotice("Course created. Import source material to begin.");
    });
  }

  function upload(file: File | undefined) {
    if (!file || !selectedCourseId) return;
    void run("upload", async () => {
      const result = await api.uploadCourseSource(selectedCourseId, file);
      await refreshCourse();
      setNotice(`${file.name} imported into ${result.span_count} content-addressed region${result.span_count === 1 ? "" : "s"}.`);
    });
  }

  function generate(mode: "template" | "openai") {
    if (!selectedCourseId) return;
    void run(`generate-${mode}`, async () => {
      await api.createCourseDraft(selectedCourseId, mode);
      await refreshCourse();
      setNotice(mode === "openai" ? "OpenAI draft created and independently checked." : "Deterministic draft created and checked.");
    });
  }

  function review(draft: CourseDraft) {
    if (!selectedCourseId) return;
    const choiceId = reviewChoices[draft.draft_id];
    const notes = reviewNotes[draft.draft_id]?.trim();
    if (!choiceId || !notes) {
      setError("Select your independently verified answer and add review notes.");
      return;
    }
    void run(`review-${draft.draft_id}`, async () => {
      await api.reviewCourseDraft(selectedCourseId, draft.draft_id, choiceId, notes);
      await refreshCourse();
      setNotice("Educator review accepted; all publication-policy checks now pass.");
    });
  }

  function publish(draft: CourseDraft) {
    if (!selectedCourseId) return;
    void run(`publish-${draft.draft_id}`, async () => {
      await api.publishCourseDraft(selectedCourseId, draft.draft_id);
      await refreshCourse();
      setNotice("The exact reviewed candidate is now published with a signed proof card.");
    });
  }

  function verify(lesson: PublishedCourseLesson) {
    if (!selectedCourseId) return;
    void run(`verify-${lesson.published_lesson_id}`, async () => {
      const result = await api.verifyCourseLesson(selectedCourseId, lesson.published_lesson_id);
      setVerification((current) => ({ ...current, [lesson.published_lesson_id]: result.valid }));
      setNotice(result.valid ? "Signature and exact-object checks are valid." : "Proof verification failed closed.");
    });
  }

  function resolve(challenge: CourseChallenge, outcome: "resolved" | "withdrawn" | "rejected") {
    if (!selectedCourseId) return;
    const resolution = resolutions[challenge.challenge_id]?.trim();
    if (!resolution) {
      setError("Add a resolution note before closing this challenge.");
      return;
    }
    void run(`challenge-${challenge.challenge_id}`, async () => {
      await api.resolveCourseChallenge(selectedCourseId, challenge.challenge_id, outcome, resolution);
      await refreshCourse();
      setNotice(outcome === "withdrawn" ? "The challenged lesson was withdrawn from delivery." : "Challenge decision recorded.");
    });
  }

  if (!authChecked) {
    return <div className="page studio-page"><p role="status">Loading the course studio…</p></div>;
  }

  if (!auth) {
    return (
      <div className="page studio-page">
        <section className="studio-auth" aria-labelledby="studio-auth-title">
          <div>
            <div className="eyebrow">Durable course operations</div>
            <h1 id="studio-auth-title">Turn course files into reviewed, verifiable lessons</h1>
            <p>Import PDF, Common Cartridge, Moodle, QTI, HTML, or text material. Drafts remain private until an educator solves them and the publication gate accepts every exact-object check.</p>
          </div>
          <form onSubmit={submitAuth}>
            <div className="studio-auth-tabs" role="tablist" aria-label="Account action">
              <button type="button" role="tab" aria-selected={authMode === "login"} onClick={() => setAuthMode("login")}>Sign in</button>
              <button type="button" role="tab" aria-selected={authMode === "register"} onClick={() => setAuthMode("register")}>Create account</button>
            </div>
            {authMode === "register" && <>
              <label>Display name<input required minLength={2} value={displayName} onChange={(event) => setDisplayName(event.target.value)} autoComplete="name" /></label>
              <label className="studio-checkbox"><input type="checkbox" checked={joining} onChange={(event) => setJoining(event.target.checked)} />I have an invitation code</label>
              {joining
                ? <label>Invitation code<input required minLength={12} value={invitationCode} onChange={(event) => setInvitationCode(event.target.value)} /></label>
                : <label>Organization name<input required minLength={2} value={organizationName} onChange={(event) => setOrganizationName(event.target.value)} autoComplete="organization" /></label>}
            </>}
            <label>Email<input required type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" /></label>
            <label>Password<input required minLength={authMode === "register" ? 12 : 1} type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={authMode === "login" ? "current-password" : "new-password"} /></label>
            <button className="button primary" disabled={busy === "auth"}>{busy === "auth" ? "Working…" : authMode === "login" ? "Sign in" : "Create secure account"}</button>
            {error && <p className="studio-error" role="alert">{error}</p>}
          </form>
        </section>
      </div>
    );
  }

  return (
    <div className="page studio-page">
      <section className="page-heading studio-heading">
        <div><div className="eyebrow">Course studio</div><h1>Import, review, and publish</h1><p>Every state change is durable. Answer keys stay server-side; only the signed public candidate reaches learners.</p></div>
        <div className="studio-account"><strong>{auth.display_name}</strong><span>{auth.organization_name} · {auth.role}</span><button className="text-action" onClick={() => void run("logout", async () => { await api.logout(); setAuth(null); })}>Sign out</button></div>
      </section>
      <div className="studio-status" aria-live="polite">{error && <p className="studio-error" role="alert">{error}</p>}{notice && <p className="studio-notice">{notice}</p>}</div>

      <div className="studio-layout">
        <aside className="studio-courses" aria-label="Courses">
          <h2>Courses</h2>
          <div className="studio-course-list">
            {courses.map((course) => <button key={course.course_id} className={course.course_id === selectedCourseId ? "active" : ""} onClick={() => { setSelectedCourseId(course.course_id); setInvitation(null); }}><strong>{course.title}</strong><span>{course.document_count ?? 0} sources · {course.published_count ?? 0} published</span></button>)}
            {courses.length === 0 && <p>No courses yet.</p>}
          </div>
          {auth.role !== "learner" && <form className="studio-create-course" onSubmit={createCourse}>
            <h3>New course</h3>
            <label>Title<input required minLength={3} value={courseTitle} onChange={(event) => setCourseTitle(event.target.value)} /></label>
            <label>Description<textarea value={courseDescription} onChange={(event) => setCourseDescription(event.target.value)} /></label>
            <button className="button" disabled={busy === "course"}>Create course</button>
          </form>}
        </aside>

        <div className="studio-workspace">
          {!selectedCourse && <section className="studio-empty"><h2>Create or join a course</h2><p>Your courses and their durable publication state will appear here.</p></section>}
          {selectedCourse && <>
            <section className="studio-course-header">
              <div><span>{selectedCourse.role}</span><h2>{selectedCourse.title}</h2><p>{selectedCourse.description || "No course description."}</p></div>
              {canPublish && <div className="studio-invite"><button className="button" onClick={() => void run("invite", async () => { const result = await api.createInvitation(selectedCourse.course_id, "educator"); setInvitation(result.code); })}>Invite educator</button>{invitation && <code aria-label="Invitation code">{invitation}</code>}</div>}
            </section>

            {canEdit && <section className="studio-panel" aria-labelledby="sources-title">
              <div className="studio-panel-heading"><div><h2 id="sources-title">1. Import course sources</h2><p>PDF · IMS Common Cartridge/Canvas · Moodle · ZIP · QTI/XML · HTML · Markdown/text</p></div><label className="button upload-button">{busy === "upload" ? "Importing…" : "Choose file"}<input type="file" accept=".pdf,.imscc,.mbz,.zip,.xml,.qti,.html,.htm,.md,.txt,.csv,.json,.yaml,.yml" disabled={busy === "upload"} onChange={(event) => { upload(event.target.files?.[0]); event.target.value = ""; }} /></label></div>
              <div className="studio-source-grid">{courseData.sources.map((source) => <article key={source.document_id}><strong>{source.filename}</strong><span>{source.spans.length} regions · {source.extracted_characters.toLocaleString()} characters</span><code>{shortHash(source.content_hash)}</code></article>)}{courseData.sources.length === 0 && <p>Import a source file to enable drafting.</p>}</div>
            </section>}

            {canEdit && <section className="studio-panel" aria-labelledby="drafts-title">
              <div className="studio-panel-heading"><div><h2 id="drafts-title">2. Draft and review</h2><p>Generation proposes; exact-source and policy checks decide whether review may proceed.</p></div><div className="studio-actions"><button className="button" disabled={!courseData.sources.length || busy !== null} onClick={() => generate("template")}>Draft locally</button><button className="button primary" disabled={!courseData.sources.length || busy !== null} onClick={() => generate("openai")}>Draft with OpenAI</button></div></div>
              <div className="studio-drafts">{courseData.drafts.map((draft) => <article className="studio-draft" key={draft.draft_id}>
                <div className="studio-draft-title"><div><span className={`studio-state ${draft.status}`}>{draft.status.replaceAll("_", " ")}</span><h3>{draft.candidate.title}</h3><p>{draft.candidate.objective}</p></div><code>{shortHash(draft.candidate_hash)}</code></div>
                <blockquote><small>Bound evidence</small>{draft.candidate.evidence_quotes.map((quote) => quote.quote).join(" ")}</blockquote>
                <fieldset disabled={draft.status !== "needs_review" && draft.status !== "blocked"}><legend>{draft.candidate.prompt}</legend>{draft.candidate.choices.map((choice) => <label key={choice.choice_id}><input type="radio" name={`review-${draft.draft_id}`} value={choice.choice_id} checked={reviewChoices[draft.draft_id] === choice.choice_id} onChange={() => setReviewChoices((current) => ({ ...current, [draft.draft_id]: choice.choice_id }))} />{choice.text}</label>)}</fieldset>
                <div className="studio-checks" aria-label="Publication checks">{draft.checks.map((check) => <span className={check.status} title={check.summary} key={check.name}>{check.status === "pass" ? "✓" : check.status === "fail" ? "×" : "…"} {check.name.replaceAll("_", " ")}</span>)}</div>
                {(draft.status === "needs_review" || draft.status === "blocked") && <div className="studio-review"><label>Review notes<textarea placeholder="Explain how you checked the answer and cited source." value={reviewNotes[draft.draft_id] ?? ""} onChange={(event) => setReviewNotes((current) => ({ ...current, [draft.draft_id]: event.target.value }))} /></label><button className="button" disabled={busy !== null} onClick={() => review(draft)}>Approve my review</button></div>}
                {draft.status === "approved" && canPublish && <button className="button primary" disabled={busy !== null} onClick={() => publish(draft)}>Publish exact reviewed version</button>}
                {draft.status === "approved" && !canPublish && <p className="studio-boundary">An organization owner must perform the final publication action.</p>}
              </article>)}{courseData.drafts.length === 0 && <p>No private drafts yet.</p>}</div>
            </section>}

            <section className="studio-panel" aria-labelledby="published-title">
              <div className="studio-panel-heading"><div><h2 id="published-title">3. Published lessons</h2><p>Only public candidates and signed proof cards are returned here.</p></div></div>
              <div className="studio-lessons">{courseData.lessons.map((lesson) => <article key={lesson.published_lesson_id}><div><span className="studio-state published">published</span><h3>{lesson.candidate.title}</h3><p>{lesson.candidate.prompt}</p></div><code>{shortHash(lesson.object_hash)}</code><button className="button" disabled={busy !== null} onClick={() => verify(lesson)}>{verification[lesson.published_lesson_id] === true ? "Proof valid ✓" : "Verify proof"}</button></article>)}{courseData.lessons.length === 0 && <p>No lessons have passed review and publication yet.</p>}</div>
            </section>

            {canEdit && <section className="studio-panel" aria-labelledby="challenges-title">
              <div className="studio-panel-heading"><div><h2 id="challenges-title">Challenge review</h2><p>Open challenges are durable and can withdraw a lesson from delivery.</p></div></div>
              <div className="studio-challenges">{courseData.challenges.map((challenge) => <article key={challenge.challenge_id}><div><span className={`studio-state ${challenge.status}`}>{challenge.status}</span><p>{challenge.reason_text}</p><code>{shortHash(challenge.reason_digest)}</code></div>{challenge.status === "open" && <div><label>Resolution<textarea value={resolutions[challenge.challenge_id] ?? ""} onChange={(event) => setResolutions((current) => ({ ...current, [challenge.challenge_id]: event.target.value }))} /></label><div className="studio-actions"><button className="button" onClick={() => resolve(challenge, "resolved")}>Uphold lesson</button><button className="button" onClick={() => resolve(challenge, "rejected")}>Reject challenge</button><button className="button danger" onClick={() => resolve(challenge, "withdrawn")}>Withdraw lesson</button></div></div>}</article>)}{courseData.challenges.length === 0 && <p>No learner challenges are waiting.</p>}</div>
            </section>}
          </>}
        </div>
      </div>
    </div>
  );
}
