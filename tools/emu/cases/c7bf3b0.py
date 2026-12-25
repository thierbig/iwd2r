"""0x7BF3B0 CVidPalette::SetPalette

Copies the palette pointer, the count, the type word and the seven range
colours of the other palette, and clears the owner flag at +0x16 (0x7bf3ce).
The counters, the global tint and the sub-range flag stay as they are.
"""

from vid_small import object_case, p32, small

CASE = small('CVidPalette::SetPalette', 0x7BF3B0,
             '?SetPalette@CVidPalette@@QAEXABV1@@Z',
             'CVidPalette', 0x24, 'void')


def fixture(m, side, inp, addrs, this, alloc):
    src = alloc(0x24)
    m.uc.mem_write(src, bytes((i * 11 + inp['seed']) & 0xFF for i in range(0x24)))
    m.set_arg('src', 0, p32(src))


build = object_case(0x24, args=('src',), fixture=fixture)

SETS = {
    'one': dict(seed=1),
    'two': dict(seed=0x80),
}
