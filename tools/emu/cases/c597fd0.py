"""0x597FD0 CInfToolTip::FrameAdvance.

The tooltip's state machine, from the listing 0x597fd0..0x5981b2.  State 0 moves
both end frames on (wrapping), 1 moves them back (stopping at 0) and narrows by one
until the ends meet, 2 only takes the width from the text, 3 rests.
"""
import accessor

CASE = {
    'name': 'CInfToolTip::FrameAdvance',
    'short': 'FrameAdvance',
    'exe': 0x597FD0,
    'ours': ('map', '?FrameAdvance@CInfToolTip@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'ret': 'u32',
    'objects': {'this': 'CInfToolTip'},
    'size': {'this': 0x700},
    'fields': {
        'tip-5da': ('this', 0x5DA, ('field_5DA',), 2),
        'tip-5dc': ('this', 0x5DC, ('field_5DC',), 2),
        'width': ('this', 0x5DE, ('field_5DE',), 2),
        'shown-width': ('this', 0x5E0, ('field_5E0',), 2),
        'state': ('this', 0x5E2, ('field_5E2',), 2),
        'text-width': ('this', 0x5E6, ('field_5E6',), 2),
        'frames-left': ('this', 0x5E8, ('field_5E8',), 2),
        'frames-right': ('this', 0x5EA, ('field_5EA',), 2),
    },
    'callees': [
        ('CVidCell::GetFrameSize', 'framesize', 'thiscall', ['u16', 'u16', 'out', 'u8']),
    ],
    'extra': {
        'framesize': 0x7ADD80,
        'framesize_ours': ('map', '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
    },
}
build = accessor.builder(CASE)

def ask(state, left=0, right=0, width=40, text=30, ends=(9, 6)):
    return {'state': state, 'tip-5da': left, 'tip-5dc': right, 'width': width, 'text-width': text,
            'frames-left': 4, 'frames-right': 3,
            'out': {'CVidCell::GetFrameSize': [(ends[0], 32), (ends[1], 32)]}}


SETS = {
    'open': ask(0),
    'open-wraps': ask(0, 3, 2),
    'open-one-wraps': ask(0, 2, 2),
    'open-past-the-end': ask(0, 7, 9),
    'close': ask(1, 2, 2),
    'close-stops-at-0': ask(1),
    'close-just-above': ask(1, 1, 1, width=9),
    'close-meets': ask(1, 1, 1, width=8),
    'close-below': ask(1, 1, 1, width=3),
    'wait': ask(2, 1, 2),
    'wait-no-text': ask(2, 1, 2, text=0),
    'wait-minus-text': ask(2, 1, 2, text=-20),
    'rest': ask(3, 1, 2),
}
