export type View = "learn" | "map" | "build" | "trace" | "instructor";

export interface AuthContext {
  user_id: string;
  email: string;
  display_name: string;
  organization_id: string;
  organization_name: string;
  organization_slug: string;
  role: "owner" | "educator" | "learner";
}

export interface CourseSummary {
  course_id: string;
  title: string;
  description: string;
  created_at: string;
  role: "owner" | "educator" | "learner";
  document_count?: number;
  draft_count?: number;
  published_count?: number;
}

export interface CourseSourceDocument {
  document_id: string;
  filename: string;
  media_type: string;
  content_hash: string;
  extracted_characters: number;
  created_at: string;
  spans: Array<{
    span_id: string;
    locator: string;
    text: string;
    media_type: string;
    confidence: number;
    content_hash: string;
  }>;
}

export interface CourseLessonCandidate {
  schema_version: "learning-object.course.v1";
  lesson_id: string;
  title: string;
  objective: string;
  prompt: string;
  choices: Choice[];
  source_bindings: Array<{ span_id: string; content_hash: string }>;
  evidence_quotes: Array<{ span_id: string; quote: string }>;
  orient_hint: string;
  principle_hint: string;
  next_step_hint: string;
  artifact_type: "evidence-choice.v1";
}

export interface CourseDraft {
  draft_id: string;
  candidate: CourseLessonCandidate;
  candidate_hash: string;
  checks: CheckResult[];
  verification_policy: string;
  status: "needs_review" | "blocked" | "approved" | "published" | "rejected";
  model_id: string | null;
  provider_response_id: string | null;
  created_at: string;
  reviewed_at: string | null;
}

export interface PublishedCourseLesson {
  published_lesson_id: string;
  candidate: CourseLessonCandidate;
  object_hash: string;
  proof_card: ProofCard;
  published_at: string;
}

export interface CourseChallenge {
  challenge_id: string;
  target_id: string;
  reason_digest: string;
  reason_text: string;
  status: "open" | "resolved" | "withdrawn" | "rejected";
  resolution: string | null;
  created_at: string;
  resolved_at: string | null;
}

export interface SourceSpan {
  span_id: string;
  document_title: string;
  locator: string;
  text: string;
  media_type: string;
  confidence: number;
  content_hash: string;
  preview_url: string | null;
  license: string | null;
  attribution_url: string | null;
}

export interface EducatorAudit {
  schema_version: "educator-course-audit.v1";
  uncovered_objective_ids: string[];
  insufficient_evidence_objective_ids: string[];
  inaccessible_source_ids: string[];
  stale_or_unlicensed_source_ids: string[];
  unverified_object_ids: string[];
  withdrawn_object_ids: string[];
  assessment_concentration: Record<string, number>;
  prerequisite_bottleneck_ids: string[];
  impact_preview: {
    changed_source_ids: string[];
    directly_affected_ids: string[];
    transitively_affected_ids: string[];
    reverify_ids: string[];
    cycle_detected: boolean;
  };
}

export interface Concept {
  concept_id: string;
  title: string;
  description: string;
  mastery: number;
  importance: number;
  x: number;
  y: number;
  source_span_ids: string[];
  prerequisite_ids: string[];
  state: "mastered" | "learning" | "ready" | "locked";
  lesson_id: string | null;
}

export interface Choice { choice_id: string; text: string }

export interface ItemPublic {
  item_id: string;
  objective_id: string;
  prompt: string;
  choices: Choice[];
  source_span_ids: string[];
  hint_stage: string;
}

export interface MotionArtifact {
  type: string;
  seed: number;
  initial_velocity: number;
  acceleration: number;
  duration: number;
  parameter_domain: { velocity: [number, number]; acceleration: [number, number] };
  representations: string[];
}

export interface LessonRelease {
  lesson_id: string;
  activity_id: string;
  title: string;
  subtitle: string;
  duration_min: number;
  concept_id: string;
  item: ItemPublic;
  artifact: MotionArtifact;
  proof_card: ProofCard;
}

export interface CheckResult {
  name: string;
  status: "pass" | "fail" | "indeterminate";
  code: string;
  summary: string;
  evidence_refs: string[];
  candidate_hash: string;
  verification_policy: string;
  verifier_id: string;
  verifier_version: string;
  evidence_hash: string;
}

export interface ProofCard {
  schema_version: "proof-card.v1";
  proof_id: string;
  object_hash: string;
  object_type: string;
  source_span_ids: string[];
  source_bindings: Array<{ span_id: string; content_hash: string }>;
  claim_ids: string[];
  verification_policy: string;
  checks: CheckResult[];
  model_ids: string[];
  prompt_hashes: string[];
  model_lineage_status: "declared_fixture" | "provider_verified";
  provider_response_ids: string[];
  created_at: string;
  attestation: null | {
    algorithm: "ed25519";
    key_id: string;
    public_key: string;
    signature: string;
  };
}

export interface ProofVerification {
  proof_id: string;
  object_hash: string;
  verification_policy: string;
  valid: boolean;
  algorithm: "ed25519" | null;
  key_id: string | null;
  lessons?: Array<{
    lesson_id: string;
    proof_id: string;
    object_hash: string;
    verification_policy: string;
    valid: boolean;
    algorithm: "ed25519" | null;
    key_id: string | null;
  }>;
}

export interface DemoPayload {
  release_hash: string;
  workspace_id: string;
  course_title: string;
  learner_name: string;
  assessment_label: string;
  days_to_assessment: number;
  due_reviews: number;
  sources: SourceSpan[];
  concepts: Concept[];
  lessons: LessonRelease[];
  current_item: ItemPublic;
  next_activity: {
    activity_id: string;
    title: string;
    reason: string;
    representation: string;
    target_p_correct: number;
    verified: boolean;
  };
  assessment_claims: Array<{
    claim_id: string;
    text: string;
    status: "provisional" | "withdrawn";
    source_span_ids: string[];
    planning_weight: number;
    withdrawn_by: string | null;
  }>;
  withdrawn_target_ids: string[];
  plan_revision: number;
  proof_card: ProofCard;
  rejections: Array<{
    candidate_id: string;
    version: number;
    stage: string;
    code: string;
    summary: string;
    candidate_hash: string;
    evidence_hash: string;
    evidence_refs: string[];
    public_excerpt: string;
    redaction_reason: string;
    replacement_id: string | null;
    candidate_manifest: Record<string, unknown>;
    manifest_scope: "exact_public_candidate" | "answer_redacted_projection";
    blocking_check: CheckResult;
    counterexample_id: string;
    counterexample_summary: string;
  }>;
  artifact: MotionArtifact;
}

export interface MisconceptionEvidence {
  misconception_id: string;
  documented_family: string;
  description: string;
  evidence_scope: "documents_the_misconception_family_not_this_item";
  citation: {
    authors: string;
    title: string;
    publication: string;
    year: number;
    locator: string;
    doi: string;
    url: string;
  };
}

export interface AttemptResult {
  attempt_id: string;
  correct: boolean;
  label: string;
  feedback: string;
  misconception_id: string | null;
  misconception_evidence: MisconceptionEvidence | null;
  next_activity_id: string;
  decision_trace: {
    policy_version: string;
    reason_codes: string[];
    eligible_count: number;
    predicted_p_correct: number;
    explanation: string;
  };
  learning_twin: {
    estimator: string;
    objective_id: string;
    observations: number;
    authority: "estimate_only";
    probability: {
      mean: number;
      lower_95: number;
      upper_95: number;
      epistemic_sd: number;
      method: string;
      data_sufficiency: string;
      abstain: boolean;
      calibration_status: string;
      calibrated: boolean;
      authority: "estimate_only";
    };
  };
  decision_card: {
    schema_version: "decision-card.v1";
    decision_id: string;
    learner_pseudonym: string;
    occurred_at: string;
    selected_activity_id: string;
    policy_version: string;
    policy_mode: "deterministic" | "shadow" | "bounded_thompson";
    seed: number;
    twin_snapshot_hash: string;
    exploration_gate: {
      calibration_valid: boolean;
      overlap_valid: boolean;
      shadow_approved: boolean;
      restricted_domain: boolean;
      accessibility_accommodation_active: boolean;
    };
    alternatives: Array<{
      activity_id: string;
      eligible: boolean;
      score: number | null;
      reason_codes: string[];
      expected_delayed_gain: number;
      gain_uncertainty: number;
      predicted_success: number;
      success_interval: [number, number];
      information_gain: number;
      cognitive_load: number;
      propensity: number | null;
    }>;
    selected_reason_codes: string[];
    counterfactual_activity_id: string | null;
    learner_explanation: string;
    attestation: {
      algorithm: "ed25519";
      key_id: string;
      public_key: string;
      signature: string;
    } | null;
  };
}

export interface HintResult {
  stage: string;
  content: string;
  answer_may_be_revealed: boolean;
}

export interface ChallengeResult {
  challenge_id: string;
  target_id: string;
  status: "upheld" | "corrected" | "withdrawn" | "escalated";
  headline: string;
  explanation: string;
  checks_run: string[];
  check_results: CheckResult[];
  affected_objects: string[];
  cache_revoked: boolean;
  reason_digest: string;
  frozen_object_hash: string;
  state_version: number;
  revoked_cache_paths: string[];
  dependency_changes: string[];
  execution_mode: "deterministic_demo" | "live_gpt_5_6";
  model_used: boolean;
}

export interface ModelPlaneStatus {
  schema_version: "model-plane-status.v1";
  processing_label: "Local model ready" | "Local model unavailable";
  route_available: boolean;
  artifact_route_available: boolean;
  privacy_mode: "local_only";
  selected_model_id: string | null;
  configured_model_id: string;
  provider: string;
  hardware_profile: string;
  capabilities: string[];
  reason_codes: string[];
  eliminated: Array<{ model_id: string; reason_codes: string[] }>;
  artifact: {
    status: string;
    exists: boolean;
    size_matches: boolean | null;
    digest_checked: boolean;
    digest_matches: boolean | null;
    expected_sha256: string | null;
  };
  runtime: {
    reachable: boolean;
    model_loaded: boolean;
    expected_model_loaded: boolean;
    ready: boolean;
    status: string;
    latency_ms: number;
  };
  reasoning_trace_policy: "disabled_and_fail_closed";
  qualification: string;
  authority: "candidate_generation_only";
}

export interface TeachBackResult {
  schema_version: "teach-back.v1";
  submission_id: string;
  media_kind: "text" | "voice" | "image" | "drawing" | "code";
  processed_locally: boolean;
  raw_retention: string;
  learner_pseudonym: string;
  processor: {
    processor_id: string;
    processor_version: string;
    local: boolean;
    confidence: number;
    artifact_sha256: string | null;
    qualification: string;
  };
  claims: Array<{
    claim_id: string;
    text: string;
    status: "supported" | "misconception" | "insufficient_evidence";
    source_span_ids: string[];
    source_locators: string[];
    evidence_coverage: number;
    misconception_id: string | null;
    reason_codes: string[];
  }>;
  diagnostic_question: string;
  abstain: boolean;
  forbidden_inferences: string[];
}
