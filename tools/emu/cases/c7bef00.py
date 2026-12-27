"""0x7BEF00 CVidPalette::SetAUCounter

m_nAUCounter = base + CChitin::nAUCounter; without a base the palette pointer
takes its place (0x7bef18), so equal palettes pulse together.
"""

from vid_small import object_case, p32, side_addr, small

CASE = small('CVidPalette::SetAUCounter', 0x7BEF00,
             '?SetAUCounter@CVidPalette@@QAEXXZ',
             'CVidPalette', 0x24, 'void', extra={
    'chitin': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')})


def fixture(m, side, inp, addrs, this, alloc):
    from pathlib import Path
    at = 0x190E                       # CChitin::nAUCounter (0x7bef0d)
    if side == 'ours':
        import layout
        at = layout.our_offsets(Path(m.pe.path).with_suffix('.pdb'), 'CChitin')['nAUCounter'][0]
    chitin = alloc(0x2000)
    m.uc.mem_write(side_addr(addrs, side, 'chitin'), p32(chitin))
    m.uc.mem_write(chitin + at, p32(inp['au']))


build = object_case(0x24, args=(), fixture=fixture)

SETS = {
    'base': dict(au=1000, mem={4: b'\x39\x05\x00\x00'}),
    # The palette pointer below 2 GB, as every address of the exe.
    'pointer': dict(au=1000, mem={4: b'\x00\x00\x00\x00',
                                  8: b'\x40\x71\x7B\x02'}),
    # The highest address a program without LARGE_ADDRESS_AWARE can have.
    'top': dict(au=1000, mem={4: b'\xFF\xFF\xFE\x7F'}),
    'wraps': dict(au=0xFFFFFFF0, mem={4: b'\x20\x00\x00\x00'}),
}
