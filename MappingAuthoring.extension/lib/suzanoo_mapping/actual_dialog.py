# -*- coding: utf-8 -*-
"""Modal field entry. Return a reviewed draft only, never write from WPF."""
from __future__ import unicode_literals
import os
from pyrevit import forms
from . import actuals, core
from .p6 import MappingError
from .presentation import label, stamp


def entry_text(value):
    """Convert WPF text before the strict portable contract. Never coerce stored data."""
    text = core.as_text(value).strip()
    for separator in ('‐', '‑', '–', '−', '－'):
        text = text.replace(separator, '-')
    # Pasted ISO dates can carry a direction mark or a zero-width space.
    for marker in ('\u200b', '\u200e', '\u200f', '\ufeff'):
        text = text.replace(marker, '')
    return text.strip()


def picked_day(date):
    return actuals.day('%04d-%02d-%02d' % (date.Year, date.Month, date.Day), 'Selected date')


class DayDialog(forms.WPFWindow):
    def __init__(self, owner, title, current):
        from System import DateTime
        forms.WPFWindow.__init__(self, os.path.join(os.path.dirname(__file__), 'calendar.xaml'))
        self.Owner = owner
        self.DayTitle.Text = title
        self.result = None
        try:
            seed = actuals.day(entry_text(current), title)
        except MappingError:
            seed = actuals.today()
        selected = DateTime(int(seed[:4]), int(seed[5:7]), int(seed[8:]))
        self.Picker.DisplayDate = selected
        self.Picker.SelectedDate = selected

    def on_today(self, sender, args):
        self.result = actuals.today()
        self.Close()

    def on_use(self, sender, args):
        date = self.Picker.SelectedDate
        if date is None:
            self.Notice.Text = 'Choose a day first.'
            return
        self.result = picked_day(date)
        self.Close()


class ActualDialog(forms.WPFWindow):
    def __init__(self, owner, state, activity, through, unresolved):
        forms.WPFWindow.__init__(self, os.path.join(os.path.dirname(__file__), 'actual.xaml'))
        self.Owner = owner
        self.state, self.activity, self.draft = state, activity, None
        key = activity['key']
        old = state.get('actuals', {}).get(key)
        self.old = old
        links = actuals.membership(state['relationships']).get(key, [])
        self.Heading.Text = '%s  |  %s' % (label(activity['Id']), label(activity['Name']))
        self.ScopeInfo.Text = '%s  ·  %d linked  ·  %d unresolved%s' % (
            actuals.describe(old), len(links), unresolved,
            '  ·  Review changed links' if links and actuals.needs_review(old, links) else '')
        if not links:
            self.ScopeInfo.Text = '%s  ·  Unlinked  ·  No element assigned. Site dates can be reported.' % actuals.describe(old)
        self.Heading.ToolTip = self.Heading.Text
        dates = activity['dates']
        values = [stamp(dates[k]) for k in (
            'StartDate', 'FinishDate', 'ActualStartDate', 'ActualFinishDate')]
        self.Imported.Text = 'P6 snapshot  ·  %s  ·  Read only\nCurrent   %s  →  %s\nActual     %s  →  %s' % (
            tuple([activity.get('Status') or 'Unknown'] + values))
        issue = actuals.source_issue(activity)
        if issue:
            self.Imported.Text += '\nReview: ' + issue
        self.Imported.ToolTip = self.Imported.Text
        self.StartDay.Text = (old or {}).get('start') or ''
        self.FinishDay.Text = (old or {}).get('finish') or ''
        self.ThroughDay.Text = through
        self.Complete.IsChecked = False
        self.SiteNote.Text = (old or {}).get('note', '')
        self.ResetReport.IsEnabled = bool(old)
        events = [e for e in reversed(state['history']) if e.get('activity_key') == key]
        self.LogText.Text = '\n'.join('r%d  %s  %s  %s\n%s  %s  %s' % (
            e['revision'], e['actor'], e['utc'], e['action'], actuals.describe(e['after']) +
            (' through ' + e['after']['through'] if e['after'] else ''),
            (e['after'] or {}).get('note', ''), e['reason']) for e in events) or 'No field history.'
        if state['format'] == core.WORK_FORMAT:
            self.SubmitReport.Content = 'Review and save a new copy…'

    def on_calendar(self, sender, args):
        field, title = {'start': (self.StartDay, 'Actual start'),
                        'finish': (self.FinishDay, 'Actual finish'),
                        'through': (self.ThroughDay, 'Reporting through')}[sender.Tag]
        try:
            picker = DayDialog(self, title, field.Text or self.ThroughDay.Text)
            picker.ShowDialog()
            if picker.result is not None:
                field.Text = picker.result
                self.Problem.Text = ''
        except Exception as exc:
            self.Problem.Text = 'Calendar unavailable. Type YYYY-MM-DD. %s' % core.as_text(exc)

    def on_clear_finish(self, sender, args):
        self.FinishDay.Text = ''
        self.Complete.IsChecked = False
        self.Problem.Text = ''

    def on_dates_changed(self, sender, args):
        if getattr(self, 'Complete', None) is not None:
            self.Complete.IsChecked = False
        if hasattr(self, 'Problem') and self.Problem is not None:
            self.Problem.Text = ''

    def on_cancel(self, sender, args):
        self.Close()

    def on_review(self, sender, args):
        try:
            reason = core.as_text(self.Reason.Text).strip()
            row = actuals.propose(self.state, self.activity, entry_text(self.StartDay.Text),
                                  entry_text(self.FinishDay.Text), entry_text(self.ThroughDay.Text),
                                  core.as_text(self.SiteNote.Text).strip(), reason, self.Complete.IsChecked,
                                  self.ResetReport.IsChecked)
            if row == self.old:
                raise MappingError('No changes. Cancel to close or edit a value.')
            self.draft = (row, reason)
        except MappingError as exc:
            self.Problem.Text = core.as_text(exc)
            for prefix, field in (('Actual start needs', self.StartDay),
                                  ('Actual finish needs', self.FinishDay),
                                  ('Reporting through needs', self.ThroughDay)):
                if self.Problem.Text.startswith(prefix):
                    self.Problem.Text += ' Received ' + ' '.join(
                        'U+%04X' % ord(c) for c in entry_text(field.Text)[:14])
                    break
            return
        self.Close()
