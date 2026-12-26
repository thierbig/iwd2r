"""0x6c5aa0 CGameAnimationTypeCharacter::IsInvulnerable(this) -- field getter.

Evidence docs/evidence/6C5AA0.md: exe `xorl %eax, %eax; movb 0x143f(%ecx), %al; ret` (9 B).  The exe clears EAX then loads BOOLEAN m_bInvulnerable at exe +0x143F, so the full 32-bit return is the zero-extended byte; returns u32 pins that.  Ours returns BOOL from the 1-byte member.
Ours (src/CGameAnimationType*.cpp, `// 0x6c5aa0`) returns the same
member: BYTE m_bInvulnerable at the live per-side offset (ctx['off']: exe from
the header's /* XXXX */ comment, ours from the build PDB -- nothing
pinned).  The sets vary the member to pin the load and its exact value.
returns 'u32' pins the full 32-bit EAX load; no writes and no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacter::IsInvulnerable',
    'short': 'CGameAnimationTypeCharacter::IsInvulnerable',
    'exe': 0x6c5aa0,
    'ours': ('map', '?IsInvulnerable@CGameAnimationTypeCharacter@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1460,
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
