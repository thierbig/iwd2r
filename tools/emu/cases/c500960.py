"""0x500960 CMessageSpellHitEffectSecondaryProjectile::
CMessageSpellHitEffectSecondaryProjectile(projectileType, targetId, &pt,
height, caller, target, a7).

Pure field-store ctor, no calls (exe 0x500960..0x5009AA):
    [eax+8]  = arg5          (m_sourceId = caller)
    ecx      = arg1 + 1      (the type+1 store, see below)
    [eax+4]  = arg6          (m_targetId = target)
    word [eax+0xC] = arg1+1  (m_projectileType, the +1 quirk)
    [eax+0xE] = arg2         (m_projectileTargetId)
    [eax]    = 0x84D4F4      (vtable)
    [eax+0x12..0x15] = *arg3 (m_projectileTarget CPoint, 8 bytes via ptr)
    [eax+0x1A] = arg4        (m_height)
    byte [eax+0x1E] = arg7   (field_1E)
    [eax+0x20] = 0           (field_20)
    ret 0x1C (7 stack dwords: type, targetId, &pt, height, caller,
    target, a7)
The +1 on the projectile type is the exe's own arithmetic (inc ecx at
0x500971), mirrored by ours; the sets pin it (1 in -> 2 stored).
vptr_norm over the single vtable store.  Clone of the c4f6b80 shape.
"""

import struct

CASE = {
    'name': 'CMessageSpellHitEffectSecondaryProjectile::'
            'CMessageSpellHitEffectSecondaryProjectile',
    'short': 'CMsgSpellHit2ndProj-ctor',
    'exe': 0x500960,
    'ours': 'CMessageSpellHitEffectSecondaryProjectile::'
            'CMessageSpellHitEffectSecondaryProjectile',
    'convention': 'thiscall',
    'this_class': 'CMessageSpellHitEffectSecondaryProjectile',
    'this_size': 0x24,
    'members': ('m_projectileType', 'm_projectileTargetId',
                'm_projectileTarget', 'm_height', 'field_1E', 'field_20'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    ptb = blk_alloc(8)
    a1 = blk_alloc(4)
    a2 = blk_alloc(4)
    a4 = blk_alloc(4)
    a5 = blk_alloc(4)
    a6 = blk_alloc(4)
    a7 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('projectileType', a1, 4, 'val'),
                 ('projectileTargetId', a2, 4, 'val'),
                 ('projectileTarget', ptb, 8, 'ref'),
                 ('height', a4, 4, 'val'), ('caller', a5, 4, 'val'),
                 ('target', a6, 4, 'val'), ('a7', a7, 4, 'val')])
    m.set_arg('projectileType', 0, struct.pack('<I', inp['ptype']))
    m.set_arg('projectileTargetId', 0, struct.pack('<i', inp['ptargetId']))
    m.set_arg('projectileTarget', 0,
              struct.pack('<ii', inp['px'], inp['py']))
    m.set_arg('height', 0, struct.pack('<i', inp['height']))
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.set_arg('a7', 0, struct.pack('<I', inp['a7']))
    return m


SETS = {
    # ordinary in-game values: type 1 stored as 2
    'set1-normal': dict(ptype=1, ptargetId=3001, px=100, py=200,
                        height=42, caller=1001, target=1002, a7=1),
    # type 0 stored as 1 (the +1 off-by-one edge), zero ids, zero point
    'set2-zero': dict(ptype=0, ptargetId=0, px=0, py=0,
                      height=0, caller=0, target=0, a7=0),
    # negative ids and coordinates, type 0xFFFF wraps to 0 in the word
    'set3-negative': dict(ptype=0xFFFF, ptargetId=-1, px=-50, py=-60,
                          height=-1, caller=-1, target=-1, a7=0xFF),
    # extremes
    'set4-extremes': dict(ptype=0x7FFF, ptargetId=0x7FFFFFFF,
                          px=0x7FFFFFFF, py=-0x80000000,
                          height=0x7FFFFFFF, caller=0x7FFFFFFE,
                          target=-0x7FFFFFF8, a7=0x80),
}
