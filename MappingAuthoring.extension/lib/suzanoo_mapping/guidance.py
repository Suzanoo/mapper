# -*- coding: utf-8 -*-
"""Offline content and presentation-only command policy. No Revit or disk writes."""
from __future__ import unicode_literals
import codecs
import os

GUIDE_PATH = os.path.join(os.path.dirname(__file__), 'USER_GUIDE.txt')


def guide_topics():
    with codecs.open(GUIDE_PATH, 'r', 'utf-8') as source:
        text = source.read()
    topics = []
    for part in text.split('\n## ')[1:]:
        title, body = part.split('\n', 1)
        topics.append((title.strip(), body.strip()))
    if not topics:
        raise ValueError('Bundled USER_GUIDE.txt has no topics. Reinstall the complete extension.')
    return topics


# action: control, explanation (also shown when disabled)
COMMANDS = {
    'new': ('NewButton', 'Create a NEW work file from one P6 project; never refreshes existing work.'),
    'open': ('OpenButton', 'Continue a .mapping.json with the same logical model. Original XML is not needed.'),
    'close': ('CloseButton', 'Close work. Saved edits remain; captured selection and session Undo are cleared.'),
    'save': ('SaveButton', 'Check already-saved work and native links; same checks as Validate. Does not save the RVT.'),
    'recover': ('RecoverButton', 'Recover the previous committed .bak to a NEW file. Inspect its revision before continuing.'),
    'source': ('SourceButton', 'Compare whole XML file contents only. Does not update dates, activities or mappings.'),
    'validate': ('ValidateButton', 'Check saved relationships, native identities and date readiness; not latest P6 data.'),
    'actual': ('ActualButton', 'Select an eligible Activity to record dates with or without element links.'),
    'progress': ('ProgressButton', 'Export saved field dates and mapping in one progress JSON file.'),
    'export': ('ExportButton', 'Write mapping only, excluding site reports, to a new file. No geometry or IFC correspondence.'),
    'capture': ('CaptureButton', 'Copy the current Revit selection into Mapper; repeat after changing native selection.'),
    'assign': ('AssignButton', 'Add captured elements to the Activity. Other activities remain; duplicate pairs are ignored.'),
    'select': ('SelectButton', 'Select resolved elements in Revit; does not zoom or change the captured buffer.'),
    'reassign': ('ReassignButton', 'Change only selected relationships to the target Activity. Add instead to keep both activities.'),
    'note': ('NoteButton', 'Set one note on all selected relationships. Empty text clears their notes.'),
    'remove': ('RemoveButton', 'Remove only selected relationships; native elements and their other mappings remain.'),
    'undo': ('UndoButton', 'Restore the last mapping or site edit in this session as a new saved revision; not Revit Undo.'),
}


def prerequisite(action, opened, target, captured, selected, undo, relationships, busy=False):
    if busy:
        return 'Wait for the current Revit request to finish.'
    if action in ('new', 'open', 'recover'):
        return ''
    if not opened:
        return 'Create or open a working file first.'
    if action in ('assign', 'reassign', 'actual') and not target:
        return 'Select an Activity in the WBS tree, not a WBS heading.'
    if action == 'assign' and not captured:
        return 'Select elements in Revit, then Capture Revit selection.'
    if action in ('select', 'reassign', 'note', 'remove') and not selected:
        return 'Select one or more relationship rows. Ctrl/Shift selects multiple rows.'
    if action == 'undo' and not undo:
        return 'No edit to undo in this session. Undo is cleared after reopening.'
    if action == 'export' and not relationships:
        return 'Add at least one relationship before exporting.'
    return ''
