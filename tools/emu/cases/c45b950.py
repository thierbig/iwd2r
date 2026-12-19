"""Case 0x45B950 -- CGameTrigger::sub_45B950().

Exe disasm 0x45B950: `if (*(WORD*)(this+0x612) != 0 &&
(*(DWORD*)(this+0x5D6) & 0x100) == 0) return 1; return 0;`
-- m_trapActivated && !(m_dwFlags & 0x100).
Ours src/CGameTrigger.cpp:978 is the same predicate. Offsets resolved
live from the build PDB (both 0x612 / 0x5D6). sets drive all four
combinations plus nonzero-trap and high-bit masks; returns 'u32'.
"""
import struct

CASE = {
    'name': 'CGameTrigger::sub_45B950',
    'short': 'CGameTrigger::sub_45B950',
    'exe': 0x45B950,
    'ours': '?sub_45B950@CGameTrigger@@QAEHXZ',
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': 0x648,
    'members': ('m_trapActivated', 'm_dwFlags'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_trapActivated'],
               struct.pack('<H', inp['trap'] & 0xFFFF))
    m.set_this(off['m_dwFlags'],
               struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'inactive-noflags': dict(trap=0, flags=0),
    'inactive-bit100': dict(trap=0, flags=0x100),
    'active-noflags': dict(trap=1, flags=0),
    'active-bit100': dict(trap=1, flags=0x100),
    'active-nonzero-trap': dict(trap=0xFFFF, flags=0x00000000),
    'active-other-flags': dict(trap=0x1234, flags=0xFFFFFEFF),
    'active-all-ones': dict(trap=0xFFFF, flags=0xFFFFFFFF),
}
