"""0x6CC490 CGameAnimationTypeCharacter::IncrementFrame().

Survey-337 batch 7 row.  Body (exe 0x6CC490): UTIL_ASSERT(m_currentVidCell != NULL); body FrameAdvance; if weapon != NULL weapon FrameAdvance; if shield != NULL shield FrameAdvance; if helmet != NULL helmet FrameAdvance (last is a tail virtual jump).
Ours (src/CGameAnimationTypeCharacter.cpp) is the same bodyshape (Character is packed to the
exe layout: m_currentVidCell at +0x414 on both sides, no layout drift).
Cells are planted at the live side offsets (ctx['off']) in identical
blocks with a fake vtable slot 0 -> CVidCell::FrameAdvance stub; the
ordered receiver call list (body, weapon, shield, helmet) and the
word decrements at cell+0xC4 are the comparison.  NULL body drives
the entry UTIL_ASSERT (noreturn stub both sides, masked args).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeCharacter::IncrementFrame',
    'short': 'AnimTypeCharacter::IncrementFrame',
    'exe': 0x6cc490,
    'ours': ('map', '?IncrementFrame@CGameAnimationTypeCharacter@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1440,
    'members': ('m_currentVidCell', 'm_currentVidCellWeapon',
                'm_currentVidCellShield', 'm_currentVidCellHelmet'),
    'field_mapped': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'fa_orig': 0x7ADFE0,
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cells = dict(body=blk_alloc(0x100), weapon=blk_alloc(0x100),
                 shield=blk_alloc(0x100), helmet=blk_alloc(0x100))
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    for k, blk in cells.items():
        m.uc.mem_write(blk + 0xC4,
                       struct.pack('<H', inp[k + 'frame'] & 0xFFFF))
        m.uc.mem_write(blk, struct.pack('<I', vt))
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['null'] else cells['body']))
    for layer in ('weapon', 'shield', 'helmet'):
        m.set_this(off['m_currentVidCell' + layer.capitalize()],
                   struct.pack('<I', cells[layer] if inp[layer] else 0))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    return m


def _s(**kw):
    base = dict(null=0, weapon=0, shield=0, helmet=0,
                bodyframe=5, weaponframe=7, shieldframe=9,
                helmetframe=11)
    base.update(kw)
    return base


SETS = {
    'body-only': _s(),
    'weapon-only': _s(weapon=1),
    'shield-only': _s(shield=1),
    'helmet-only': _s(helmet=1),
    'all-layers': _s(weapon=1, shield=1, helmet=1),
    'mixed-w-h': _s(weapon=1, helmet=1),
    'mixed-s-h': _s(shield=1, helmet=1),
    'all-zero-frames': _s(weapon=1, shield=1, helmet=1,
                          bodyframe=0, weaponframe=0, shieldframe=0,
                          helmetframe=0),
    'all-edges': _s(weapon=1, shield=1, helmet=1, bodyframe=0x8000,
                    weaponframe=0xFFFF, shieldframe=1, helmetframe=0x7FFF),
    'gate-null': _s(null=1),
    'gate-null-layers': _s(null=1, weapon=1, shield=1, helmet=1),
}
