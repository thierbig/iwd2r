"""0x584FA0 IcewindMisc::IsAcquatic(CGameSprite*) -> BOOLEAN [static].

Animation-id switch only (end 0x584FE8; NO NULL assert, NO calls):
  1. `mov ecx,[eax+0x50f0]` (0x584FA4) m_animation.m_animation ptr;
     `mov ax, word [ecx+4]` (0x584FAC) m_animationID.
  2. split compare: ==0xE7E8 -> TRUE; < branch subtracts 0xE238,
     +0x1A, +0x156 -> hits 0xE238 / 0xE252 / 0xE3A8; > branch
     subtracts 0xE7F9, +0xC12, +0x10 -> hits 0xE7F9 / 0xE90B /
     0xE91B.  Default FALSE (0x584FCC / 0x584FE2).

Fixture: fake CGameSprite blob (0x5100 -- spans the 0x50F0 anim-ptr
field) with the anim ptr and the CGameAnimationType id word seeded
per side (exe literals 0x50F0/+4 vs layout.our_offsets CGameSprite +
CGameAnimation / CGameAnimationType, exactly the IsOutsider c584cb0
lane).  No stubs at all -- the body makes no calls.  Return contract:
BOOLEAN al.
"""

import struct

CASE = {
    'name': 'IcewindMisc::IsAcquatic',
    'short': 'IsAcquatic',
    'exe': 0x584FA0,
    'ours': ('map', '?IsAcquatic@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x5100,        # fake CGameSprite blob: spans 0x50F0
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'vptr_norm': False,
    'extra': {},
}

# exe literals: m_animation.m_animation ptr 0x50F0 (0x584FA4),
# m_animationID +4 (0x584FAC).
_EXE_OFFS = {'animPtr': 0x50F0, 'animId': 4}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    spr = blk_alloc(0x5100)     # fake CGameSprite (arg1 + state anchor)
    anim = blk_alloc(8)         # CGameAnimationType block (id word)
    cells = blk_alloc(4)        # the 1 scalar arg cell

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        anim_ptr = (layout.our_offsets(pdb, 'CGameSprite')['m_animation'][0]
                    + layout.our_offsets(pdb, 'CGameAnimation')
                    ['m_animation'][0])
        anim_id = (layout.our_offsets(pdb, 'CGameAnimationType')
                   ['m_animationID'][0])
    else:
        anim_ptr = _EXE_OFFS['animPtr']
        anim_id = _EXE_OFFS['animId']

    m = Machine(side, pe, addrs[side], 'cdecl', spr, 0x5100,
                [('pSprite', cells, 4, 'val')])
    m.uc.mem_write(cells, pack('<I', spr))

    # seed the anim pointer and the id word.
    m.uc.mem_write(spr + anim_ptr, pack('<I', anim))
    m.uc.mem_write(anim + anim_id, pack('<H', inp['animId']))
    return m


_BASE = dict(animId=0x1234)

SETS = {k: dict(_BASE, **v) for k, v in {
    # all seven TRUE arms, exe compare order:
    's1-water-weird':  dict(animId=0xE7E8),   # == split point
    's2-drowned':      dict(animId=0xE238),   # < branch, sub 0xE238
    's3-elemental-w':  dict(animId=0xE252),   # < branch, sub +0x1A
    's4-troll-scrag':  dict(animId=0xE3A8),   # < branch, sub +0x156
    's5-elemental-wt': dict(animId=0xE7F9),   # > branch, sub 0xE7F9
    's6-sahuagin':     dict(animId=0xE90B),   # > branch, sub +0xC12
    's7-sahuagin-lg':  dict(animId=0xE91B),   # > branch, sub +0x10
    # boundary misses just outside each hit:
    's8-below-first':  dict(animId=0xE237),
    's9-above-last':   dict(animId=0xE91C),
    # in-gap miss and zero.
    's10-gap':         dict(animId=0xE253),
    's11-zero':        dict(animId=0),
}.items()}
