# Engineering workflow

## Responsibilities and authority

- Product Owner: requirements, scope authorization and acceptance decisions.
- Coordinator: coordination, acceptance tracking, package review and authorized Git operations.
- Work: technical investigation, implementation, testing and complete delivery; **no Git operations or repository administration**.

Read root README, mapping index, current status, contracts, current authorization, then relevant implementation and tests. Accepted reports are evidence and engineering input; current PO decisions override earlier proposals. Multiple activities per element is required. Never silently replace an existing relationship.

## Change discipline

Implement only authorized milestones. Preserve valid work and renderer independence. Keep presentation changes out of persistence and identity contracts. Any necessary format change requires documented compatibility and migration design; do not silently rewrite an unknown format. Escalate material product conflicts; resolve ordinary engineering choices independently.

Use focused pure-data tests plus boundary mocks for Revit interactions. Mocks, syntax checks and schema validation are not desktop acceptance. Record exact commands, results, environment and skipped coverage. Desktop checks target new risks rather than repeating accepted MS-0 campaigns.

## Delivery and acceptance

Provide complete changed files at repository-relative paths, an overlay ZIP, SHA-256 manifest, concise report, actual automated evidence and a short desktop checklist. Identify the baseline and distinguish implemented/tested, desktop-pending, investigation and proposed work. Preserve historical evidence without retroactively changing its results.

Coordinator reviews and integrates after applicable acceptance gates. Native results record who executed them; PO separately records product acceptance. A roadmap is not authorization. Stop after the authorized delivery.

## Governing authority and verification ownership

This file is Mapper's single governing collaboration/workflow contract. Product and data rules remain in [mapping contracts](mapping/CONTRACTS.md); status remains in [milestone status](mapping/STATUS.md). Reports and desktop checklists are evidence/procedures, not competing authority. Current explicit PO decisions govern; material contradictions must be reported before acting. This alignment does not amend accepted implementation, schema, identity, categories or milestone scope.

Adapted from Progress Studio's Engineer Contract, Engineer Workflow and Coordinator Contract at 9e6c0a7b66ab400fd4bfc51f428042c795d549a5. Preserve their targeted reading, verify-delta, reuse-first, independent engineering, evidence and granular authorization principles. Do not import Excel-specific tests or require a duplicate three-contract structure.

### Role responsibilities

Work Engineer owns technical investigation, implementation within authorization, test design, focused/regression/integration verification, safe failure simulation, artifact/package inspection, defect diagnosis and correction. Complete every technically feasible engineering check before requesting PO involvement. Routine QA must not be delegated to PO merely because a desktop checklist exists.

Coordinator reads the complete handoff/evidence, checks remaining gates and baseline, briefs PO with concise numbered decisions, tracks acceptance and coordinates authorized integration. Coordinator must not convert recommendations or exploratory discussion into requirements. Coordinator does not certify tests not executed or silently accept risks for PO.

PO owns product intent, scope, priorities, acceptance and explicit Git authorization. PO evaluates usability and business suitability. PO is not the default test engineer, regression runner or failure-injection operator.

### Verification and acceptance responsibility matrix

| Activity | Responsible executor / owner | Evidence / authority |
| --- | --- | --- |
| Unit, regression, workflow checks and package inspection | Engineer | Commands, baseline/package identity, actual results, skips and artifacts |
| Pre/post-commit, post-attach and uncertain-outcome simulation | Engineer in safe fixtures/harness | Fault and expected/observed state; do not ask PO to damage live work |
| Native Revit/pyRevit verification | Engineer wherever an authorized environment is available | Actual installed versions/engine, package, model/input identity, steps and observations |
| Native environment unavailable to Engineer | Engineer designs and diagnoses; Coordinator arranges assisted execution, potentially by PO | Explicit capability gap and minimal prepared steps; record executor; engineering ownership stays with Engineer |
| Product behavior, clarity and suitability acceptance | PO, briefed by Coordinator | Explicit accept/revise/waive decision and unresolved limitations |
| Integration verification | Authorized Coordinator/Git Operator; Engineer supports delta analysis | Verify accepted diff/package, preserve unrelated changes and report actual Git result |
| Milestone closure | Coordinator records after PO approval and required authorized integration | Acceptance evidence, verified integration and remaining gates; never inferred from test counts |

Native verification is an evidence level, not a synonym for PO Acceptance. Automated acceptance-named tests are still automated. Mocks, headless execution, grammar/XML checks and offline validators never establish actual Revit/WPF behavior. Native execution can establish runtime behavior without establishing PO approval.

### Operating workflow

1. Classify task and authorized stop boundary; identify exact baseline.
2. Read instructions/index, current task/contracts, accepted notes, then relevant source/tests. Verify deltas; do not rediscover stable architecture.
3. Reuse existing patterns and preserve accepted behavior. Escalate material authority/product conflicts; resolve routine engineering choices independently.
4. For implementation, run focused tests, affected regression/integration and package/artifact checks. Select coverage by risk. Broaden only for changed boundaries or a required gate. Documentation-only changes require document/link/scope checks, not unrelated application campaigns.
5. Reuse adequate prior evidence when the implementation, environment and relevant behavior remain applicable. State provenance and why it remains adequate. Never relabel a historical run as newly executed.
6. Before requesting assisted native verification, disclose the unavailable capability, checks already completed, precise remaining risk, prepared safe inputs/steps and expected result. Ask only for observations that cannot reasonably be obtained by Engineer or need PO judgment. No live-file corruption, manual disk-failure simulation or routine regression delegation.
7. Record baseline/package, environment and engine, executor, test method, exact command/steps, expected/observed result, failures, skips and unverified claims. Separate repository facts, executed evidence, recommendations and PO decisions.
8. Engineer diagnoses reported failures and supplies fixes plus focused regression evidence. PO should not be asked to invent troubleshooting or repeatedly reproduce unchanged failures.
9. Deliver complete files/manifest and a concise .txt handoff including intended commit message, exact results, evidence reused, known limitations and remaining gates. Stop; recommendations do not authorize the next milestone.

### Git integration and closure

Work performs no Git operations or GitHub writes. Read-only repository API inspection and preparing deliverables are permitted. Coordinator/Repository Owner performs only explicitly authorized Git actions after applicable acceptance gates. Acceptance alone is not permission to commit/push/merge; commit does not authorize push, push does not authorize merge, and merge does not authorize tag/release/deploy. Existing explicit authorization remains valid within its scope and need not be requested again.

Sequence: Engineer delivery and verification evidence → Coordinator review/briefing → remaining native evidence and PO product acceptance → explicitly authorized integration → verified integration result → Coordinator records closure. Stop for material failures/conflicts; never claim successful integration without evidence. An unavailable tool is disclosed, not worked around by unauthorized writes.

PO may explicitly accept a disclosed limitation or waive a gate. Record that decision; a waiver is not a test PASS. Neither this contract nor automated evidence declares HELP-01 accepted or closed.
