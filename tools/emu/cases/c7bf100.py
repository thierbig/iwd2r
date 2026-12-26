"""0x7BF100 CVidPalette::GetReservedEntries(dwFlags) -> INT.

Reserved-entry probe against the master palette: 0x400000 compares
entry 0 to the CLEAR_RGBQUAD static (exe [0x85e840] dword 0x0000FF00 /
ours CVidPalette.cpp:9 {0,0xFF,0,0} = same dword), returning 1 on
match / 0 on differ; 0x800000 returns 0 unconditionally; default
compares entry 1 to SHADOW_RGBQUAD ([0x85e844] = 0 both sides),
returning 2 on match / 1 on differ.  exe 0x7bf100-0x7bf14e: test
dl,0x40 at 0x7bf105, the entry-0 compare at 0x7bf11b sub/neg/sbb/add
sequence, test dh,0x80 at 0x7bf111, default entry-1 compare at
0x7bf12b; ours CVidPalette.cpp:647-658 -- 4-byte memcmp semantics on
the first entry dword, same 1/0/0/2/1 arms, same 0x400000-priority
ordering for the 0xC00000 both-bits set.

thiscall ret 4 (one stack arg); reads only this+8 (m_pPalette) and the
side's own image statics.  No stubs.  Entry 0/1 seeded per set; the
rest of the palette is untouched by all arms but seeded anyway so any
stray write shows in the state.
"""

import struct

CASE = {
    'name': 'CVidPalette::GetReservedEntries',
    'short': 'GetReservedEntries: probe CLEAR/SHADOW reserved entries',
    'exe': 0x7BF100,
    'ours': ('map', '?GetReservedEntries@CVidPalette@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,           # m_pPalette@8 dereferenced, not mapped
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    pal = blk_alloc(0x400)
    fblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('dwFlags', fblk, 4, 'val')])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    m.set_this(8, struct.pack('<I', pal))   # m_pPalette
    words = [inp['entry0'], inp['entry1']]
    words += [(i * 0x04040404 + inp['palseed']) & 0x00FFFFFF
              for i in range(2, 256)]
    m.uc.mem_write(pal, b''.join(struct.pack('<I', w) for w in words))
    return m


SETS = {
    # 0x400000 arm, entry 0 == CLEAR_RGBQUAD (0x00FF0000 byte-swapped)
    'clear-match': dict(flags=0x00400000,
                        entry0=0x0000FF00, entry1=0x00ABCDEF, palseed=0x5A),
    # 0x400000 arm, entry 0 differs -> 0
    'clear-differ': dict(flags=0x00400000,
                         entry0=0x12345678, entry1=0x00000000, palseed=0x11),
    # 0x800000 arm wins when both bits set? no -- 0x400000 has priority;
    # 0x800000 alone returns 0 unconditionally
    'shadow-flag': dict(flags=0x00800000,
                        entry0=0x0000FF00, entry1=0x00000000, palseed=0x2C),
    # both bits: 0x400000 check takes priority -> 1
    'both-flags': dict(flags=0x00C00000,  # lint: ok (flag value, not an address)
                       entry0=0x0000FF00, entry1=0x00000000, palseed=0x63),
    # default arm, entry 1 == SHADOW_RGBQUAD (0) -> 2
    'shadow-match': dict(flags=0,
                         entry0=0x12345678, entry1=0x00000000, palseed=0x7E),
    # default arm, entry 1 differs -> 1
    'shadow-differ': dict(flags=0x00000100,
                          entry0=0x0000FF00, entry1=0xDEADBEEF, palseed=0xA5),
}
