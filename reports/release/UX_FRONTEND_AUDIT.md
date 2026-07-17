# UX and frontend audit

**Date:** 2026-07-15  
**Result:** pass for the automated contest-release scope

## Issues resolved

| Severity | Finding | Resolution |
| --- | --- | --- |
| Critical | Grading could be submitted after simulator controls no longer matched the released question. | Grading is blocked until the exact released scenario is restored; covered by interaction test. |
| High | Proof/pipeline success copy could diverge from actual check/signature state. | Counts, row statuses, publish/blocked badge, and attestation state now derive from ProofCard and signature data; failure test added. |
| High | DecisionCard UI called a per-session signature “release verified.” | Copy now says `session-signed`; ProofCard remains the release-attested object. |
| High | Several ProofCard checks were hardcoded pass claims. | All seven checks now execute deterministic evidence logic and bind content-addressed repository/source evidence. |
| Medium | Dialog focus and keyboard paths needed explicit validation. | Focus trapping/restoration, Escape close, radio arrows/Home/End, rejection tabs, live regions, and accessible names are implemented and tested. |
| Medium | Mobile layouts risked horizontal overflow in dense technical views. | Desktop and 390px audits cover Learn, Course map, Build & verify, and Evidence trace with no overflow. |
| Medium | Provider boundary did not map refusal, incomplete output, unknown source IDs, and timeout into stable fail-closed outcomes. | Typed gateway error codes and tests added; no failed response can reach publication. |
| Low | Node runtime requirement was too broad for the current Vite engine range. | README now specifies `^20.19.0` or `>=22.12.0`. |

## Browser evidence

Automated Chromium/Edge flow passed:

- grading feedback;
- progressive hint;
- source dialog;
- ProofCard dialog;
- product tour;
- assessment challenge and withdrawal.

No document-width or escaped-element overflow was found at 1440px desktop or 390px mobile across all four primary views.

Hands-on NVDA and VoiceOver review remains an external release action and is not represented as completed.
