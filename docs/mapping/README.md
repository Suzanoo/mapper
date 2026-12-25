# Mapping documentation

Start with [current status](STATUS.md), [contracts](CONTRACTS.md) and [engineering workflow](../ENGINEERING.md).

## XCH-01 downstream handover

- [Accepted investigation, PO decisions and closure](XCH01.md)

## Current usage and delivery

- [ACT-01 working files, field semantics and progress output](ACT01.md)

- [Canonical offline user guide](../../MappingAuthoring.extension/lib/suzanoo_mapping/USER_GUIDE.txt): bundled once; Help reads this exact content
- [HELP-01 implementation report](MAPPER_HELP01_IMPLEMENTATION_REPORT.txt)
- [HELP-01 desktop checklist](MAPPER_HELP01_DESKTOP_ACCEPTANCE.txt)
- [HELP-01 automated evidence](evidence/HELP01_AUTOMATED_TEST_RESULTS.txt)

UI-01 is accepted and closed (all five PO desktop gates, main 9f1cc16).
Its original delivery report/checklist below remain historical evidence.
The 15 December 2026 acceptance entry supersedes pending labels in historical HELP-01 documents.

- [Installation and historical MS-1 desktop procedure](INSTALL_AND_DESKTOP_ACCEPTANCE.txt)
- [UI-01 implementation/test report](UI01_IMPLEMENTATION_REPORT.txt)
- [UI-01 short desktop checklist](UI01_DESKTOP_ACCEPTANCE.txt)
- [UI-01 automated evidence](evidence/UI01_AUTOMATED_TEST_RESULTS.txt)
- [Independent roadmap investigation](MAPPER_MILESTONE_ROADMAP_INVESTIGATION.txt): proposals only

## Historical evidence

[Original MS-1 delivery report](REVIT_PYREVIT_MAPPING_MS1_IMPLEMENTATION_REPORT.txt) and existing evidence files are preserved. Their original pending-desktop labels describe that delivery date, not today's acceptance status. The root `MANIFEST_SHA256.txt`, if present, belongs to the original delivery; use `HELP01_CHANGED_FILES_MANIFEST.txt` for the HELP-01 overlay. `UI01_CHANGED_FILES_MANIFEST.txt` remains the historical UI-01 manifest.

MS-0 investigation, proof and final-assessment reports were accepted in the earlier revit-toolkit work. They are not present in this Mapper baseline and are not reconstructed here. The current PO authorization establishes MS-0/MS-1 acceptance. See STATUS.md for evidence boundaries.

[Accepted HELP-01 investigation](MAPPER_USER_WORKFLOW_HELP_UX_INVESTIGATION.txt) is retained as authored. Its UI-01-pending wording describes the investigation date; STATUS.md and the current PO authorization supersede that historical status.

## Verification ownership

The [governing engineering workflow](../ENGINEERING.md) contains the single responsibility matrix for engineering verification, assisted native execution, PO acceptance and authorized Git integration. Desktop checklists do not transfer routine QA ownership to PO.

For the ACT-01 refinement see [compatibility](ACT01.md#refinement-compatibility)
and the updated Actual Progress topic in the offline guide.
