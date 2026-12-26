"""0x6a4ea0 CGameAnimationTypeTownStatic::IsFalseColor(this) -- field getter.

Evidence docs/evidence/6A4EA0.md: exe `movl 0x508(%ecx), %eax; ret` (7 B).  Ghidra names the folded body CGameAnimationTypeFlying::IsFalseColor (Flying.m_falseColor is also at +0x508; the two 7-byte bodies ICF-fold); the row is TownStatic::IsFalseColor and our side uses the TownStatic symbol.  Loads BOOL m_falseColor at exe +0x508; 0x00010000 catches a narrowed byte load.
Ours (src/CGameAnimationType*.cpp, `// 0x6a4ea0`) returns the same
member: DWORD m_falseColor at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeTownStatic::IsFalseColor',
    'short': 'CGameAnimationTypeTownStatic::IsFalseColor',
    'exe': 0x6a4ea0,
    'ours': ('map', '?IsFalseColor@CGameAnimationTypeTownStatic@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeTownStatic',
    'this_size': 0x540,
    'members': ('m_falseColor',),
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
    m.set_this(off['m_falseColor'], struct.pack('<I', inp['v']))
    return m


SETS = {
    'zero': dict(v=0),
    'one': dict(v=1),
    'val-1234': dict(v=4660),
    'val-10000': dict(v=65536),
}
