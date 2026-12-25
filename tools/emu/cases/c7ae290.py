"""0x7AE290 CVidCell::SequenceSet

Stores the word at +0xC6 and returns 1 (0x7ae295).
"""

from vid_small import object_case, small

CASE = small('CVidCell::SequenceSet', 0x7AE290,
             '?SequenceSet@CVidCell@@QAEHF@Z',
             'CVidCell', 0x120, 'u32')

build = object_case(0x120, args=('n',))

SETS = {
    'zero': dict(n=0),
    'seven': dict(n=7),
    'negative': dict(n=0xFFFF),
    'high-word': dict(n=0x5A5A0102),
}
