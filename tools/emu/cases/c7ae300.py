"""0x7AE300 CVidCell::SetPalette

Copies the palette into the cell palette at +8 through CVidPalette::SetPalette
(0x7ae30b, run for real on both sides) and sets the changed flag at +0xCC.
"""

from vid_small import object_case, p32, small

CASE = small('CVidCell::SetPalette', 0x7AE300,
             '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z',
             'CVidCell', 0x120, 'void')


def fixture(m, side, inp, addrs, this, alloc):
    src = alloc(0x24)
    m.uc.mem_write(src, bytes((i * 11 + inp['seed']) & 0xFF for i in range(0x24)))
    m.set_arg('src', 0, p32(src))


build = object_case(0x120, args=('src',), fixture=fixture)

SETS = {
    'one': dict(seed=1),
    'two': dict(seed=0x80),
}
