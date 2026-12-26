"""0x6d3d70 CGameAnimationTypeCharacterOld::IsInvulnerable(this) -- field getter.

Evidence docs/evidence/6D3D70.md: exe `xorl %eax, %eax; movb 0x34b3(%ecx), %al; ret` (9 B).  The exe clears EAX then loads BOOLEAN m_bInvulnerable at exe +0x34B3, so the full 32-bit return is the zero-extended byte; returns u32 pins that.
Ours (src/CGameAnimationType*.cpp, `// 0x6d3d70`) returns the same
member: BYTE m_bInvulnerable at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::IsInvulnerable',
    'short': 'CGameAnimationTypeCharacterOld::IsInvulnerable',
    'exe': 0x6d3d70,
    'ours': ('map', '?IsInvulnerable@CGameAnimationTypeCharacterOld@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x3600,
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
