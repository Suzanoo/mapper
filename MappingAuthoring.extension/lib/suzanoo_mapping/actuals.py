# -*- coding: utf-8 -*-
"""Activity reports. Pure data, Gregorian site days and immutable source dates."""
from __future__ import unicode_literals
import copy
import datetime
import hashlib
import json
from .p6 import MappingError, date_value

WORK = 'suzanoo-mapping-work-2'
OUTPUT = 'suzanoo-activity-progress-1'
TYPES = ('Task Dependent', 'Resource Dependent')
try:
    TEXT = (basestring,)
except NameError:
    TEXT = (str,)


def today():
    return datetime.date.today().isoformat()


def day(value, label):
    """Strict storage syntax. Avoid regex end anchors and locale-bound parsing."""
    if (not isinstance(value, TEXT) or len(value) != 10 or value[4] != '-' or value[7] != '-'
            or any(c not in '0123456789' for c in value[:4] + value[5:7] + value[8:])):
        raise MappingError('%s needs YYYY-MM-DD, for example 2026-12-05. Use the calendar.' % label)
    year, month, number = int(value[:4]), int(value[5:7]), int(value[8:])
    leap = year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)
    limits = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not year or not 1 <= month <= 12 or not 1 <= number <= limits[month - 1]:
        raise MappingError('%s is not a valid Gregorian date. Check the month and day.' % label)
    return '%04d-%02d-%02d' % (year, month, number)


def membership(relationships):
    groups = {}
    for row in relationships:
        groups.setdefault(row['activity_key'], []).append(row['element_uid'])
    return groups


def fingerprint(uids):
    raw = json.dumps(sorted(uids), ensure_ascii=True, separators=(',', ':'))
    return hashlib.sha256(raw.encode('ascii')).hexdigest()


def status(record):
    if not record:
        return 'No field report'
    return 'Finished' if record['finish'] else 'In progress'


def needs_review(record, uids):
    return bool(record and (not uids or record['scope_sha256'] != fingerprint(uids)))


def describe(record):
    if not record:
        return status(None)
    return '%s | %s to %s' % (status(record), record['start'], record['finish'] or 'open')


def validate_record(row):
    if not isinstance(row, dict) or set(row) != set((
            'start', 'finish', 'through', 'note', 'scope_sha256', 'full_scope_confirmed')):
        raise MappingError('Invalid activity report fields.')
    start = day(row['start'], 'Actual start')
    through = day(row['through'], 'Reporting through')
    finish = row['finish']
    if finish is not None and day(finish, 'Actual finish') < start:
        raise MappingError('Actual finish precedes actual start.')
    if (finish or start) > through:
        raise MappingError('Actual dates cannot exceed Reporting through.')
    if row['full_scope_confirmed'] and finish is None:
        raise MappingError('Enter Actual finish or clear the completion checkbox.')
    if row['full_scope_confirmed'] is not (finish is not None):
        raise MappingError('Confirm completion of the whole Activity, including unmodeled work.')
    if not isinstance(row['note'], TEXT) or len(row['note']) > 2000:
        raise MappingError('Site note must be text (maximum 2000 characters).')
    digest = row['scope_sha256']
    if not isinstance(digest, TEXT) or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
        raise MappingError('Invalid reported scope digest.')


def source_issue(activity):
    dates = activity['dates']
    start, finish = [date_value(dates[k]['value']) for k in ('ActualStartDate', 'ActualFinishDate')]
    if finish and not start:
        return 'P6 actual finish has no start.'
    if start and finish:
        if start[0] != finish[0]:
            return 'P6 actuals mix specified and unspecified offsets.'
        if start[1] > finish[1]:
            return 'P6 actual finish precedes its start.'
    if ((activity.get('Status') == 'Not Started' and (start or finish)) or
            (activity.get('Status') == 'Completed' and not finish) or
            (activity.get('Status') == 'In Progress' and (not start or finish))):
        return 'P6 status and imported actuals disagree.'
    return ''


def source_warning(activity, start, finish):
    issue = source_issue(activity)
    if issue:
        return issue
    dates = activity['dates']
    a, b = [dates[k]['value'] for k in ('ActualStartDate', 'ActualFinishDate')]
    if (a and start != a[:10]) or (b and finish != b[:10]):
        return 'Field dates differ from imported actuals or the imported pair is incomplete.'
    return ''


def propose(state, activity, start, finish, through, note, reason, confirmed, reset=False):
    """Return the requested value. None is an explicit withdrawal."""
    key = activity['key']
    old = state.get('actuals', {}).get(key)
    linked = membership(state['relationships']).get(key, [])
    if not isinstance(reason, TEXT) or len(reason) > 1000:
        raise MappingError('Reason must be text (maximum 1000 characters).')
    if reset:
        if not old or not reason.strip():
            raise MappingError('Withdrawal requires an existing report and a reason.')
        return None
    if activity.get('Type') not in TYPES:
        raise MappingError('Only Task Dependent and Resource Dependent activities support reports.')
    if not start:
        raise MappingError('Enter Actual start. Use Withdraw with a reason to withdraw both dates.')
    if day(through, 'Reporting through') > today():
        raise MappingError('Reporting through exceeds the workstation day. Check the site calendar.')
    row = dict(start=start, finish=finish or None, through=through, note=note,
               full_scope_confirmed=bool(confirmed), scope_sha256=fingerprint(linked))
    validate_record(row)
    if old == row:
        return row
    correction = old and (old['start'] != start or (old['finish'] and old['finish'] != row['finish']))
    warning = source_warning(activity, start, row['finish'])
    if (correction or warning) and not reason.strip():
        raise MappingError((warning or 'Correcting a saved date.') + ' Enter a reason.')
    return row


def candidate(state, activity, row, reason):
    result = copy.deepcopy(state)
    key = activity['key']
    if row is None:
        result['actuals'].pop(key)
    else:
        result['actuals'][key] = row
    result['_actual_change'] = (key, reason.strip())
    return result


def audit(result, before, action, event):
    if result['format'] != before['format'] or result.get('parent_work') != before.get('parent_work'):
        raise MappingError('Working format or parent substitution refused.')
    change = result.pop('_actual_change', None)
    if before['format'] != WORK:
        if change or action == 'report-actual':
            raise MappingError('Create progress work before reporting.')
        return
    old, new = before['actuals'], result['actuals']
    changed = [k for k in set(old) | set(new) if old.get(k) != new.get(k)]
    if not changed and change is None and action != 'report-actual':
        return
    if len(changed) != 1 or action not in ('report-actual', 'undo-last-batch'):
        raise MappingError('An actual edit must affect one Activity only.')
    if any(before[k] != result[k] for k in ('elements', 'relationships')):
        raise MappingError('A report cannot change mapping.')
    key = changed[0]
    if action == 'undo-last-batch':
        previous = before['history'][-1]
        if previous.get('activity_key') != key or previous.get('before') != new.get(key):
            raise MappingError('Cannot undo unrelated progress.')
        reason = 'Undo revision %d' % before['revision']
    else:
        if not change or change[0] != key:
            raise MappingError('Missing Activity edit context.')
        reason = change[1]
        row = new.get(key)
        act = next((a for a in before['schedule']['activities'] if a['key'] == key), None)
        if not act:
            raise MappingError('Unknown Activity.')
        if row is not None:
            validate_record(row)
        values = row or {}
        checked = propose(before, act, values.get('start'), values.get('finish'), values.get('through'),
                          values.get('note'), reason, values.get('full_scope_confirmed'), row is None)
        if checked != row:
            raise MappingError('Activity membership changed. Review the current links.')
    event.update(activity_key=key, before=old.get(key), after=new.get(key),
                 reason=reason, relationship_ids=[])


def validate_work(state):
    if state['format'] != WORK:
        if 'actuals' in state or 'parent_work' in state:
            raise MappingError('Progress requires work-2.')
        return
    parent = state['parent_work']
    if (not isinstance(parent['working_id'], TEXT) or not parent['working_id'].strip() or
            parent['working_id'] == state['working_id'] or type(parent['revision']) is not int or
            not 0 <= parent['revision'] < state['revision']):
        raise MappingError('Invalid progress work origin.')
    acts = dict((a['key'], a) for a in state['schedule']['activities'])
    replay = {}
    if (len(state['history']) != state['revision'] + 1 or
            state['history'][parent['revision'] + 1].get('action') != 'report-actual'):
        raise MappingError('Incomplete progress revision history.')
    for index, event in enumerate(state['history']):
        if type(event['revision']) is not int or event['revision'] != index:
            raise MappingError('Out-of-order work history.')
        if 'activity_key' not in event:
            if event['action'] == 'report-actual':
                raise MappingError('Missing progress event.')
            continue
        key = event['activity_key']
        if (index <= parent['revision'] or key not in acts or acts[key].get('Type') not in TYPES or
                event['action'] not in ('report-actual', 'undo-last-batch') or event['relationship_ids'] or
                replay.get(key) != event['before'] or event['before'] == event['after'] or
                not isinstance(event['reason'], TEXT) or len(event['reason']) > 1000 or
                not all(isinstance(event[k], TEXT) and event[k].strip() for k in ('actor', 'utc'))):
            raise MappingError('Invalid Activity progress history.')
        old, row = event['before'], event['after']
        if old is not None:
            validate_record(old)
        if event['action'] == 'undo-last-batch':
            last = state['history'][index - 1]
            if (last.get('action') != 'report-actual' or last.get('activity_key') != key or
                    last.get('before') != row):
                raise MappingError('Invalid report reversal.')
        if row is None:
            if not event['reason'].strip():
                raise MappingError('Missing reset reason.')
            del replay[key]
        else:
            validate_record(row)
            if ((old and (old['start'] != row['start'] or (old['finish'] and old['finish'] != row['finish'])))
                    or source_warning(acts[key], row['start'], row['finish'])) and not event['reason'].strip():
                raise MappingError('Missing correction reason.')
            replay[key] = row
    if not isinstance(state['actuals'], dict) or replay != state['actuals']:
        raise MappingError('Progress values disagree with history.')
    for row in state['actuals'].values():
        validate_record(row)
