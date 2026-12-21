"""0x6DD8C0 CGameAnimationTypeCharacterOld::IncrementFrame().

Survey-337 batch 7 row.  Body (exe 0x6DD8C0): UTIL_ASSERT(m_currentVidCell != NULL); body FrameAdvance; m_currentVidCellShadow->FrameAdvance() UNCONDITIONALLY; if weapon != NULL && weapon->GetResRef().IsValid() weapon FrameAdvance; if shield != NULL shield FrameAdvance; if helmet != NULL helmet FrameAdvance (tail jump).
Ours (src/CGameAnimationTypeCharacterOld.cpp:1848/1871) is the same shape.  The weapon gate is
CResRef::IsValid at weapon+0xAC (exe 0x78AA20 returns a char* and the
caller tests the pointer then byte[0] != 0; ours returns BOOL at
?IsValid@CResRef@@QBEHXZ); the stub returns a planted nonzero-byte
buffer for valid and 0 for invalid (c6c5fb0 precedent).  Shadow is
planted non-NULL in every reachable set (the shadow deref has no
NULL gate in either side).  Cells use fake vtable slot 0 ->
CVidCell::FrameAdvance (exe 0x7ADFE0 / ours map); decrement compares
the four/five word writes at cell+0xC4.  All cells are separate
identical blocks; member offsets come from ctx['off'] (ours shifted
+4 for this class: 0x410 vs 0x414).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacterOld::IncrementFrame',
    'short': 'AnimTypeCharacterOld::IncrementFrame',
    'exe': 0x6dd8c0,
    'ours': ('map', '?IncrementFrame@CGameAnimationTypeCharacterOld@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34a0,
    'members': ('m_currentVidCell', 'm_currentVidCellShadow',
                'm_currentVidCellWeapon', 'm_currentVidCellShield',
                'm_currentVidCellHelmet'),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'rr_orig': 0x78AA20,
        'rr_ours': ('map', '?IsValid@CResRef@@QBEHXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cells = dict(body=blk_alloc(0x100), shadow=blk_alloc(0x100),
                 weapon=blk_alloc(0x100), shield=blk_alloc(0x100),
                 helmet=blk_alloc(0x100))
    vt = blk_alloc(8)
    vstr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(vstr, b'A\0\0\0')
    for k, blk in cells.items():
        m.uc.mem_write(blk + 0xC4,
                       struct.pack('<H', inp[k + 'frame'] & 0xFFFF))
        m.uc.mem_write(blk, struct.pack('<I', vt))
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['null'] else cells['body']))
    m.set_this(off['m_currentVidCellShadow'],
               struct.pack('<I', cells['shadow']))
    m.set_this(off['m_currentVidCellWeapon'],
               struct.pack('<I', cells['weapon'] if inp['weapon'] else 0))
    m.set_this(off['m_currentVidCellShield'],
               struct.pack('<I', cells['shield'] if inp['shield'] else 0))
    m.set_this(off['m_currentVidCellHelmet'],
               struct.pack('<I', cells['helmet'] if inp['helmet'] else 0))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CResRef::IsValid', 'kind': 'code',
                'addr': addrs['rr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': vstr if inp['wvalid'] else 0}})
    return m


def _s(**kw):
    base = dict(null=0, weapon=0, wvalid=0, shield=0, helmet=0,
                bodyframe=5, shadowframe=7, weaponframe=9,
                shieldframe=11, helmetframe=13)
    base.update(kw)
    return base


SETS = {
    'shadow-only': _s(),
    'weapon-valid': _s(weapon=1, wvalid=1),
    'weapon-invalid': _s(weapon=1, wvalid=0),
    'shield-helmet': _s(shield=1, helmet=1),
    'all-valid': _s(weapon=1, wvalid=1, shield=1, helmet=1),
    'all-invalid-weapon': _s(weapon=1, wvalid=0, shield=1, helmet=1),
    'valid-weapon-shield': _s(weapon=1, wvalid=1, shield=1),
    'valid-weapon-helmet': _s(weapon=1, wvalid=1, helmet=1),
    'all-zero-frames': _s(weapon=1, wvalid=1, shield=1, helmet=1,
                          bodyframe=0, shadowframe=0, weaponframe=0,
                          shieldframe=0, helmetframe=0),
    'all-edges': _s(weapon=1, wvalid=1, shield=1, helmet=1,
                    bodyframe=0x8000, shadowframe=0xFFFF, weaponframe=1,
                    shieldframe=0x7FFF, helmetframe=0xFFFE),
    'gate-null': _s(null=1),
    'gate-null-layers': _s(null=1, weapon=1, wvalid=1, shield=1, helmet=1),
}
