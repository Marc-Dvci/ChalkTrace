import { fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BuildView, describeMotionState, InstructorView, LearnView, MapView, proofVerificationMatches, ProofDrawer, releaseVerificationMatches, resolveLesson, SourceDrawer } from "./App";
import { api } from "./api";
import type { Concept, DemoPayload, LessonRelease, ProofCard, ProofVerification, SourceSpan } from "./types";

afterEach(() => {
  document.body.innerHTML = "";
  vi.restoreAllMocks();
});

describe("judge experience interactions", () => {
  it("renders structured API failures as safe messages", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: { code: "provider_timeout", message: "The verifier timed out safely." } }), {
        status: 504,
        headers: { "content-type": "application/json" }
      })
    );
    await expect(api.modelPlane()).rejects.toThrow("The verifier timed out safely.");
  });

  it("binds verification to the exact ProofCard shown in the interface", () => {
    const card = {
      proof_id: "proof_exact",
      object_hash: `sha256:${"a".repeat(64)}`,
      verification_policy: "release.v1",
      attestation: { algorithm: "ed25519", key_id: "release-key" }
    } as ProofCard;
    const verification: ProofVerification = {
      proof_id: card.proof_id,
      object_hash: card.object_hash,
      verification_policy: card.verification_policy,
      valid: true,
      algorithm: "ed25519",
      key_id: "release-key"
    };

    expect(proofVerificationMatches(card, verification)).toBe(true);
    expect(proofVerificationMatches(card, { ...verification, object_hash: `sha256:${"b".repeat(64)}` })).toBe(false);
    expect(proofVerificationMatches(card, { ...verification, verification_policy: "other.v1" })).toBe(false);
    expect(proofVerificationMatches(card, { ...verification, key_id: "other-key" })).toBe(false);
  });

  it("refuses to trust the release unless every released lesson binds its own attestation", () => {
    const lessonCard = (id: string, hash: string): ProofCard => ({
      proof_id: id,
      object_hash: hash,
      verification_policy: "release.v1",
      attestation: { algorithm: "ed25519", key_id: "release-key" }
    } as ProofCard);
    const demo = {
      proof_card: lessonCard("proof_flagship", `sha256:${"a".repeat(64)}`),
      lessons: [
        { lesson_id: "lesson_one", proof_card: lessonCard("proof_flagship", `sha256:${"a".repeat(64)}`) },
        { lesson_id: "lesson_two", proof_card: lessonCard("proof_second", `sha256:${"b".repeat(64)}`) }
      ]
    } as unknown as DemoPayload;
    const verification: ProofVerification = {
      proof_id: "proof_flagship",
      object_hash: `sha256:${"a".repeat(64)}`,
      verification_policy: "release.v1",
      valid: true,
      algorithm: "ed25519",
      key_id: "release-key",
      lessons: [
        { lesson_id: "lesson_one", proof_id: "proof_flagship", object_hash: `sha256:${"a".repeat(64)}`, verification_policy: "release.v1", valid: true, algorithm: "ed25519", key_id: "release-key" },
        { lesson_id: "lesson_two", proof_id: "proof_second", object_hash: `sha256:${"b".repeat(64)}`, verification_policy: "release.v1", valid: true, algorithm: "ed25519", key_id: "release-key" }
      ]
    };

    expect(releaseVerificationMatches(demo, verification)).toBe(true);

    const tamperedSecondLesson = {
      ...verification,
      lessons: [
        verification.lessons![0]!,
        { ...verification.lessons![1]!, object_hash: `sha256:${"c".repeat(64)}` }
      ]
    };
    expect(releaseVerificationMatches(demo, tamperedSecondLesson)).toBe(false);

    const missingSecondLesson = { ...verification, lessons: [verification.lessons![0]!] };
    expect(releaseVerificationMatches(demo, missingSecondLesson)).toBe(false);
  });

  it("resolves the requested lesson and falls back to the first released one", () => {
    const lessons = [
      { lesson_id: "lesson_one", title: "First" },
      { lesson_id: "lesson_two", title: "Second" }
    ] as unknown as LessonRelease[];
    const demo = { lessons } as unknown as DemoPayload;

    expect(resolveLesson(demo, "lesson_two").title).toBe("Second");
    expect(resolveLesson(demo, "lesson_missing").title).toBe("First");
    expect(resolveLesson(demo, null).title).toBe("First");
  });

  it("keeps the linked sign table correct across a zero-velocity crossing", () => {
    expect(describeMotionState(2, -2)).toMatchObject({
      direction: "right",
      relation: "different signs",
      speedLabel: "decreasing ↘"
    });
    expect(describeMotionState(0, -2)).toMatchObject({
      direction: "stationary",
      relation: "zero boundary",
      speedLabel: "starting ↗"
    });
    expect(describeMotionState(-1, -2)).toMatchObject({
      direction: "left",
      relation: "same sign",
      speedLabel: "increasing ↗"
    });
  });

  it("starts the concept's own released lesson from the course map", async () => {
    const concept: Concept = {
      concept_id: "con_graphs",
      title: "Motion graphs",
      description: "Translate among motion, velocity, and graph representations.",
      mastery: 0.31,
      importance: 0.87,
      x: 50,
      y: 50,
      source_span_ids: ["src_1"],
      prerequisite_ids: [],
      state: "ready",
      lesson_id: "lesson_graph_transfer"
    };
    const demo = {
      concepts: [concept],
      sources: [],
      lessons: [{
        lesson_id: "lesson_graph_transfer",
        title: "Read the motion from a velocity graph",
        duration_min: 7,
        proof_card: { checks: [{ name: "schema", status: "pass" }] }
      }]
    } as unknown as DemoPayload;
    const onNavigate = vi.fn();
    const onStartLesson = vi.fn();
    render(
      <MapView
        demo={demo}
        selected={concept}
        onSelect={vi.fn()}
        onOpenSource={vi.fn()}
        onNavigate={onNavigate}
        onStartLesson={onStartLesson}
      />
    );

    await userEvent.click(screen.getByRole("button", { name: /start verified lesson/i }));
    expect(onStartLesson).toHaveBeenCalledWith("lesson_graph_transfer");
    expect(onNavigate).toHaveBeenCalledWith("learn");
  });

  it("never offers to start a concept that has no released lesson", () => {
    const concept: Concept = {
      concept_id: "con_transfer",
      title: "Novel motion transfer",
      description: "Apply sign reasoning in a changed surface context.",
      mastery: 0,
      importance: 0.75,
      x: 50,
      y: 50,
      source_span_ids: ["src_1"],
      prerequisite_ids: [],
      state: "locked",
      lesson_id: null
    };
    const demo = { concepts: [concept], sources: [], lessons: [] } as unknown as DemoPayload;
    render(
      <MapView demo={demo} selected={concept} onSelect={vi.fn()} onOpenSource={vi.fn()} onNavigate={vi.fn()} onStartLesson={vi.fn()} />
    );

    expect(screen.getByRole("button", { name: /no released lesson yet/i })).toBeDisabled();
  });

  it("focuses dialogs, closes them with Escape, and restores prior focus", () => {
    const trigger = document.createElement("button");
    trigger.textContent = "Open source";
    document.body.append(trigger);
    trigger.focus();
    const source: SourceSpan = {
      span_id: "src_1",
      document_title: "Synthetic lecture",
      locator: "Page 1",
      text: "Velocity and acceleration are signed.",
      media_type: "application/pdf",
      confidence: 1,
      content_hash: "sha256:test",
      preview_url: null,
      license: null,
      attribution_url: null
    };
    const onClose = vi.fn();
    const view = render(<SourceDrawer source={source} onClose={onClose} />);

    expect(screen.getByRole("button", { name: "Close source" })).toHaveFocus();
    fireEvent.keyDown(document, { key: "Escape" });
    expect(onClose).toHaveBeenCalledOnce();
    view.unmount();
    expect(trigger).toHaveFocus();
  });

  it("reports the real check count and never presents a failed check as passed", () => {
    const card: ProofCard = {
      schema_version: "proof-card.v1",
      proof_id: "proof_test",
      object_hash: "sha256:object",
      object_type: "practice_item",
      source_span_ids: ["src_1"],
      source_bindings: [{ span_id: "src_1", content_hash: `sha256:${"a".repeat(64)}` }],
      claim_ids: ["claim_1"],
      verification_policy: "practice.v1",
      checks: [
        { name: "source_support", status: "pass", code: "SOURCE_OK", summary: "Supported", evidence_refs: ["src_1"], candidate_hash: `sha256:${"b".repeat(64)}`, verification_policy: "practice.v1", verifier_id: "test.source", verifier_version: "1", evidence_hash: `sha256:${"c".repeat(64)}` },
        { name: "answer_ambiguity", status: "fail", code: "ALTERNATE_FOUND", summary: "An alternate answer exists", evidence_refs: [], candidate_hash: `sha256:${"b".repeat(64)}`, verification_policy: "practice.v1", verifier_id: "test.ambiguity", verifier_version: "1", evidence_hash: `sha256:${"d".repeat(64)}` }
      ],
      model_ids: [],
      prompt_hashes: [],
      model_lineage_status: "declared_fixture",
      provider_response_ids: [],
      created_at: "2026-07-14T12:00:00Z",
      attestation: null
    };

    render(<ProofDrawer card={card} valid={false} onClose={vi.fn()} />);

    expect(screen.getByText("1/2 passed")).toBeInTheDocument();
    expect(screen.getByText("Release attestation could not be verified")).toBeInTheDocument();
    expect(screen.getByText("ALTERNATE_FOUND").closest(".proof-check")).toHaveClass("fail");
  });

  it("derives the publication pipeline from check and signature status", () => {
    const demo = {
      proof_card: {
        object_hash: `sha256:${"a".repeat(64)}`,
        source_bindings: [{ span_id: "src_1", content_hash: `sha256:${"b".repeat(64)}` }],
        checks: [
          { name: "schema", status: "pass", summary: "Typed contract passes." },
          { name: "sandbox", status: "fail", summary: "Browser policy failed." }
        ]
      },
      rejections: []
    } as unknown as DemoPayload;

    render(<BuildView demo={demo} proofValid={false} onOpenProof={vi.fn()} />);

    expect(screen.getByText("1/2")).toBeInTheDocument();
    expect(screen.getByText("blocked")).toBeInTheDocument();
    expect(screen.getByText("Browser policy failed.").closest(".pipeline-step")).toHaveClass("fail");
    expect(screen.getByText("Release signature could not be verified").closest(".pipeline-step")).toHaveClass("fail");
  });

  it("keeps the learner's selection and explains a grading failure", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Grader temporarily unavailable" }), {
        status: 503,
        headers: { "content-type": "application/json" }
      })
    );
    const demo = {
      current_item: {
        item_id: "item_1",
        prompt: "What happens to speed?",
        choices: [
          { choice_id: "choice_a", text: "It increases." },
          { choice_id: "choice_b", text: "It decreases." }
        ]
      },
      proof_card: {
        checks: [{ name: "source_support", status: "pass" }]
      },
      artifact: { initial_velocity: -4, acceleration: -2 },
      sources: [],
      next_activity: { reason: "Practice the sign rule.", target_p_correct: 0.68 }
    } as unknown as DemoPayload;

    render(
      <LearnView
        demo={demo}
        sessionId="judge_test"
        online
        attempt={null}
        onAttempt={vi.fn()}
        onOpenProof={vi.fn()}
        onOpenSource={vi.fn()}
        onNavigate={vi.fn()}
        onChallengeOutcome={vi.fn()}
        proofValid
      />
    );

    const choice = screen.getByRole("radio", { name: /it increases/i });
    const alternate = screen.getByRole("radio", { name: /it decreases/i });
    choice.focus();
    fireEvent.keyDown(choice, { key: "ArrowRight" });
    expect(alternate).toHaveFocus();
    expect(alternate).toHaveAttribute("aria-checked", "true");

    await userEvent.click(choice);
    await userEvent.click(screen.getByRole("button", { name: /check reasoning/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Grader temporarily unavailable");
    expect(choice).toHaveAttribute("aria-checked", "true");
  });

  it("renders one signed prediction for the selected next activity", () => {
    const demo = {
      current_item: {
        item_id: "item_1",
        prompt: "What happens to speed?",
        choices: [{ choice_id: "choice_a", text: "It increases." }]
      },
      proof_card: { checks: [{ name: "source_support", status: "pass" }] },
      artifact: { initial_velocity: -4, acceleration: -2 },
      sources: [],
      next_activity: {
        activity_id: "activity_sign_contrast",
        reason: "Static fixture reason.",
        target_p_correct: 0.68
      }
    } as unknown as DemoPayload;
    const attempt = {
      correct: false,
      feedback: "Compare both signs.",
      misconception_id: "mis_negative_accel_means_slower",
      decision_card: {
        selected_activity_id: "activity_graph_transfer",
        learner_explanation: "A graph transfer is now the strongest eligible action.",
        alternatives: [{
          activity_id: "activity_graph_transfer",
          predicted_success: 0.69,
          success_interval: [0.6, 0.78]
        }],
        attestation: { signature: "session" }
      },
      learning_twin: { probability: { data_sufficiency: "limited" } }
    } as unknown as import("./types").AttemptResult;

    render(
      <LearnView
        demo={demo}
        sessionId="judge_test"
        online
        attempt={attempt}
        onAttempt={vi.fn()}
        onOpenProof={vi.fn()}
        onOpenSource={vi.fn()}
        onNavigate={vi.fn()}
        onChallengeOutcome={vi.fn()}
        proofValid
      />
    );

    expect(screen.getAllByText("69%")).toHaveLength(2);
    expect(screen.queryByText("68%")).not.toBeInTheDocument();
    expect(screen.getAllByText("Velocity-graph transfer")).toHaveLength(2);
    expect(screen.getByText("signed selected alternative")).toBeInTheDocument();
  });

  it("blocks grading when the exploration controls no longer match the question", async () => {
    const demo = {
      current_item: {
        item_id: "item_1",
        prompt: "What happens to speed?",
        choices: [{ choice_id: "choice_a", text: "It increases." }]
      },
      proof_card: { checks: [{ name: "source_support", status: "pass" }] },
      artifact: { initial_velocity: -4, acceleration: -2 },
      sources: [],
      next_activity: { reason: "Practice the sign rule.", target_p_correct: 0.68 }
    } as unknown as DemoPayload;
    render(
      <LearnView
        demo={demo}
        sessionId="judge_test"
        online
        attempt={null}
        onAttempt={vi.fn()}
        onOpenProof={vi.fn()}
        onOpenSource={vi.fn()}
        onNavigate={vi.fn()}
        onChallengeOutcome={vi.fn()}
        proofValid
      />
    );

    await userEvent.click(screen.getByRole("radio", { name: /it increases/i }));
    const fasterPrediction = screen.getByRole("button", { name: "Speeds up" });
    expect(fasterPrediction).toHaveAttribute("aria-pressed", "false");
    await userEvent.click(fasterPrediction);
    expect(fasterPrediction).toHaveAttribute("aria-pressed", "true");
    fireEvent.change(screen.getAllByRole("slider")[0]!, { target: { value: "-3" } });
    expect(screen.getByRole("status")).toHaveTextContent("differs from the graded question");
    expect(screen.getByRole("button", { name: /restore graded scenario/i })).toBeDisabled();

    await userEvent.click(screen.getByRole("button", { name: "Restore graded simulation scenario" }));
    expect(screen.getByRole("button", { name: /check reasoning/i })).toBeEnabled();
  });

  it("renders the selected lesson's own question, evidence, and proof count", async () => {
    const demo = {
      current_item: { item_id: "item_flagship", prompt: "Flagship prompt?", choices: [{ choice_id: "c_a", text: "Flagship choice." }], source_span_ids: ["src_flagship"] },
      proof_card: { checks: [{ name: "schema", status: "pass" }] },
      artifact: { initial_velocity: -4, acceleration: -2 },
      sources: [
        { span_id: "src_flagship", document_title: "Flagship source", locator: "p1", media_type: "text/markdown" },
        { span_id: "src_graph", document_title: "Graph source", locator: "p2", media_type: "text/markdown" }
      ],
      next_activity: { activity_id: "activity_graph_transfer", reason: "Practice reading graphs.", target_p_correct: 0.61 },
      lessons: [
        { lesson_id: "lesson_sign_contrast", title: "Sign contrast", proof_card: { checks: [{ name: "schema", status: "pass" }] } },
        { lesson_id: "lesson_graph_transfer", title: "Read the motion from a velocity graph", proof_card: { checks: [{ name: "schema", status: "pass" }] } }
      ]
    } as unknown as DemoPayload;
    const graphLesson = {
      lesson_id: "lesson_graph_transfer",
      activity_id: "activity_graph_transfer",
      title: "Read the motion from a velocity graph",
      subtitle: "Translate between a velocity–time graph and the motion it describes.",
      duration_min: 7,
      concept_id: "con_graphs",
      item: {
        item_id: "item_graph_transfer_accepted_v1",
        prompt: "What does the cart do during these two seconds?",
        choices: [{ choice_id: "c_forward_slowing", text: "It keeps moving forward while slowing down." }],
        source_span_ids: ["src_graph"]
      },
      artifact: { initial_velocity: 6, acceleration: -2 },
      proof_card: { checks: [{ name: "schema", status: "pass" }, { name: "sandbox", status: "pass" }] }
    } as unknown as LessonRelease;
    const onSelectLesson = vi.fn();

    render(
      <LearnView
        demo={demo}
        lesson={graphLesson}
        onSelectLesson={onSelectLesson}
        sessionId="judge_test"
        online
        attempt={null}
        onAttempt={vi.fn()}
        onOpenProof={vi.fn()}
        onOpenSource={vi.fn()}
        onNavigate={vi.fn()}
        onChallengeOutcome={vi.fn()}
        proofValid
      />
    );

    expect(screen.getByRole("heading", { name: /read the motion from a velocity graph/i })).toBeInTheDocument();
    expect(screen.getByText("What does the cart do during these two seconds?")).toBeInTheDocument();
    expect(screen.queryByText("Flagship prompt?")).not.toBeInTheDocument();
    expect(screen.getByText("2/2")).toBeInTheDocument();
    expect(screen.getByText("Graph source")).toBeInTheDocument();
    expect(screen.queryByText("Flagship source")).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("tab", { name: /sign contrast/i }));
    expect(onSelectLesson).toHaveBeenCalledWith("lesson_sign_contrast");
  });

  it("renders the instructor queue from live session claims and the course audit", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({
        schema_version: "educator-course-audit.v1",
        uncovered_objective_ids: ["con_graphs"],
        insufficient_evidence_objective_ids: [],
        inaccessible_source_ids: [],
        stale_or_unlicensed_source_ids: [],
        unverified_object_ids: [],
        withdrawn_object_ids: ["assessment_blueprint.v1"],
        assessment_concentration: { con_sign_reasoning: 1 },
        prerequisite_bottleneck_ids: ["con_sign_reasoning"],
        impact_preview: {
          changed_source_ids: ["src_quiz_feedback_02"],
          directly_affected_ids: [],
          transitively_affected_ids: [],
          reverify_ids: ["assessment_blueprint.v1"],
          cycle_detected: false
        }
      }), { status: 200, headers: { "content-type": "application/json" } })
    );
    const demo = {
      plan_revision: 2,
      concepts: [
        { concept_id: "con_graphs", title: "Motion graphs" },
        { concept_id: "con_sign_reasoning", title: "Velocity × acceleration" }
      ],
      sources: [{
        span_id: "nasa_1",
        document_title: "NASA Beginner's Guide",
        locator: "Second law",
        text: "The change in velocity divided by the change in time is the definition of the acceleration a.",
        media_type: "text/html",
        confidence: 0.99,
        content_hash: "sha256:test",
        preview_url: null,
        license: "Public domain — U.S. government work (17 U.S.C. § 105)",
        attribution_url: "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/newtons-laws-of-motion/"
      }],
      assessment_claims: [{
        claim_id: "claim_exam_frequency",
        text: "This misconception may recur on Midterm 2.",
        status: "withdrawn",
        source_span_ids: ["nasa_1"],
        planning_weight: 0,
        withdrawn_by: "challenge"
      }]
    } as unknown as DemoPayload;
    const onOpenSource = vi.fn();
    const onNavigate = vi.fn();

    render(<InstructorView demo={demo} online onOpenSource={onOpenSource} onNavigate={onNavigate} />);

    expect(screen.getByText("withdrawn")).toBeInTheDocument();
    expect(screen.getByText(/removed from every future plan/i)).toBeInTheDocument();
    expect(await screen.findByText(/Motion graphs/)).toBeInTheDocument();
    expect(screen.getByText(/Public domain/)).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: /evidence trace/i }));
    expect(onNavigate).toHaveBeenCalledWith("trace");
    await userEvent.click(screen.getByRole("button", { name: /cited source/i }));
    expect(onOpenSource).toHaveBeenCalled();
  });
});
