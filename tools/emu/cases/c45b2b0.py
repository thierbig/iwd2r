"""0x45B2B0 CVidCell::GetCurrentFrameId

Returns the word at +0xC4 (0x45b2b0).
"""

from vid_small import object_case, small

CASE = small('CVidCell::GetCurrentFrameId', 0x45B2B0,
             '?GetCurrentFrameId@CVidCell@@QAEGXZ',
             'CVidCell', 0x120, 'u16')

build = object_case(0x120, args=())

SETS = {
    'pattern': dict(),
    'word': dict(mem={0xC4: b'\x34\x92\x78\xD6'}),
}
