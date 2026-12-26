"""0x7ADFF0 CVidCell::FrameSet

Stores the word at +0xC4 and returns 1 (0x7adff5).
"""

from vid_small import object_case, small

CASE = small('CVidCell::FrameSet', 0x7ADFF0,
             '?FrameSet@CVidCell@@QAEHF@Z',
             'CVidCell', 0x120, 'u32')

build = object_case(0x120, args=('n',))

SETS = {
    'zero': dict(n=0),
    'seven': dict(n=7),
    'negative': dict(n=0xFFFF),
    'high-word': dict(n=0x5A5A0102),
}
