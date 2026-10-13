# -*- coding: utf-8 -*-
"""Transient operation evidence; never alters storage or a mapping schema."""
from __future__ import unicode_literals
from . import storage


class Operation(object):
    def __init__(self, action, store):
        self.action = action
        self.before_store = store
        self.write_path = None
        self.write_kind = None
        self.before_digest = None
        self.written = False
        self.saved_revision = None
        self.attached = False
        self.phase = 'preconditions'

    def writing(self, path, kind, digest=None):
        self.phase = 'write'
        self.write_path, self.write_kind = path, kind
        self.before_digest = digest

    def published(self, revision=None):
        self.written = True
        self.saved_revision = revision
        self.phase = 'after write'

    def outcome(self, store):
        """Only assert rollback/success when evidence supports it. Read-only check.

        A write that raised may nevertheless have reached publication. Never
        infer failure solely from unchanged in-memory state or an exception.
        """
        if self.written:
            if self.write_kind == 'exchange':
                result = 'Exchange was written: %s.' % self.write_path
            else:
                result = 'Mapping was saved as revision %s: %s.' % (self.saved_revision, self.write_path)
            result += ' Do not repeat the edit blindly. Verify the saved file before continuing.'
        elif self.write_path:
            if self.before_digest:
                try:
                    unused, digest = storage.read(self.write_path)
                    if digest == self.before_digest:
                        return ('The write did not publish a new working revision; the previous saved bytes are verified unchanged. '
                                'Resolve the cause before retrying.')
                except Exception:
                    pass
            result = ('The file-write outcome could not be confirmed: %s. Preserve the file; '
                      'close and inspect/reopen it before retrying. Do not overwrite or retry blindly.' % self.write_path)
        else:
            result = 'No mapping or exchange write was attempted by this operation.'
        if self.attached or (store is not None and store is not self.before_store):
            result += '\nActive work is now: %s. The previous work may already be closed.' % store.path
        return result


def validation_text(report, revision):
    lines = ['Saved revision %d verified on disk. %d relationships / %d referenced elements / %d unresolved.' % (
        revision, report['relationship_count'], report['element_count'], len(report['issues'])),
        'Relationship-valid: %s | Time-ready: %s' % (report['relationship_valid'], report['time_ready'])]
    for issue in report['issues']:
        lines.append('Element %s: %s — %s' % (issue['element_uid'], issue['status'], issue.get('reason', '')))
    for issue in report['date_issues']:
        lines.append('Activity %s: %s' % (issue['activity'], '; '.join(issue['issues'])))
    if not report['relationship_count']:
        lines.append('No relationships yet. Assign elements before exporting.')
    if report['issues']:
        lines.append('Open the correct host and review affected relationships. Do not remove mappings just to pass validation.')
    if report['date_issues']:
        lines.append('Relationship export may proceed with time_ready=false. Source comparison cannot refresh dates.')
    lines.append('Uses the stored schedule snapshot; latest P6 data, engineering correctness and geometry correspondence are not checked.')
    return '\n'.join(lines)
