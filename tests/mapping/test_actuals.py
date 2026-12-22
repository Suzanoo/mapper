# -*- coding: utf-8 -*-
"""ACT-01 contract tests with synthetic XML, real temp files and fake native APIs."""
import ast
from copy import deepcopy
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import test_mapping as fx
import test_revit_boundary as mock
import test_help01 as help01
from suzanoo_mapping import core, storage, actuals, ui, activity_tree
from suzanoo_mapping.actual_dialog import ActualDialog
from suzanoo_mapping.p6 import MappingError

START = '2024-02-29'
END = '2024-03-02'


class Dates(unittest.TestCase):
    def setUp(self):
        self.state = core.new_work(fx.document(), fx.schedule(), 'test')
        self.a, self.b, self.c = self.state['schedule']['activities']
        self.state, _ = core.assign(self.state, [fx.element()], self.a['key'])

    def draft(self, **kw):
        default = dict(state=self.state, activity=self.a, start=START, finish=None,
                       through=END, note='พื้นที่ A', reason='', confirmed=False)
        default.update(kw)
        return actuals.propose(**default)

    def test_gregorian_day(self):
        for bad in ('2023-02-29', '2024-2-09', '02/09/2024', '2024-02-29T00:00:00',
                    '0000-01-01', None, False, '2024-02-29\n'):
            with self.subTest(day=bad), self.assertRaises(MappingError):
                self.draft(start=bad)
        self.assertEqual(START, self.draft()['start'])

    def test_cutoff_and_future(self):
        for through in ('2024-02-28', '9999-12-31', ''):
            with self.assertRaises(MappingError): self.draft(through=through)
        with self.assertRaises(MappingError): self.draft(finish=END, through=START, confirmed=True)

    def test_finish_confirmation_and_order(self):
        for args in [dict(start='', finish=END), dict(finish=END),
                     dict(finish='2024-02-28', confirmed=True),dict(confirmed=True)]:
            with self.assertRaises(MappingError): self.draft(**args)
        self.assertEqual('Finished', actuals.status(self.draft(finish=START, confirmed=True)))
        self.assertEqual('In progress', actuals.status(self.draft()))
        self.assertEqual('No field report', actuals.status(None))

    def test_unsupported_types_and_eligible_unlinked(self):
        self.assertEqual(START, self.draft(activity=self.c)['start'])
        for kind in ['Start Milestone','Finish Milestone','Level of Effort',None]:
            self.a['Type'] = kind
            with self.assertRaises(MappingError): self.draft()
        self.a['Type'] = 'Resource Dependent'
        self.assertEqual(START, self.draft()['start'])

    def test_imported_dates_never_inherited(self):
        self.a['Status'] = 'In Progress'
        self.a['dates']['ActualStartDate'] = dict(state='value',value=START+'T23:00:00-05:00')
        before = deepcopy(self.a)
        self.assertEqual(START, self.draft()['start'])
        with self.assertRaises(MappingError): self.draft(start=END)
        with self.assertRaises(MappingError): self.draft(start='', finish=END, confirmed=True)
        self.draft(start=END,reason='log')
        self.assertEqual(before,self.a)

    def test_bounded_notes(self):
        with self.assertRaises(MappingError): self.draft(note='a'*2001)
        with self.assertRaises(MappingError): self.draft(reason='x'*1001)

    def test_wpf_contract(self):
        directory = fx.LIB/'suzanoo_mapping'
        tree = ET.parse(directory/'actual.xaml')
        names = [n.get('{http://schemas.microsoft.com/winfx/2006/xaml}Name') for n in tree.iter()]
        for node in tree.iter():
            for event in ('Click', 'TextChanged'):
                if event in node.attrib:
                    self.assertTrue(callable(getattr(ActualDialog,node.get(event))))
        for name in ('SubmitReport','StartDay','FinishDay','Complete','SiteNote','Reason',
                     'ResetReport','Heading','LogText','Problem','Imported','ScopeInfo','ThroughDay'):
            self.assertEqual(1,names.count(name))
        source = ast.parse((directory/'actuals.py').read_text(encoding='utf-8'))
        self.assertFalse(any('Revit' in str(getattr(n,'module','')) for n in ast.walk(source)))


class Workflow(unittest.TestCase):
    setUp = mock.UIFlowTests.setUp
    tearDown = mock.UIFlowTests.tearDown
    perform = mock.UIFlowTests.perform
    capture_add = mock.UIFlowTests.capture_add
    execute = help01.HelpFlowTests.execute
    bytes = mock.UIFlowTests.bytes

    @classmethod
    def setUpClass(cls): cls.sched = fx.schedule()

    def prepare(self):
        self.capture_add(self.a)
        self.sel.ids = [mock.Id(1)]
        self.perform('capture')
        self.perform('assign',target=self.b)
        self.original = self.bytes()
        self.orig_state = deepcopy(self.window.store.state)
        self.dest = Path(self.tmp.name)/'site.mapping.json'
        self.out = Path(self.tmp.name)/'site.progress.json'
        mock.forms.save_file.return_value = str(self.dest)

    def entry(self, finish='', reason='', reset=False, start=START, target=None, confirm=None, note='หน้างาน'):
        def edit(d):
            d.StartDay.Text = start
            d.FinishDay.Text = finish
            d.ThroughDay.Text = END
            d.SiteNote.Text = note
            d.Reason.Text = reason
            d.Complete.IsChecked = bool(finish) if confirm is None else confirm
            d.ResetReport.IsChecked = reset
            d.on_review(None,None)
            self.dialog = d
        with patch.object(ActualDialog,'ShowDialog',edit):
            self.execute('actual',target or self.a)

    def first(self):
        self.prepare()
        self.entry()
        self.assertEqual(str(self.dest), self.window.store.path, self.window.Messages.Text)
        self.assertEqual('',self.dialog.Problem.Text)
        self.assertEqual(self.original,self.bytes())
        core.validate(self.window.store.state)

    def export(self):
        mock.forms.save_file.return_value = str(self.out)
        self.execute('progress')
        self.assertTrue(self.out.exists(),self.window.Messages.Text)
        return storage.read(str(self.out))[0]

    def test_first_copy_and_same_activity_only(self):
        self.first()
        s=self.window.store.state
        self.assertEqual(self.orig_state['working_id'],s['parent_work']['working_id'])
        self.assertNotEqual(s['working_id'], self.orig_state['working_id'])
        for k in ('schedule','model','elements','relationships'):
            self.assertEqual(self.orig_state[k],s[k])
        self.assertEqual([self.a],list(s['actuals']))
        self.assertEqual(self.a,self.window.target)
        self.assertFalse(self.doc.IsModified)
        self.assertEqual(3,len(s['relationships']))
        self.assertEqual(s,storage.read(str(self.dest))[0])

    def test_cancel_and_existing_destination(self):
        self.prepare()
        self.execute('actual',self.a)
        self.assertFalse(self.dest.exists())
        mock.forms.alert.return_value=False
        self.entry()
        self.assertFalse(self.dest.exists())
        mock.forms.alert.return_value=True
        mock.forms.save_file.return_value=None
        self.entry()
        self.assertFalse(self.dest.exists())
        mock.forms.save_file.return_value=self.path
        self.entry()
        self.assertIn('already exists',self.window.Messages.Text)
        self.assertEqual(self.original,self.bytes())

    def test_dialog_validation_and_noop(self):
        self.first()
        before=self.dest.read_bytes()
        for kw in [dict(finish=END,confirm=False),dict(finish='2024-01-01'),
                   dict(start=END),dict(reset=True),dict()]:
            self.entry(**kw)
            self.assertTrue(self.dialog.Problem.Text)
            self.assertEqual(before,self.dest.read_bytes())

    def test_undo_first_report(self):
        self.first()
        self.execute('undo')
        s=self.window.store.state
        self.assertEqual({},s['actuals'])
        self.assertEqual('undo-last-batch',s['history'][-1]['action'])
        self.assertEqual([],self.export()['reports'])
        self.assertEqual(self.original,self.bytes())

    def test_backfill_same_day_and_two_reports(self):
        self.prepare()
        self.entry(finish=START)
        self.entry(target=self.b)
        self.assertEqual(['Finished','In progress'],[r['status'] for r in self.export()['reports']])

    def test_correction_withdrawal_and_undo(self):
        self.first()
        self.entry(finish=END)
        self.entry(reason='withdraw finish')
        self.assertIsNone(self.window.store.state['actuals'][self.a]['finish'])
        self.entry(reason='typo',start=END)
        self.entry(reason='wrong activity',reset=True)
        self.assertEqual({},self.window.store.state['actuals'])
        self.execute('undo')
        s=self.window.store.state
        self.assertEqual(END,s['actuals'][self.a]['start'])
        self.assertEqual('wrong activity',s['history'][-2]['reason'])
        core.validate(s)

    def test_reopen_and_recover(self):
        self.first()
        self.entry(finish=END)
        self.perform('close')
        mock.forms.pick_file.return_value=str(self.dest)
        self.execute('open')
        self.assertEqual(END,self.window.store.state['actuals'][self.a]['finish'])
        mock.forms.pick_file.return_value=str(self.dest)+'.bak'
        mock.forms.save_file.return_value=str(self.dest.parent/'recovered.mapping.json')
        self.execute('recover')
        self.assertIsNone(self.window.store.state['actuals'][self.a]['finish'])
        self.assertEqual(self.original,self.bytes())

    def test_reassignment_and_mapping_undo(self):
        self.first()
        rid=self.window.store.state['relationships'][0]['id']
        self.perform('reassign',[rid],self.c)
        self.assertTrue(self.export()['reports'][0]['scope_review'])
        self.assertNotIn(self.c,self.window.store.state['actuals'])
        self.execute('undo')
        self.out=self.out.with_name('other.json')
        self.assertFalse(self.export()['reports'][0]['scope_review'])

    def test_unlinked_report_can_finish(self):
        self.first()
        self.perform('remove',[r['id'] for r in self.window.store.state['relationships']])
        self.entry(finish=END)
        self.assertEqual('',self.dialog.Problem.Text)
        self.assertEqual(END,self.window.store.state['actuals'][self.a]['finish'])
        data=self.export()
        self.assertTrue(data['reports'][0]['scope_review'])
        self.assertEqual([],data['mapping']['relationships'])
        self.assertFalse(data['mapping']['validation']['time_ready'])

    def test_status_filters_and_scope_reconfirmation(self):
        self.first()
        self.window.ReportFilter.SelectedIndex=2
        self.window.fill_activities()
        self.assertEqual(self.a,self.window.target)
        self.window.ReportFilter.SelectedIndex=3
        self.window.fill_activities()
        self.assertIsNone(self.window.target)
        self.window.ReportFilter.SelectedIndex=0
        self.perform('remove',[self.window.store.state['relationships'][0]['id']])
        self.window.ReportFilter.SelectedIndex=5
        self.window.fill_activities()
        self.assertIn('1 / 3',self.window.TreeStatus.Text)
        self.entry()
        self.assertEqual(0,self.window.ReportFilter.SelectedIndex)
        self.assertEqual(self.a,self.window.target)
        self.window.ReportFilter.SelectedIndex=5
        self.window.fill_activities()
        self.assertIn('0 / 3',self.window.TreeStatus.Text)
        self.assertFalse(self.export()['reports'][0]['scope_review'])

    def test_unresolved_export_blocked(self):
        self.first()
        del self.doc.rows['e1']
        mock.forms.save_file.return_value=str(self.out)
        self.execute('progress')
        self.assertIn('EXPORT BLOCKED',self.window.Messages.Text)
        self.assertFalse(self.out.exists())

    def test_legacy_and_progress_interop(self):
        self.first()
        self.entry(finish=END)
        before=self.dest.read_bytes()
        data=self.export()
        self.assertEqual('หน้างาน', data['reports'][0]['note'])
        self.assertEqual(self.sched,data['mapping']['schedule'])
        self.assertNotIn('path',data['mapping']['model']['native_revision'])
        cli=fx.ROOT/'tools'/'validate_mapping_exchange.py'
        result=subprocess.run([sys.executable,str(cli),str(self.out)],capture_output=True)
        self.assertEqual(0,result.returncode,result.stderr)
        legacy=self.out.with_name('legacy.json')
        mock.forms.save_file.return_value=str(legacy)
        self.execute('export')
        old=storage.read(str(legacy))[0]
        core.validate_exchange(old)
        self.assertNotIn('reports',old)
        self.assertEqual(data['mapping']['origin'],old['origin'])
        self.assertEqual(before,self.dest.read_bytes())
        self.assertEqual(self.original,self.bytes())

    def test_bad_exchanges(self):
        self.first()
        data=self.export()
        for mutation in [lambda d:d['reports'].append(d['reports'][0]),
                         lambda d:d['reports'][0].update(activity_key='wrong'),
                         lambda d:d['reports'][0].update(finish='2023-01-01'),
                         lambda d:d['reports'][0].update(status='Finished'),
                         lambda d:d['reports'][0].update(scope_review=True),
                         lambda d:d.update(precision='second'),
                         lambda d:d['mapping']['origin'].update(model_key='wrong')]:
            bad=deepcopy(data)
            mutation(bad)
            with self.assertRaises(MappingError):core.validate_progress(bad)

    def test_bad_history_and_state(self):
        self.first()
        for mutation in [lambda d:d['actuals'].clear(),
                         lambda d:d['history'][-1].update(before='bad'),
                         lambda d:d['history'][-1].update(activity_key=self.b),
                         lambda d:d['actuals'][self.a].update(through='bad'),
                         lambda d:d.update(format=core.WORK_FORMAT),
                         lambda d:d['parent_work'].update(revision=-1)]:
            bad=deepcopy(self.window.store.state)
            mutation(bad)
            with self.assertRaises(MappingError):core.validate(bad)

    def test_stale_target_and_invalid_host(self):
        self.prepare()
        self.window.target=self.a
        self.window.submit('actual')
        self.window.target=self.b
        self.handler.Execute(self.app)
        self.assertIn('changed',self.window.Messages.Text)
        self.doc.IsModified=True
        self.execute('actual',self.a)
        self.assertIn('ACTION NOT COMPLETED',self.window.Messages.Text)
        self.assertEqual(self.original,self.bytes())

    def test_external_write(self):
        self.first()
        self.dest.write_bytes(self.dest.read_bytes()+b' ')
        self.entry(finish=END)
        self.assertIn('outside this session',self.window.Messages.Text)

    def test_precommit_failure(self):
        self.first()
        saved=self.dest.read_bytes()
        undo=self.window.store.undo_state
        with patch.object(storage,'_replace',side_effect=IOError('write failure')):
            self.entry(finish=END)
        self.assertIn('verified unchanged',self.window.Messages.Text)
        self.assertEqual(saved,self.dest.read_bytes())
        self.assertIs(undo,self.window.store.undo_state)

    def test_first_copy_publication_failure(self):
        self.prepare()
        with patch.object(storage,'_publish_new',side_effect=IOError('failure')):
            self.entry()
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.path,self.window.store.path)
        self.assertEqual(self.original,self.bytes())

    def test_uncertain_commit(self):
        self.first()
        replace=storage._replace
        def lost(temp,path):
            replace(temp,path)
            raise IOError('ack lost')
        with patch.object(storage,'_replace',side_effect=lost):self.entry(finish=END)
        self.assertIn('could not be confirmed',self.window.Messages.Text)
        self.assertEqual(END,storage.read(str(self.dest))[0]['actuals'][self.a]['finish'])
        with self.assertRaises(MappingError):self.window.store.check_current()

    def test_after_attach_failure(self):
        self.prepare()
        with patch.object(self.window,'reconcile',side_effect=RuntimeError('refresh')):
            self.entry()
        self.assertIn('Active work is now',self.window.Messages.Text)
        self.assertEqual(str(self.dest),self.window.store.path)
        core.validate(storage.read(str(self.dest))[0])

    def test_after_commit_failure(self):
        self.first()
        with patch.object(self.window,'reconcile',side_effect=RuntimeError('refresh')):
            self.entry(finish=END)
        self.assertIn('saved as revision',self.window.Messages.Text)
        self.assertEqual(END,storage.read(str(self.dest))[0]['actuals'][self.a]['finish'])

    def test_progress_export_lost_ack_and_no_overwrite(self):
        self.first()
        mock.forms.save_file.return_value=str(self.out)
        publish=storage.write_new
        def lost(path,value):
            publish(path,value)
            raise IOError('lost')
        with patch.object(storage,'write_new',side_effect=lost):self.execute('progress')
        self.assertIn('could not be confirmed',self.window.Messages.Text)
        original=self.out.read_bytes()
        self.execute('progress')
        self.assertIn('already exists',self.window.Messages.Text)
        self.assertEqual(original,self.out.read_bytes())

    def test_protect_existing_site_work_on_wrong_model_or_second_writer(self):
        self.first()
        with self.assertRaises(MappingError):
            storage.WorkingStore.open(str(self.dest))
        before=self.dest.read_bytes()
        self.doc.ProjectInformation.UniqueId='other'
        self.entry(finish=END)
        self.assertIn('ACTION NOT COMPLETED',self.window.Messages.Text)
        self.assertEqual(before,self.dest.read_bytes())

    def test_changes_cannot_be_smuggled_in_mapping_commit(self):
        self.first()
        s=self.window.store.state
        for field in ('schedule','actuals','parent_work'):
            candidate=deepcopy(s)
            candidate[field].clear()
            with self.assertRaises(MappingError):
                self.window.store.commit(candidate,'note',['test'],'test')

    def test_source_anomalies_and_precision(self):
        a=deepcopy(self.sched['activities'][0])
        for start,end in [(None,END+'T12:00:00'),(START+'T12:00:00Z',END+'T12:00:00'),
                          (END+'T12:00:00',START+'T12:00:00'),(START+'T12:00:00',None)]:
            for field,v in zip(('ActualStartDate','ActualFinishDate'),(start,end)):
                a['dates'][field]=dict(state='value' if v else 'nil',value=v)
            self.assertTrue(actuals.source_issue(a))

    def test_confirm_reset_on_day_change(self):
        self.prepare()
        self.entry(finish=END)
        self.dialog.on_dates_changed(None,None)
        self.assertFalse(self.dialog.Complete.IsChecked)

    def test_first_copy_uncertain_publish(self):
        self.prepare()
        publish=storage._publish_new
        def lost(temp,path):
            publish(temp,path)
            raise IOError('lost after new file publication')
        with patch.object(storage,'_publish_new',side_effect=lost): self.entry()
        self.assertIn('could not be confirmed', self.window.Messages.Text)
        self.assertEqual(self.original,self.bytes())
        self.assertEqual(self.path,self.window.store.path)
        core.validate(storage.read(str(self.dest))[0])

    def test_scope_stale_after_draft(self):
        self.first()
        s=self.window.store.state
        a=s['schedule']['activities'][0]
        row=actuals.propose(s,a,START,END,END,'test','',True)
        self.perform('remove',[s['relationships'][0]['id']])
        changed=self.window.store.state
        with self.assertRaises(MappingError):
            core.revision(actuals.candidate(changed,a,row,''),changed,'test','report-actual',[])

    def test_zero_reports_and_zero_links(self):
        self.first()
        self.execute('undo')
        self.perform('remove',[r['id'] for r in self.window.store.state['relationships']])
        mock.forms.save_file.return_value=str(self.out)
        self.execute('progress')
        self.assertIn('No reports or relationships',self.window.Messages.Text)
        self.assertFalse(self.out.exists())

    def test_actual_help(self):
        from suzanoo_mapping import guidance
        topics=dict(guidance.guide_topics())
        for word in ('Export progress','Reporting through','Actual start','Actual finish','work-2'):
            self.assertIn(word,topics['Actual Progress'])
