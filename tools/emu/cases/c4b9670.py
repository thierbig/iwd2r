"""0x4B9670 CGameEffectKnock::ApplyEffect(this, CGameSprite*) -- knock
effect: mark the effect done and report success.

Evidence docs/evidence/4B9670.md: `mov eax,1; mov [ecx+0x110],eax; ret 4`
-- store TRUE into m_done (/* 0110 */, inherited from CGameEffect,
src/CGameEffect.h:344), return TRUE; pSprite is never read.  Ours
(src/CGameEffect.cpp:13390) is byte-for-byte the same contract.  The
pSprite argument is pushed as a valid reference block even though both
bodies ignore it.  field_mapped through CGameEffectKnock so the
inherited m_done offset resolves on both sides; sets poison the field
first (zero, garbage, already-TRUE) to show the store overwrites it.
"""

import struct

CASE = {
    'name': 'CGameEffectKnock::ApplyEffect',
    'short': 'EffectKnock::ApplyEffect',
    'exe': 0x4B9670,
    'ours': '?ApplyEffect@CGameEffectKnock@@UAEHPAVCGameSprite@@@Z',
    'convention': 'thiscall',
    'this_class': 'CGameEffectKnock',
    'this_size': 0x140,
    'members': ('m_done',),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x140)
    sprite = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x140,
                [('pSprite', sprite, 0x10, 'ref')])
    m.set_this(ctx['off'][side]['m_done'],
               struct.pack('<I', inp['m_done']))
    return m


SETS = {
    'set1-zero':    dict(m_done=0),
    'set2-garbage': dict(m_done=0x55AA55AA),
    'set3-true':    dict(m_done=1),
}
