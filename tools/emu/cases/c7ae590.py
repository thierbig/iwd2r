"""0x7AE590 CVidCell::SuppressTint

Sets bit nRange of the byte at +0xA3, suppressTints (0x7ae59a).
"""

from vid_small import object_case, small

CASE = small('CVidCell::SuppressTint', 0x7AE590,
             '?SuppressTint@CVidCell@@QAEXF@Z',
             'CVidCell', 0x120, 'void')

build = object_case(0x120, args=('n',))

SETS = {
    **{f'range-{n}-{k}': dict(n=n, mem={0xA3: bytes([v])})
       for n in range(8) for k, v in (('clear', 0), ('set', 0xFF), ('mixed', 0x5A))},
    'range-8': dict(n=8, mem={0xA3: b'\x11'}),
}
