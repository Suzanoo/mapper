# -*- coding: utf-8 -*-
"""One display pass over the normalized text. Never edit the schedule."""
from __future__ import unicode_literals
import re

_XML = {'amp': '&', 'lt': '<', 'gt': '>', 'quot': '"', 'apos': "'",
        '#38': '&', '#x26': '&', '#X26': '&'}
_TOKEN = re.compile(r'&(amp|lt|gt|quot|apos|#38|#[xX]26);')


def label(value):
    return _TOKEN.sub(lambda m: _XML[m.group(1)], value or '')


def stamp(field):
    # Retain source wall time, offset and absent-value state.
    return (field['value'] or field['state']).replace('T', ' ', 1)
