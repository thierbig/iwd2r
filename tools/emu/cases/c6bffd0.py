"""0x6BFFD0 CGameAnimationTypeMonsterLayeredSpell::IncrementFrame().

Survey-337 batch 7 row.  Body (exe 0x6BFFD0): UTIL_ASSERT(m_currentVidCell != NULL); m_currentVidCell->FrameAdvance() (virtual slot 0); if (m_currentVidCellWeapon != NULL) m_currentVidCellWeapon->FrameAdvance().
Ours (src/CGameAnimationTypeMonsterLayeredSpell.cpp) is the same shape.  Both cells are planted
at each side's live offsets (ctx['off']); the body and weapon
blocks carry identical fake CVidCell blocks (fake vtable slot 0
-> CVidCell::FrameAdvance stub, exe 0x7ADFE0 / ours map), so the
ordered call receivers and the word decrements at cell+0xC4
compare across sides.  The NULL-body set drives the entry
UTIL_ASSERT (stubbed noreturn on both sides, args masked).
"""

import struct

CASE = {
    'name': 'CGameAnimationTypeMonsterLayeredSpell::IncrementFrame',
    'short': 'AnimTypeMonsterLayeredSpell::IncrementFrame',
    'exe': 0x6bffd0,
    'ours': ('map', '?IncrementFrame@CGameAnimationTypeMonsterLayeredSpell@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayeredSpell',
    'this_size': 0xb40,
    'members': ('m_currentVidCell', 'm_currentVidCellWeapon'),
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
    body = blk_alloc(0x100)
    weapon = blk_alloc(0x100)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    for blk, frm in ((body, inp['bframe']), (weapon, inp['wframe'])):
        m.uc.mem_write(blk + 0xC4, struct.pack('<H', frm & 0xFFFF))
        m.uc.mem_write(blk, struct.pack('<I', vt))
    m.uc.mem_write(vt, struct.pack('<I', addrs['fa_' + side]))
    m.set_this(off['m_currentVidCell'],
               struct.pack('<I', 0 if inp['null'] else body))
    m.set_this(off['m_currentVidCellWeapon'],
               struct.pack('<I', weapon if inp['weapon'] else 0))
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    return m


SETS = {
    'body-only': dict(null=0, weapon=0, bframe=5, wframe=7),
    'both-mid': dict(null=0, weapon=1, bframe=5, wframe=7),
    'both-zero': dict(null=0, weapon=1, bframe=0, wframe=0),
    'both-edges': dict(null=0, weapon=1, bframe=0x8000, wframe=0xFFFF),
    'both-one': dict(null=0, weapon=1, bframe=1, wframe=0x1234),
    'gate-null': dict(null=1, weapon=0, bframe=5, wframe=7),
    'gate-null-weapon': dict(null=1, weapon=1, bframe=5, wframe=7),
}
