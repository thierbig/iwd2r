"""0x45B2C0 CVidCell::GetCurrentSequenceId

Returns the word at +0xC6 (0x45b2c0).
"""

from vid_small import object_case, small

CASE = small('CVidCell::GetCurrentSequenceId', 0x45B2C0,
             '?GetCurrentSequenceId@CVidCell@@QAEGXZ',
             'CVidCell', 0x120, 'u16')

build = object_case(0x120, args=())

SETS = {
    'pattern': dict(),
    'word': dict(mem={0xC4: b'\x34\x92\x78\xD6'}),
}
