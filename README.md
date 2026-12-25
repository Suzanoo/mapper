# Mapper

Mapper authors, reviews and exchanges relationships between BIM elements and construction schedule activities. This is a standalone product repository; its current application runs **inside Autodesk Revit through pyRevit**, not as a separate executable.

The Product Owner accepted MS-0, MS-1, UI-01 and HELP-01. ACT-01 is accepted and closed. XCH-01 investigation is accepted; Construction Simulation is a downstream OKD responsibility. See [status](docs/mapping/STATUS.md) and the [Activity progress contract](docs/mapping/ACT01.md).

## Supported pilot

- P6 Professional V24.12 XML import with one project/schedule snapshot per working document.
- Native host Walls, Floors, Structural Columns, Structural Framing and Structural Foundations.
- Many-to-many assignment, relationship review, native selection, reassignment, notes, individual removal and session undo.
- External working files, automatic save per edit, previous-revision recovery, validation and renderer-independent exchange.
- WBS hierarchy, expand/collapse, Thai/English text and search retaining hierarchy context.

## Install and start

1. Use the complete accepted repository version at `act01-actual-progress-stable` or a subsequent accepted baseline. Restart Revit after updating the extension to clear persistent engine imports. Copy `MappingAuthoring.extension` into `%APPDATA%\pyRevit\Extensions`; avoid duplicate copies.
2. Reload pyRevit in the accepted Revit 2026.1 / IronPython 2.7 environment. Open a saved, unmodified, non-workshared host model.
3. Choose Mapping → Authoring → Mapping. Create a work file with **New mapping…**, or **Open work** to continue.
4. Expand WBS headings and select an Activity. Select native elements, click **Capture Revit selection**, then **Add to Activity**. Additional activities preserve existing relationships.
5. For site dates select a Task Dependent or Resource Dependent activity, even if unlinked, choose **Actual progress** and save the first report to a new work copy. Continue in that copy.
6. Validate, then choose **Export progress** for site dates plus mapping or **Export mapping** for legacy mapping only. Close work before copying backups.

Open **Help / Quick Guide** in Mapper for offline instructions. The [canonical user guide](MappingAuthoring.extension/lib/suzanoo_mapping/USER_GUIDE.txt) is the exact text the application reads. See [installation](docs/mapping/INSTALL_AND_DESKTOP_ACCEPTANCE.txt), [HELP-01 desktop checklist](docs/mapping/MAPPER_HELP01_DESKTOP_ACCEPTANCE.txt) and [documentation index](docs/mapping/README.md).

## Downstream integration

Mapper remains responsible for BIM-Schedule Mapping, Activity-level Actual Progress Authoring and independent exchange. Construction Simulation belongs to `Suzanoo/okd`. See the [XCH-01 closure and handover](docs/mapping/XCH01.md).

## Limits

One local writer; local NTFS working storage; saved non-workshared host only. No linked-model authoring, MSP, automatic schedule migration, geometry splitting or viewer. Exchange contains no geometry or IFC crosswalk. Native identity resolution never substitutes a replacement element. A file copy can retain native identity: explicit logical-model lineage confirmation remains necessary.

## Engineering

Run `python -m unittest discover -s tests/mapping -v` from the repository root (CPython 3.9+). The public fixture is synthetic. One optional original-project test is skipped unless `MAPPER_REAL_P6` points to the exact MS-0 `009_P6.xml`; that private source is not distributed.

Read [engineering workflow](docs/ENGINEERING.md) and [architecture/data contracts](docs/mapping/CONTRACTS.md) before editing. Work performs no Git operations; the Coordinator owns integration. Future work requires separate PO authorization.

## License

No license selected. All rights reserved unless an explicit license is added.
