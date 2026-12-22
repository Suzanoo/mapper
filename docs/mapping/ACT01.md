# ACT-01 · Activity progress contract

Implemented and PO-accepted contract against `16f13116e0822a319097e44e583c450e84a64181`. The
[offline guide](../../MappingAuthoring.extension/lib/suzanoo_mapping/USER_GUIDE.txt)
describes day-to-day use. This contract covers Mapper-authored site dates.
The accepted P6 comparison, immutable snapshot, single local writer, model
lineage confirmation, native resolution and mapping rules continue to apply.

## Working files

New mapping initially uses `suzanoo-mapping-work-1`. The first confirmed
site report publishes a complete `suzanoo-mapping-work-2` at a fresh path.
Its base is a deep copy with a fresh working_id, parent_work containing the
original working_id and revision, and an empty actuals dictionary. The first
publication already includes the report at parent revision + 1. It retains
the model key, creation lineage, original history, elements, relationships,
notes, snapshot and native binding. No schedule conversion occurs. The
original remains independent. Do not alternate edits between the copies.
The first copy has no preceding .bak of its own. A single session Undo can
reverse its first report. Recovery to another file preserves the recovered
work identity and adds a revision, so copies can share identity. Never use
a working ID alone as a cross-file synchronization key.

Each actuals key is an exact schedule Activity key. The value is a complete
record as below, excluding activity_key, status and scope_review. Site events
in history add activity_key, before, after and reason to the existing revision,
actor, UTC, action and empty relationship_ids. Null before or after represents
absence. Undo appends a reversal. Validation checks replay against actuals.
This supports review, without authenticating the operator or signing the file.
The 64 MiB serialized limit applies separately to work and output. History grows
with edits. Preserve closed-file backups and never edit the JSON to trim history.

## Two explicit exports

**Export mapping** retains `suzanoo-mapping-exchange-1-pilot` and excludes field
reports. It requires at least one relationship. **Export progress** produces
a single UTF-8 JSON document. The offline validator recognizes either envelope.

| Member | Type and meaning |
| --- | --- |
| format | Literal `suzanoo-activity-progress-1` |
| precision | Literal `site-calendar-day` |
| mapping | Independently valid legacy mapping exchange including origin, model, schedule, elements, relationships, export time and validation |
| reports | Array of current site records in schedule order, at most one per Activity |
| unlinked_activity_keys | Refined writer lists the keys of reports with zero current relationships in reports order. Earlier documents may omit this index. Derive from relationships when absent. |

| Report member | Contract |
| --- | --- |
| activity_key | Exact mapping.schedule.activities[].key within this document |
| start | Required Gregorian YYYY-MM-DD |
| finish | Same precision or null. When present, start ≤ finish |
| through | Reporting cutoff for this entry, on or after both dates |
| full_scope_confirmed | Boolean true exactly when finish is present |
| note | Site note up to 2,000 characters, possibly empty |
| scope_sha256 | Lowercase SHA-256 of the report-time membership defined below |
| status | In progress for start only, Finished for a complete pair |
| scope_review | True if no links remain or membership differs from the report |

Join reports to activities by exact key. Join relationships by activity_key,
then element_uid to elements[].unique_id under mapping.model.key. Group by
Activity before counting. A missing report means unknown, including withdrawn
entries. Null finish is open. Do not assign Activity dates to the physical
element, interpolate completion, assume uninterrupted work or sum per-link
progress. A field report is a latest observation with its own cutoff. There
is no global status date, approval, intraday time or historical playback log.
No automatic time zone conversion. Source timestamp comparisons use the
literal source date portion and flag inconsistent source pairs for review.

Membership is the sorted list of linked native UniqueIds at save. Serialize
with Python json.dumps(sorted(uids), ensure_ascii=True, separators=(',', ':'))
and hash the ASCII bytes. This fingerprint describes membership only. It
cannot establish full model coverage. Reassignment never transfers a report.
Review changed membership and save again to reaffirm. If links are empty,
review remains true. An unresolved native endpoint blocks both exports.
After all links are deliberately removed, progress export can preserve site
reports with zero links and time_ready=false. After all reports are reset,
a mapped work-2 can export an empty reports list. No links and no reports
blocks publication. The nested validation.time_ready describes current P6
dates for mapped activities, independent of site status.

Only Task Dependent and Resource Dependent types can be reported in this
pilot. The workstation calendar day is the upper entry bound. A finish
requires an explicit full-scope declaration on every save. Correct a saved
date, withdraw a report or disagree with populated source actuals with a
reason of up to 1,000 characters. Site notes, mapping notes and populated
model and schedule metadata travel with exports. Site history, reasons,
workstation model paths and geometry are not progress output fields.
Inspect free text before sharing.

## Verification

Run from the repository root with CPython 3.9 or later.

```
python -m unittest discover -s tests/mapping -p test_actuals.py -v
python -m unittest discover -s tests/mapping -v
python tools/validate_mapping_exchange.py Site.progress.json
```

The validator checks structural consistency. It cannot establish authenticity,
site completeness, current model state, geometry correspondence or live dates.
An older validator should refuse the new envelope. Use Export mapping for
legacy consumers. No platform, scheduler writeback or animation is required.

## Refinement compatibility

A first or subsequent report can be saved and exported for an eligible
Activity even if no element has ever been linked. Unlinked reports have
scope_review=true. Adding links triggers scope review until a fresh save.
Unlinked and No field report are independent. A known but missing native
reference still blocks export. Mapping-only export still requires links.
The new top-level index is checked against the actual joins when present.
The record shape, status labels and work formats remain unchanged.

Only native host Structural Foundations were added. Resolve built-in category
identity independently of localized names. Use family, level and base-level
parameters when they identify a Level, then LevelId, then explicit unknown.
The same eligibility checks apply on capture, assignment and re-resolution.
Earlier readers can reject any file containing foundation records, even
unreferenced elements retained in work after link removal. Never strip those
records or edit JSON to make an older build accept a file. Retain old copies.

Date fields accept Gregorian YYYY-MM-DD or an English Gregorian calendar.
The picker copies numeric year, month and day. The entry boundary trims
whitespace, normalizes common dash variants and removes selected invisible
copy marks. The portable data validator retains strict ASCII syntax.
Opening the calendar, cancelling or changing the status filter cannot save
a record. Only explicit review and confirmation can publish an edit.

Schedule labels use one additional presentation pass for residual XML
amp, lt, gt, quot, apos and ampersand numeric tokens. This can also change
how an intentional literal token looks. Raw names, schedule keys, XML bytes,
free notes and exports remain untouched. No HTML interpretation is used.

## Acceptance and verification record

The Product Owner accepted the native workflows exercised and authorized
ACT-01 integration and closure.

Windows regression: 165 passed, 1 skipped, no failures or errors.

Three native acceptance items remain deferred until real project usage.
They are not represented as verified native behavior.

Refer to STATUS.md for the acceptance and integration history.
