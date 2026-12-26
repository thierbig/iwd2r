"""0x6bffc0 CGameAnimationTypeMonsterLayeredSpell::IsInvulnerable(this) -- field getter.

Evidence docs/evidence/6BFFC0.md: exe `xorl %eax, %eax; movb 0xb4a(%ecx), %al; ret` (9 B).  Unlike the 7-byte movb getters, the exe clears EAX first then loads the BOOLEAN byte at exe +0xB4A, so the full 32-bit return is the zero-extended byte; returns u32 pins that.  Ours returns BOOL from BOOLEAN m_bInvulnerable.
Ours (src/CGameAnimationType*.cpp, `// 0x6bffc0`) returns the same
member: BYTE m_bInvulnerable at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLayeredSpell::IsInvulnerable',
    'short': 'CGameAnimationTypeMonsterLayeredSpell::IsInvulnerable',
    'exe': 0x6bffc0,
    'ours': ('map', '?IsInvulnerable@CGameAnimationTypeMonsterLayeredSpell@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayeredSpell',
    'this_size': 0xc00,
    'members': ('m_bInvulnerable',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_bInvulnerable'], struct.pack('<B', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-7f': dict(v=127),
    'max-ff': dict(v=255),
}
