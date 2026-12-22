# -*- coding: utf-8 -*-
"""HELP-01: genuine state/file assertions, explicit WPF/Revit mocks, no desktop claim."""
import ast
import copy
import io
import contextlib
from pathlib import Path
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import test_mapping as fixtures
import test_revit_boundary as boundary
from suzanoo_mapping import ui, core, p6, storage, guidance, feedback


class HelpContentTests(unittest.TestCase):
    def test_canonical_offline_guide_and_all_topics(self):
        topics = guidance.guide_topics()
        self.assertEqual(['Create New Mapping', 'Open, Continue & Edit', 'P6 Schedule Changed',
                          'Validate & Export', 'Files, Recovery & Messages', 'Actual Progress'], [t for t, body in topics])
        text = '\n'.join(body for t, body in topics)
        for required in ('.mapping.json', '.exchange.json', 'captured', 'Undo', '.bak', 'งานเทเสาชั้น 1', 'unsupported'):
            self.assertIn(required, text)
        self.assertEqual(1, len(list((fixtures.ROOT / 'MappingAuthoring.extension').rglob('USER_GUIDE.txt'))))

    def test_help_topics_select_and_close_without_mapping(self):
        owner = object(); window = ui.HelpWindow(owner)
        self.assertIs(owner, window.Owner)
        self.assertIn('Prepare a saved', window.GuideText.Text)
        window.Topics.SelectedIndex = 2; window.on_topic(None, None)
        self.assertIn('does NOT update', window.GuideText.Text)
        window.on_close_help(None, None); self.assertTrue(window.was_closed)

    def test_xaml_handlers_and_command_controls_are_complete(self):
        lib = fixtures.LIB / 'suzanoo_mapping'
        methods = {n.name for n in ast.walk(ast.parse((lib / 'ui.py').read_text(encoding='utf-8')))
                   if isinstance(n, ast.FunctionDef)}
        root = ET.parse(lib / 'window.xaml').getroot()
        names = {n.get('{http://schemas.microsoft.com/winfx/2006/xaml}Name') for n in root.iter()}
        self.assertTrue(all(name in names for name, helptext in guidance.COMMANDS.values()))
        for filename in ('window.xaml', 'help.xaml'):
            for node in ET.parse(lib / filename).iter():
                for key in ('Click', 'TextChanged', 'SelectionChanged', 'SelectedItemChanged', 'Checked', 'Unchecked'):
                    if node.get(key): self.assertIn(node.get(key), methods)
        workspace = next(n for n in root.iter() if n.get('{http://schemas.microsoft.com/winfx/2006/xaml}Name') == 'Workspace')
        self.assertFalse(any(n.get('Click') == 'on_help' for n in workspace.iter()))


class HelpFlowTests(unittest.TestCase):
    setUp = boundary.UIFlowTests.setUp
    tearDown = boundary.UIFlowTests.tearDown
    perform = boundary.UIFlowTests.perform
    capture_add = boundary.UIFlowTests.capture_add
    bytes = boundary.UIFlowTests.bytes

    @classmethod
    def setUpClass(cls): cls.sched = fixtures.schedule()

    def execute(self, action, target=None):
        if target is not None: self.window.target = target
        self.window.submit(action)
        self.assertIsNotNone(self.handler.pending)
        with contextlib.redirect_stdout(io.StringIO()): self.handler.Execute(self.app)
        self.assertIsNone(self.handler.pending)
        self.assertTrue(self.window.Workspace.IsEnabled)

    def select_rows(self, ids):
        self.window.refresh()
        for row in self.window.Relationships.Items: row.IsSelected = row.Tag in ids
        self.window.on_relationship_selection(None, None)

    def test_no_work_states_and_help_do_not_write_or_submit(self):
        self.perform('close'); self.window.refresh()
        for action, (name, text) in guidance.COMMANDS.items():
            self.assertEqual(action in ('new', 'open', 'recover'), getattr(self.window, name).IsEnabled, action)
        before = Path(self.path).read_bytes()
        self.window.on_help(None, None)
        self.assertEqual(before, Path(self.path).read_bytes()); self.event.Raise.assert_not_called()
        self.assertIsNone(self.window.store)

    def test_help_preserves_open_work_capture_target_undo(self):
        self.capture_add(self.a); self.window.target = self.b
        before = self.bytes(); captured = copy.deepcopy(self.window.captured); undo = self.window.store.undo_state
        self.window.on_help(None, None)
        self.assertEqual(before, self.bytes()); self.assertEqual(captured, self.window.captured)
        self.assertEqual(self.b, self.window.target); self.assertIs(undo, self.window.store.undo_state)
        self.event.Raise.assert_not_called()

    def test_missing_guide_reports_install_action_without_submitting(self):
        before = self.bytes()
        with patch.object(guidance, 'GUIDE_PATH', str(Path(self.tmp.name) / 'missing.txt')):
            with contextlib.redirect_stdout(io.StringIO()): self.window.on_help(None, None)
        self.assertIn('Reinstall', self.window.Messages.Text)
        self.assertTrue(self.window.DetailsButton.IsEnabled); self.assertEqual(before, self.bytes())
        self.event.Raise.assert_not_called()

    def test_target_capture_row_prerequisites_and_counts(self):
        self.window.refresh()
        self.assertFalse(self.window.AssignButton.IsEnabled); self.assertFalse(self.window.RemoveButton.IsEnabled)
        self.assertFalse(self.window.UndoButton.IsEnabled); self.assertFalse(self.window.ExportButton.IsEnabled)
        self.window.target = self.a; self.window.update_controls()
        self.assertIn('Capture', self.window.AssignButton.ToolTip)
        self.sel.ids = [boundary.Id(1), boundary.Id(2)]; self.perform('capture'); self.window.update_controls()
        self.assertTrue(self.window.AssignButton.IsEnabled)
        self.execute('assign'); self.assertTrue(self.window.UndoButton.IsEnabled)
        rid = self.window.store.state['relationships'][0]['id']; self.select_rows([rid])
        self.assertTrue(self.window.RemoveButton.IsEnabled); self.assertTrue(self.window.ReassignButton.IsEnabled)
        self.assertIn('1 selected', self.window.ReviewStatus.Text)
        self.window.target = None; self.window.update_controls()
        self.assertFalse(self.window.ReassignButton.IsEnabled); self.assertTrue(self.window.NoteButton.IsEnabled)
        self.assertIn('auto-save', self.window.Summary.Text)
        self.assertIn('comparison never updates', self.window.SnapshotStatus.Text)

    def test_prerequisite_rejection_never_queues_revit(self):
        self.window.submit('assign')
        self.assertIsNone(self.handler.pending); self.event.Raise.assert_not_called()
        self.assertIn('ACTION REQUIRED', self.window.Messages.Text)

    def test_empty_filtered_review_and_clear_leave_saved_pairs(self):
        self.capture_add(self.a); self.window.target = None
        self.window.OnlyActivity.IsChecked = True; self.window.refresh(); before = self.bytes()
        self.assertIn('0 visible / 2 saved', self.window.ReviewStatus.Text)
        self.assertTrue(self.window.OnlyActivity.IsEnabled)  # can uncheck stale filter
        self.window.on_clear_filters(None, None)
        self.assertIn('2 visible / 2 saved', self.window.ReviewStatus.Text)
        self.assertIn('Filters: none', self.window.ReviewStatus.Text); self.assertEqual(before, self.bytes())

    def test_source_equal_and_different_have_no_crash_alert_or_migration(self):
        self.capture_add(self.a); before = self.bytes(); undo = self.window.store.undo_state
        for data, expected in ((fixtures.SOURCE.read_bytes(), 'matches'),
                               (fixtures.SOURCE.read_bytes() + b'\n', 'SOURCE DIFFERENT')):
            path = Path(self.tmp.name) / 'renamed.xml'; path.write_bytes(data)
            boundary.forms.pick_file.return_value = str(path); boundary.forms.alert.reset_mock()
            self.execute('source')
            self.assertIn(expected, self.window.Messages.Text); boundary.forms.alert.assert_not_called()
            self.assertEqual(before, self.bytes()); self.assertIs(undo, self.window.store.undo_state)
        self.execute('validate'); self.assertIn('verified on disk', self.window.Messages.Text)

    def test_source_date_name_id_wbs_add_delete_changes_all_preserve_snapshot(self):
        self.capture_add(self.a); before = self.bytes(); state = copy.deepcopy(self.window.store.state)
        ns = '{' + p6.NAMESPACE + '}'
        for case in ('date', 'name', 'id', 'wbs', 'add', 'delete'):
            root = ET.fromstring(fixtures.SOURCE.read_bytes()); project = root.find(ns + 'Project'); act = project.find(ns + 'Activity')
            if case == 'date': act.find(ns + 'StartDate').text = '2026-10-01T08:00:00'
            if case == 'name': act.find(ns + 'Name').text = 'เปลี่ยนชื่อ'
            if case == 'id': act.find(ns + 'Id').text = 'renamed'
            if case == 'wbs': project.find(ns + 'WBS').find(ns + 'Name').text = 'different'
            if case == 'add': project.append(copy.deepcopy(act))
            if case == 'delete': project.remove(act)
            path = Path(self.tmp.name) / 'changed.xml'; path.write_bytes(ET.tostring(root, encoding='utf-8'))
            boundary.forms.pick_file.return_value = str(path); self.execute('source')
            self.assertIn('SOURCE DIFFERENT', self.window.Messages.Text)
            self.assertEqual(before, self.bytes()); self.assertEqual(state, self.window.store.state)

    def test_source_cancel_and_invalid_profile_are_distinct(self):
        before = self.bytes(); self.execute('source'); self.assertIn('Canceled', self.window.Messages.Text)
        path = Path(self.tmp.name) / 'invalid.xml'; path.write_text('<Other/>', encoding='utf-8')
        boundary.forms.pick_file.return_value = str(path); boundary.forms.alert.reset_mock()
        self.execute('source'); self.assertIn('SOURCE NOT ACCEPTED', self.window.Messages.Text)
        self.assertNotIn('Traceback', self.window.diagnostics); boundary.forms.alert.assert_not_called()
        self.assertEqual(before, self.bytes())

    def test_picker_cancellations_explicit_and_previous_store_preserved(self):
        before = self.bytes(); current = self.window.store
        for action in ('new', 'open', 'recover', 'source'):
            boundary.forms.pick_file.return_value = None; self.execute(action)
            self.assertIn('Canceled', self.window.Messages.Text)
            self.assertIs(current, self.window.store); self.assertEqual(before, self.bytes())

    def test_confirmation_cancel_does_not_commit(self):
        self.sel.ids = [boundary.Id(1)]; self.perform('capture'); before = self.bytes()
        boundary.forms.alert.return_value = False; self.execute('assign', self.a)
        self.assertIn('Canceled', self.window.Messages.Text); self.assertEqual(before, self.bytes())

    def test_date_reasons_exposed_but_exchange_still_allowed(self):
        state = core.new_work(fixtures.document(), copy.deepcopy(self.sched), 'tester')
        state['schedule']['activities'][0]['dates']['StartDate'] = {'state': 'missing', 'value': None}
        other = str(Path(self.tmp.name) / 'dates.mapping.json')
        self.window.attach(storage.WorkingStore.create(other, state), self.doc)
        self.capture_add(self.a); self.execute('validate')
        self.assertIn('Activity A100', self.window.Messages.Text); self.assertIn('incomplete', self.window.Messages.Text)
        self.assertIn('Time-ready: False', self.window.Messages.Text)
        output = str(Path(self.tmp.name) / 'dates.exchange.json'); boundary.forms.save_file.return_value = output
        self.execute('export'); data, unused = storage.read(output)
        self.assertFalse(data['validation']['time_ready']); core.validate_exchange(data)

    def test_missing_native_reason_blocks_export_without_deleting_pairs(self):
        self.capture_add(self.a); before = self.bytes(); self.doc.rows.pop('e1')
        self.execute('validate'); self.assertIn('Original UniqueId', self.window.Messages.Text)
        self.execute('export'); self.assertIn('EXPORT BLOCKED', self.window.Messages.Text)
        self.assertEqual(before, self.bytes()); boundary.forms.save_file.assert_not_called()

    def test_precommit_replace_failure_reports_verified_previous_bytes(self):
        self.capture_add(self.a); before = self.bytes(); revision = self.window.store.state['revision']
        with patch.object(storage, '_replace', side_effect=IOError('disk unavailable')):
            self.execute('assign', self.b)
        self.assertIn('previous saved bytes are verified unchanged', self.window.Messages.Text)
        self.assertEqual(before, self.bytes()); self.assertEqual(revision, self.window.store.state['revision'])
        self.assertTrue(self.window.DetailsButton.IsEnabled)

    def test_unknown_publication_outcome_never_claims_rollback(self):
        self.capture_add(self.a); before = self.bytes(); original = storage._replace
        def publish_then_raise(temp, path):
            original(temp, path); raise IOError('lost acknowledgement')
        with patch.object(storage, '_replace', side_effect=publish_then_raise):
            self.execute('assign', self.b)
        self.assertNotEqual(before, self.bytes())
        self.assertIn('outcome could not be confirmed', self.window.Messages.Text)
        self.assertNotIn('verified unchanged', self.window.Messages.Text)
        data, unused = storage.read(self.path); self.assertEqual(4, len(data['relationships']))

    def test_unreadable_failed_commit_outcome_remains_unknown(self):
        op = feedback.Operation('assign', self.window.store)
        op.writing(self.path, 'work', self.window.store.digest)
        with patch.object(storage, 'read', side_effect=IOError('cannot verify')):
            result = op.outcome(self.window.store)
        self.assertIn('could not be confirmed', result); self.assertIn('Do not overwrite or retry blindly', result)

    def test_postcommit_reconcile_failure_reports_saved_revision_and_reopens(self):
        self.capture_add(self.a); before = self.window.store.state['revision']
        with patch.object(self.window, 'reconcile', side_effect=RuntimeError('API failure')):
            self.execute('assign', self.b)
        self.assertIn('Mapping was saved as revision %s' % (before+1), self.window.Messages.Text)
        self.assertIn('API failure', self.window.diagnostics)
        self.perform('close'); boundary.forms.pick_file.return_value = self.path; self.perform('open')
        self.assertEqual(4, len(self.window.store.state['relationships']))

    def test_postcommit_refresh_failure_is_not_rollback(self):
        self.capture_add(self.a)
        with patch.object(self.window, 'refresh', side_effect=RuntimeError('WPF refresh failure')):
            self.execute('assign', self.b)
        self.assertIn('DISPLAY CHECK FAILED', self.window.Messages.Text)
        self.assertIn('Mapping was saved as revision 2', self.window.Messages.Text)
        self.assertEqual(4, len(storage.read(self.path)[0]['relationships']))

    def test_operation_and_refresh_failure_show_only_one_failure_modal(self):
        self.capture_add(self.a); boundary.forms.alert.reset_mock()
        with patch.object(self.window, 'reconcile', side_effect=RuntimeError('API failure')):
            with patch.object(self.window, 'refresh', side_effect=RuntimeError('WPF failure')):
                self.execute('assign', self.b)
        warnings = [c for c in boundary.forms.alert.call_args_list if c.kwargs.get('warn_icon')]
        self.assertEqual(1, len(warnings)); self.assertIn('Additional display failure', self.window.Messages.Text)
        self.assertIn('API failure', self.window.diagnostics); self.assertIn('WPF failure', self.window.diagnostics)

    def test_postattach_open_failure_names_new_active_work(self):
        other = str(Path(self.tmp.name) / 'other.mapping.json')
        store = storage.WorkingStore.create(other, core.new_work(fixtures.document(), self.sched, 'tester')); store.close()
        before = Path(other).read_bytes(); previous = self.window.store
        boundary.forms.pick_file.return_value = other
        with patch.object(self.window, 'reconcile', side_effect=RuntimeError('open recheck failed')):
            self.execute('open')
        self.assertIsNone(previous.lock.handle); self.assertEqual(other, self.window.store.path)
        self.assertIn('Active work is now: '+other, self.window.Messages.Text)
        self.assertIn('No mapping or exchange write was attempted', self.window.Messages.Text)
        self.assertEqual(before, Path(other).read_bytes())

    def test_postattach_new_failure_reports_created_file(self):
        output = str(Path(self.tmp.name) / 'new.mapping.json')
        boundary.forms.pick_file.return_value = str(fixtures.SOURCE)
        boundary.forms.SelectFromList.show.side_effect = lambda values, **kw: values[0]
        boundary.forms.save_file.return_value = output
        with patch.object(self.window, 'reconcile', side_effect=RuntimeError('new recheck failed')):
            self.execute('new')
        self.assertEqual(output, self.window.store.path); core.validate(storage.read(output)[0])
        self.assertIn('Mapping was saved as revision 0', self.window.Messages.Text)
        self.assertIn('Active work is now', self.window.Messages.Text)

    def test_postattach_recover_failure_retains_original_and_names_recovered(self):
        self.capture_add(self.a); self.capture_add(self.b); before = self.bytes()
        output = str(Path(self.tmp.name) / 'recovered.mapping.json')
        boundary.forms.pick_file.return_value = self.path+'.bak'; boundary.forms.save_file.return_value = output
        with patch.object(self.window, 'reconcile', side_effect=RuntimeError('recovery recheck failed')):
            self.execute('recover')
        self.assertEqual(before, Path(self.path).read_bytes())
        self.assertEqual(output, self.window.store.path); self.assertIn('Mapping was saved', self.window.Messages.Text)
        self.assertEqual(2, len(storage.read(output)[0]['relationships']))

    def test_export_existing_file_refused_and_cancel_explicit(self):
        self.capture_add(self.a); before = self.bytes(); output = Path(self.tmp.name)/'export.json'; output.write_text('keep',encoding='utf-8')
        boundary.forms.save_file.return_value = str(output); self.execute('export')
        self.assertIn('Destination already exists', self.window.Messages.Text)
        self.assertEqual('keep', output.read_text(encoding='utf-8')); self.assertEqual(before, self.bytes())
        boundary.forms.save_file.return_value = None; self.execute('export')
        self.assertIn('Canceled', self.window.Messages.Text); self.assertEqual(before, self.bytes())

    def test_export_then_display_failure_reports_written_output(self):
        self.capture_add(self.a); before = self.bytes(); output = str(Path(self.tmp.name)/'export.json')
        boundary.forms.save_file.return_value = output
        with patch.object(self.window, 'refresh', side_effect=RuntimeError('refresh failed')):
            self.execute('export')
        self.assertIn('Exchange was written: '+output, self.window.Messages.Text)
        core.validate_exchange(storage.read(output)[0]); self.assertEqual(before, self.bytes())

    def test_many_to_many_undo_reopen_and_states(self):
        self.capture_add(self.a); self.execute('assign', self.b)
        self.assertEqual(4, len(self.window.store.state['relationships']))
        self.execute('undo'); self.assertEqual(2, len(self.window.store.state['relationships']))
        self.assertFalse(self.window.UndoButton.IsEnabled)
        self.execute('close'); boundary.forms.pick_file.return_value = self.path; self.execute('open')
        self.assertEqual(2, len(self.window.store.state['relationships']))
        self.assertFalse(self.window.AssignButton.IsEnabled); self.assertFalse(self.window.UndoButton.IsEnabled)
        self.assertEqual([], self.window.captured)

    def test_unreadable_source_reports_file_failure_without_write(self):
        before = self.bytes()
        boundary.forms.pick_file.return_value = str(Path(self.tmp.name)/'not-present.xml')
        self.execute('source')
        self.assertIn('FILE OPERATION FAILED', self.window.Messages.Text)
        self.assertIn('No mapping or exchange write was attempted', self.window.Messages.Text)
        self.assertEqual(before, self.bytes())

    def test_invalid_open_failure_keeps_previous_active_file(self):
        previous = self.window.store; before = self.bytes()
        path = Path(self.tmp.name)/'invalid.json'; path.write_text('{}', encoding='utf-8')
        boundary.forms.pick_file.return_value = str(path); self.execute('open')
        self.assertIs(previous, self.window.store); self.assertEqual(before, self.bytes())
        self.assertNotIn('Active work is now', self.window.Messages.Text)
        self.assertIn('ACTION NOT COMPLETED', self.window.Messages.Text)

    def test_unexpected_request_submission_retains_diagnostics(self):
        before = self.bytes(); self.event.Raise.side_effect = RuntimeError('event unavailable')
        with contextlib.redirect_stdout(io.StringIO()): self.window.submit('capture')
        self.assertIsNone(self.handler.pending); self.assertTrue(self.window.Workspace.IsEnabled)
        self.assertIn('UNEXPECTED TECHNICAL FAILURE', self.window.Messages.Text)
        self.assertIn('event unavailable', self.window.diagnostics); self.assertEqual(before, self.bytes())

    def test_export_publication_failure_reports_uncertainty(self):
        self.capture_add(self.a); before = self.bytes()
        output = str(Path(self.tmp.name)/'uncertain.exchange.json')
        boundary.forms.save_file.return_value = output; original = storage.write_new
        def publish_then_raise(path, data):
            original(path, data); raise IOError('export acknowledgement lost')
        with patch.object(storage, 'write_new', side_effect=publish_then_raise): self.execute('export')
        self.assertIn('outcome could not be confirmed', self.window.Messages.Text)
        self.assertTrue(Path(output).is_file()); core.validate_exchange(storage.read(output)[0])
        self.assertEqual(before, self.bytes())


if __name__ == '__main__': unittest.main()
