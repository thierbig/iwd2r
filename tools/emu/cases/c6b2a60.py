"""0x6b2a60 CGameAnimationTypeMonsterLarge::IsMirroring(this) -- MIRROR_BAM-gated direction compare.

Evidence docs/evidence/6B2A60.md: exe `mov eax,[0x8f8e14]; test eax,eax; je 0x6b2a80; movzbw 0x956(%ecx),%ax; cmpw %ax,0x950(%ecx); jle 0x6b2a80; mov eax,1; ret / 0x6b2a80: xor eax,eax; ret` (35 B; MonsterLarge and MonsterLarge16 share the offsets and body, folded).  
It is the 35-byte shape: `mov eax,[0x8F8E14]; test eax,eax; je false` (the
MIRROR_BAM global gate!), then `movzx ax, BYTE [ecx+ext]; cmp ax,[ecx+dir];
jle false; mov eax,1` / false: `xor eax,eax`.  Ours (src, `// 0x6b2a60`)
is `return MIRROR_BAM && m_currentBamDirection > m_extendDirectionTest;`.
The two SHORT/BYTE members are planted at each side's LIVE offsets
(ctx['off']: exe header comments vs build PDB -- nothing pinned), and the
MIRROR_BAM global is planted per side (exe .data dword 0x8F8E14, ours the
map static ?MIRROR_BAM@CGameAnimationType@@2HA) as a host write outside the
diff.  Sets cover the gate-off arm and, gate on, gt / lt / eq / negative
direction / extend 0xFF compared as an unsigned zero-extended byte.
returns 'u32' pins the full BOOL 0/1; no writes, no calls.
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLarge::IsMirroring',
    'short': 'CGameAnimationTypeMonsterLarge::IsMirroring',
    'exe': 0x6b2a60,
    'ours': ('map', '?IsMirroring@CGameAnimationTypeMonsterLarge@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLarge',
    'this_size': 0x980,
    'members': ('m_currentBamDirection', 'm_extendDirectionTest'),
    'field_mapped': True,
    'extra': {
        'mirror_orig': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(off['m_currentBamDirection'], struct.pack('<h', inp['dir']))
    m.set_this(off['m_extendDirectionTest'], struct.pack('<B', inp['ext']))
    m.uc.mem_write(addrs['mirror_' + side], struct.pack('<I', inp['mirror']))
    return m


SETS = {
    'gate-off-gt': dict(mirror=0, dir=5, ext=1),
    'on-gt': dict(mirror=1, dir=5, ext=1),
    'on-lt': dict(mirror=1, dir=1, ext=5),
    'on-eq': dict(mirror=1, dir=2, ext=2),
    'on-neg': dict(mirror=1, dir=-2, ext=0),
    'on-ext-ff-gt': dict(mirror=1, dir=300, ext=255),
    'on-ext-ff-lt': dict(mirror=1, dir=200, ext=255),
}
