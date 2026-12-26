"""0x7BF390 CVidPalette::SetPalette

Stores the palette at +8, the count at +0xC and the type word at +0x14
(0x7bf398); the owner flag at +0x16 stays as it is.
"""

from vid_small import object_case, small

CASE = small('CVidPalette::SetPalette', 0x7BF390,
             '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z',
             'CVidPalette', 0x24, 'void')

build = object_case(0x24, args=('pal', 'count', 'type'))

SETS = {
    'resource': dict(pal=0x12005000, count=256, type=0),
    'range': dict(pal=0x12005000, count=217, type=1),
    'wide-type': dict(pal=0, count=0xFFFFFFFF, type=0x12340001),
}
