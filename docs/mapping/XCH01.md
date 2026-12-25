# XCH-01 - Independent Data Consumer Investigation

## Acceptance and scope

Repository: Suzanoo/mapper

Accepted engineering baseline:
b36918c8988c5ec914a68e5191319b12568d2223

Stable tag: act01-actual-progress-stable

Investigation accepted by the Product Owner.
Closure and documentation integration authorized.
No production implementation authorized under XCH-01.

## Product Owner decisions

### D1 - Product responsibility

Mapper remains responsible for BIM-Schedule Mapping,
Activity-level Actual Progress Authoring and independent data exchange.

Construction Simulation belongs to Suzanoo/okd.
Mapper shall not become a simulation application.

### D2 - Downstream direction

The intended downstream direction combines Option B and Option C:
time-based schedule visualization and navigation,
correspondence between mapped activities and actual model geometry,
and construction simulation and playback.

Architecture, technology and development sequence remain open
for separate OKD investigation and authorization.

### D3 - Single source of actual

Mapper is the single authoritative source of Activity-level
Actual Start and Actual Finish for Construction Simulation.

OKD shall not require duplicate actual entry or combine these
actual dates with conflicting workbook actuals.

Do not infer percentage completion, individual element completion
or historical progress from unsupported data.

Existing Progress Studio reporting remains unchanged.

### D4 - Representative project inputs

NKC1 is the representative downstream project.

Potential inputs:
- Progress Studio Workbook.
- Progress Studio Session, if necessary.
- Mapper Mapping Export.
- Mapper Progress Export.
- Corresponding IFC model.

Exact input requirements and compatibility remain subject
to the OKD investigation.

### D5 - Repository boundary

No further Mapper implementation is authorized under XCH-01.

Future Mapper changes require demonstrated downstream needs
and separate Product Owner authorization.

## Investigation findings and evidence boundaries

Independent read-only consumption and relationship queries
were demonstrated without importing the Mapper application.

Synthetic pairing and time-navigation feasibility were explored.
These do not establish actual IFC geometry correspondence,
native browser rendering or production simulation readiness.

The Engineer recommended Option A as a bounded first trial.
The PO selected the downstream objectives of Options B and C.
These are distinct decisions.

Existing exchange contracts remain unchanged.

Preserve exact activity and model identities, many-to-many
relationships, unlinked reports and reporting-through semantics.

Missing reports are not evidence of zero progress.
Activity-level dates do not establish element-level completion.
Existing exports do not contain geometry or an IFC crosswalk.

## Handover

The original investigation and complete engineering handover
are retained outside the repository in the Mapper Project:

- MAPPER_XCH01_INVESTIGATION.zip
- MAPPER_XCH01_CLOSURE_HANDOVER.zip

Closure package SHA256:
a1965c3a40d1b1a0c61e0362c822a75c16d2766854ab271a8c1a185c916be44c

Package manifest: 2/2 verified.

Private project evidence is not added to the repository.

Subsequent Construction Simulation investigation belongs
to the OKD Project under separate authorization.

No new Mapper stable tag is required for this
documentation-only closure.
