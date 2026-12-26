"""Case 0x45B940 -- CGameStatic::GetVidCell().

Exe disasm 0x45B940: `lea eax,[ecx+0xBA]; ret` -- returns &m_vidCell.
Ours src/CGameStatic.cpp:229 returns &m_vidCell; offset resolved live from
the build PDB (m_vidCell at +0xBA, pinned by static_assert).
returns 'ptr' compares the normalized this+0xBA pointer.
"""
CASE = {
    'name': 'CGameStatic::GetVidCell',
    'short': 'CGameStatic::GetVidCell',
    'exe': 0x45B940,
    'ours': '?GetVidCell@CGameStatic@@QAEPAVCVidCell@@XZ',
    'convention': 'thiscall',
    'this_class': 'CGameStatic',
    'this_size': 0x194,
    'members': ('m_vidCell',),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, b'\x5A' * size)
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'default': dict(),
}
