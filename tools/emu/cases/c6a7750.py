"""0x6a7750 CGameAnimationTypeAmbientStatic::IsInvulnerable(this) -- field getter.

Evidence docs/evidence/6A7750.md: exe `movl 0x5ea(%ecx), %eax; ret` (7 B).  Ghidra names the folded body CGameAnimationTypeAmbient::IsFalseColor (Ambient.m_falseColor is also at +0x5EA; identical 7-byte `mov eax,[ecx+0x5EA]` bodies ICF-fold); the row is AmbientStatic::IsInvulnerable and our side uses the AmbientStatic symbol.  Loads BOOL m_bInvulnerable at exe +0x5EA.
Ours (src/CGameAnimationType*.cpp, `// 0x6a7750`) returns the same
member: DWORD m_bInvulnerable at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeAmbientStatic::IsInvulnerable',
    'short': 'CGameAnimationTypeAmbientStatic::IsInvulnerable',
    'exe': 0x6a7750,
    'ours': ('map', '?IsInvulnerable@CGameAnimationTypeAmbientStatic@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbientStatic',
    'this_size': 0x620,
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
    m.set_this(off['m_bInvulnerable'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-10000': dict(v=65536),
}
