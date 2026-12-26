"""0x5482B0 CSearchBitmap::GetStructureHeight(SHORT nTableIndex),
differential emu.

80 bytes, pure switch on the sign-extended stack arg, no memory reads:
movsx eax, word ptr [esp+4] (0x5482B0); ==0 -> mov eax,1 / ret 4
(0x5482F7), ==0xA -> mov eax,2 (0x5482EE), ==0xD -> mov eax,3
(0x5482E5); anything else pushes 0x2CD / the __FILE__ / "FALSE" and
calls CUtil::UtilAssert (0x5482D6 call 0x780C00).  Ours
(src/CSearchBitmap.cpp GetStructureHeight) is the same switch:
0 -> 1, 10 -> 2, 13 -> 3, default UTIL_ASSERT(FALSE).

UNDRIVEN (default arm): in the shipped exe UtilAssert 0x780C00
terminates the process, so the exe tail at 0x5482DB-0x5482E2
(add esp,0x10; mov ax,si; pop esi; ret 4 -- the return-0 residue) is
unreachable; ours' CUtil::UtilAssert is __declspec(noreturn)
(src/CUtil.h) and the build emits no fallthrough after the call site,
so a returning stub faults there.  Same seam as c46a2e0: the fired-
assert arm cannot be expressed as an EQUAL kept-write trace and stays
undriven; the three switch arms cover every driven path.

Fixture: this = a zeroed 0xF4-byte CSearchBitmap (the body never
dereferences it on either side), the index in a val cell (the exe
reads only the low word, 0x5482B0 movsx).  No stubs -- nothing is
called on a driven path.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSearchBitmap::GetStructureHeight',
    'short': 'GetStructureHeight(SHORT nTableIndex)',
    'exe': 0x5482B0,
    'ours': ('map', '?GetStructureHeight@CSearchBitmap@@QAEFF@Z'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    idx_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('idx', idx_cell, 4, 'val')])
    m.uc.mem_write(idx_cell, struct.pack('<i', inp['idx']))
    return m


SETS = {
    # nTableIndex == 0 -> 1
    'gs-zero': dict(idx=0),
    # nTableIndex == 10 -> 2
    'gs-ten': dict(idx=10),
    # nTableIndex == 13 -> 3
    'gs-thirteen': dict(idx=13),
}
