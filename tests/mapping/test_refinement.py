# -*- coding: utf-8 -*-
"""ACT-01 refinement. Real Python and file operations, fake Revit and WPF."""
import calendar
import copy
import datetime
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from xml.etree import ElementTree as ET

import test_mapping as fx
import test_revit_boundary as revit
import test_actuals as site
from suzanoo_mapping import actuals, actual_dialog, core, storage, p6, activity_tree, presentation

START, FINISH, THROUGH = '2026-12-05', '2026-12-14', '2026-12-15'


class DatesAndLabels(unittest.TestCase):
    def test_boundary_days_against_stdlib(self):
        for year in (1, 4, 100, 400, 1600, 1900, 2000, 2026, 2100, 2400, 9999):
            for month in range(1, 13):
                last = calendar.monthrange(year,month)[1]
                for n in (1, last):
                    raw = datetime.date(year,month,n).isoformat()
                    self.assertEqual(raw,actuals.day(raw,'Field'))
                for n in (0,last+1):
                    with self.assertRaises(p6.MappingError):
                        actuals.day('%04d-%02d-%02d' % (year,month,n),'Field')

    def test_imported_normalized_values_unchanged(self):
        source = fx.SOURCE.read_bytes()
        raw = source.replace(b'Building ',b'Architecture &amp;amp; MEP ').replace(
            b'Formwork',b'Formwork &amp; Site')
        with TemporaryDirectory() as f:
            path = Path(f)/'entities.xml'
            path.write_bytes(raw)
            sch = p6.normalize(p6.inspect(str(path)), '5380')
            before = copy.deepcopy(sch)
            self.assertIn('&amp;',sch['wbs'][0]['Name'])
            tree = activity_tree.build(sch)
            hits = activity_tree.filtered(tree['roots'],'Architecture & MEP')
            self.assertTrue(hits)
            self.assertIn('Architecture & MEP',hits[0]['label'])
            self.assertIn('Formwork & Site',sch['activities'][1]['Name'])
            self.assertEqual(sch,before)
            self.assertEqual(path.read_bytes(),raw)

    def test_single_pass_unicode_and_untrusted_text(self):
        self.assertEqual('ไทย &amp; &#x41; &unknown; <x> " &',presentation.label(
            'ไทย &amp;amp; &#x41; &unknown; &lt;x&gt; &quot; &#38;'))
        self.assertEqual('A & B',presentation.label('A & B'))
        self.assertEqual('2026-12-15 08:00:00+07:00',presentation.stamp(
            {'value':'2026-12-15T08:00:00+07:00'}))

    def test_ui_normalizes_only_known_paste_artifacts(self):
        for sep in '-‐‑–−－':
            text='\ufeff 2026'+sep+'12'+sep+'0\u200b5 '
            self.assertEqual(START,actual_dialog.entry_text(text))
            with self.assertRaises(p6.MappingError):actuals.day(text,'Date')
        for value in ('2026-12-05T00:00:00','05/12/2026','2026-12-0S','๒๐๒๖-๑๒-๐๕','2026-12-05\x00'):
            with self.assertRaises(p6.MappingError):actuals.day(actual_dialog.entry_text(value),'Day')

    def test_calendar_binding(self):
        root=ET.parse(fx.LIB/'suzanoo_mapping'/'calendar.xaml')
        for node in root.iter():
            if 'Click' in node.attrib:self.assertTrue(callable(getattr(actual_dialog.DayDialog,node.get('Click'))))
        self.assertEqual('en-US',next(n for n in root.iter() if n.tag.endswith('}Calendar')).get('Language'))
        actual=ET.parse(fx.LIB/'suzanoo_mapping'/'actual.xaml')
        self.assertEqual(['start','finish','through'],[n.get('Tag') for n in actual.iter() if n.get('Click')=='on_calendar'])

    def test_calendar_roundtrip_and_today(self):
        def construct(y,m,d):
            return types.SimpleNamespace(Year=y,Month=m,Day=d)
        with patch.object(sys.modules['System'],'DateTime',construct,create=True):
            picker=actual_dialog.DayDialog(None,'Start',START)
            self.assertEqual(5,picker.Picker.DisplayDate.Day)
            picker.Picker.SelectedDate=None
            picker.on_use(None,None)
            self.assertIsNone(picker.result)
            picker.Picker.SelectedDate=construct(2026,12,14)
            picker.on_use(None,None)
            self.assertEqual(FINISH,picker.result)
            picker=actual_dialog.DayDialog(None,'Start','bad input')
            picker.on_today(None,None)
            self.assertEqual(actuals.today(),picker.result)


class Workflow(unittest.TestCase):
    setUp = revit.UIFlowTests.setUp
    tearDown = revit.UIFlowTests.tearDown
    perform = revit.UIFlowTests.perform
    execute = site.Workflow.execute
    entry = site.Workflow.entry
    export = site.Workflow.export
    bytes = revit.UIFlowTests.bytes

    @classmethod
    def setUpClass(cls):
        cls.sched=fx.schedule()

    def paths(self):
        self.dest=Path(self.tmp.name)/'progress.mapping.json'
        self.out=Path(self.tmp.name)/'out.progress.json'
        revit.forms.save_file.return_value=str(self.dest)

    def dialog(self):
        return actual_dialog.ActualDialog(self.window,self.window.store.state,
                                           self.sched['activities'][0],THROUGH,0)

    def test_po_date_sequence_and_confirm(self):
        self.paths()
        self.sel.ids=[revit.Id(1)]
        self.perform('capture')
        self.perform('assign',target=self.a)
        def edit(d):
            d.StartDay.Text=START
            d.FinishDay.Text=FINISH
            d.ThroughDay.Text=THROUGH
            d.on_review(None,None)
            self.assertIn('Confirm completion',d.Problem.Text)
            d.Complete.IsChecked=True
            d.on_review(None,None)
        with patch.object(actuals,'today',return_value=THROUGH), patch.object(actual_dialog.ActualDialog,'ShowDialog',edit):
            self.execute('actual',self.a)
        record=self.window.store.state['actuals'][self.a]
        self.assertEqual((START,FINISH,THROUGH),tuple(record[k] for k in ('start','finish','through')))
        self.assertEqual(record,storage.read(str(self.dest))[0]['actuals'][self.a])

    def test_invalid_character_explained_without_write(self):
        before=self.bytes()
        d=self.dialog()
        d.StartDay.Text='2026-12-O5'
        d.on_review(None,None)
        self.assertIn('U+004F',d.Problem.Text)
        self.assertIsNone(d.draft)
        self.assertEqual(before,self.bytes())

    def test_picker_cancel_error_clear_and_choose(self):
        d=self.dialog()
        self.assertIn('Unlinked',d.ScopeInfo.Text)
        button=types.SimpleNamespace(Tag='finish')
        with patch.object(actual_dialog,'DayDialog') as cls:
            cls.return_value.result=FINISH
            d.on_calendar(button,None)
            self.assertEqual(FINISH,d.FinishDay.Text)
            cls.return_value.result=None
            d.on_calendar(button,None)
            self.assertEqual(FINISH,d.FinishDay.Text)
            cls.side_effect=RuntimeError('mock failure')
            d.on_calendar(button,None)
            self.assertIn('Type YYYY-MM-DD',d.Problem.Text)
        d.Complete.IsChecked=True
        d.on_clear_finish(None,None)
        self.assertFalse(d.Complete.IsChecked)
        self.assertFalse(d.FinishDay.Text)

    def test_never_linked_start_finish_reopen_export(self):
        self.paths()
        before=self.bytes()
        self.window.target=self.a
        self.window.refresh()
        self.assertTrue(self.window.ActualButton.IsEnabled)
        self.assertIn('Unlinked',self.window.ActualHint.Text)
        self.entry()
        self.entry(finish=site.END)
        self.assertEqual(before,self.bytes())
        self.perform('close')
        revit.forms.pick_file.return_value=str(self.dest)
        self.execute('open')
        self.assertFalse(self.window.ExportButton.IsEnabled)
        self.assertTrue(self.window.ProgressButton.IsEnabled)
        data=self.export()
        self.assertEqual([self.a],data['unlinked_activity_keys'])
        self.assertTrue(data['reports'][0]['scope_review'])
        self.assertEqual('Finished',data['reports'][0]['status'])
        self.assertFalse(data['mapping']['validation']['time_ready'])
        self.assertEqual([],data['mapping']['elements'])
        self.assertEqual([],data['mapping']['relationships'])
        bad=copy.deepcopy(data)
        bad['unlinked_activity_keys']=[]
        with self.assertRaises(p6.MappingError):core.validate_progress(bad)
        del data['unlinked_activity_keys']
        core.validate_progress(data)

    def test_unlinked_report_then_link_and_reaffirm(self):
        self.paths()
        self.entry()
        self.sel.ids=[revit.Id(1)]
        self.perform('capture')
        self.perform('assign',target=self.a)
        data=self.export()
        self.assertEqual([],data['unlinked_activity_keys'])
        self.assertTrue(data['reports'][0]['scope_review'])
        self.entry()
        self.out=self.out.with_name('second.json')
        self.assertFalse(self.export()['reports'][0]['scope_review'])

    def test_unlinked_filter_and_tree_reset(self):
        self.paths()
        self.entry()
        self.window.ReportFilter.SelectedIndex=6
        self.window.ActivitySearch.Text='A100'
        self.window.fill_activities()
        self.assertIn('1 / 3',self.window.TreeStatus.Text)
        labels=[item.Header for item in self.window._tree_items.values()]
        self.assertTrue(any('Unlinked' in t for t in labels))
        self.window.on_reset_tree(None,None)
        self.assertIn('3 / 3',self.window.TreeStatus.Text)

    def test_unlinked_does_not_bypass_broken_native_link(self):
        self.paths()
        self.entry()
        self.sel.ids=[revit.Id(1)]
        self.perform('capture')
        self.perform('assign',target=self.b)
        del self.doc.rows['e1']
        revit.forms.save_file.return_value=str(self.out)
        self.execute('progress')
        self.assertIn('EXPORT BLOCKED',self.window.Messages.Text)
        self.assertFalse(self.out.exists())

    def test_fifty_foundations_batch_mapping_and_export(self):
        self.paths()
        before=self.bytes()
        ids=list(range(100,150))
        for eid in ids:
            e=self.doc.add(revit.FamilyInstance(self.doc,'footing-'+str(eid),eid,-5))
            e.Category.Name='ฐานราก'
        self.sel.ids=[revit.Id(i) for i in ids]
        self.execute('capture')
        self.assertEqual(50,len(self.window.captured))
        self.assertFalse(self.window.excluded)
        self.execute('assign',self.a)
        self.assertNotEqual(before,self.bytes())
        self.assertIn('Older builds',revit.forms.alert.call_args.args[0])
        self.assertEqual(50,len(self.window.store.state['relationships']))
        self.perform('close')
        revit.forms.pick_file.return_value=self.path
        self.execute('open')
        self.entry()
        data=self.export()
        self.assertEqual(50,len(data['mapping']['elements']))
        self.assertEqual({'OST_StructuralFoundation'},{e['category_builtin'] for e in data['mapping']['elements']})
        self.assertEqual(50,len(data['mapping']['relationships']))
        self.assertFalse(self.doc.IsModified)
        core.validate_progress(data)

    def test_foundation_guardrails_and_level(self):
        e=self.doc.add(revit.FamilyInstance(self.doc,'F',777,-5))
        e.LevelId=revit.Id(-999)
        self.assertIsNone(revit.native.extract(self.doc,e)['level']['name'])
        with patch.object(revit.DB.BuiltInParameter,'FAMILY_LEVEL_PARAM','level',create=True):
            e.params['level']=types.SimpleNamespace(StorageType='ElementId',AsElementId=lambda:revit.Id(-100))
            self.assertEqual('FAMILY_LEVEL_PARAM',revit.native.extract(self.doc,e)['level']['basis'])
        e.SuperComponent=object()
        with self.assertRaises(p6.MappingError):revit.native.extract(self.doc,e)
        e.SuperComponent=None
        e.ViewSpecific=True
        with self.assertRaises(p6.MappingError):revit.native.extract(self.doc,e)
        for cls in (revit.Link,revit.Part,revit.Group,revit.Assembly,revit.Import,revit.ElementType):
            with self.assertRaises(p6.MappingError):revit.native.extract(self.doc,cls(self.doc,'bad',666,-5))

    def test_unsupported_category_summary_and_all_ids(self):
        for i in range(10,60):
            e=self.doc.add(revit.Element(self.doc,'door'+str(i),i,-999))
            e.Category.Name='Doors'
        self.sel.ids=[revit.Id(i) for i in range(10,60)]
        self.execute('capture')
        text=self.window.Messages.Text
        self.assertIn('EXCLUDED × 50',text)
        self.assertIn('Doors (ID -999)',text)
        self.assertIn('58, 59',text)
        self.assertFalse(self.window.captured)
        self.assertIn('Nothing eligible',self.window.Prerequisites.Text)

    def test_heading_and_milestone_unavailable(self):
        self.window.target=None
        self.window.update_controls()
        self.assertFalse(self.window.ActualButton.IsEnabled)
        self.window.store.state['schedule']['activities'][0]['Type']='Start Milestone'
        self.window.target=self.a
        self.window.update_controls()
        self.assertFalse(self.window.ActualButton.IsEnabled)
        self.assertIn('Task Dependent',self.window.ActualHint.Text)
