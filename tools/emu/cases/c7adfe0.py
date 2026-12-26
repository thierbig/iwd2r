"""0x7ADFE0 CVidCell::FrameAdvance

Increments the word at +0xC4 and returns 1 (0x7adfe0): no check of the
sequence length, and a word that wraps leaves +0xC6 alone.
"""

from vid_small import object_case, small

CASE = small('CVidCell::FrameAdvance', 0x7ADFE0,
             '?FrameAdvance@CVidCell@@UAEHXZ',
             'CVidCell', 0x120, 'u32')

build = object_case(0x120, args=())

SETS = {
    'from-0': dict(mem={0xC4: b'\x00\x00'}),
    'carry': dict(mem={0xC4: b'\xff\x00'}),
    'wrap': dict(mem={0xC4: b'\xff\xff'}),
    'pattern': dict(),
}
