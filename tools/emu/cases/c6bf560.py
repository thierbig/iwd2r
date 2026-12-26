"""0x6BF560 CGameAnimationTypeMonsterLayeredSpell::CGameAnimationTypeMonsterLayeredSpell ctor.

switch on animationID & 0xF00 (0x6BF6D3): 0x000 MSIR, 0x100 UVOL (invulnerable,
falseColor 0), 0x200 MOGM (dualAttack, ellipse), 0x300 MDKN (scale 7,
dualAttack, falseColor 0) + default UtilAssert.  MIRROR_BAM gates
extend SetResRef/SetPalette and SetPaletteEntry / shadow flags.  The
CString m_weaponResRef[2] array ctor is stubbed inline_ok.  The ids
carry the class's own high digit (0x2000, CGameAnimationType::
SetAnimationType 0x6A1800): without it a missing mask went unseen.
Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterLayeredSpell::'
             'CGameAnimationTypeMonsterLayeredSpell'),
    'short': 'MonsterLayeredSpell::ctor',
    'exe': 0x6BF560,
    'ours': ('CGameAnimationTypeMonsterLayeredSpell::'
             'CGameAnimationTypeMonsterLayeredSpell'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayeredSpell',
    'this_size': 0xB60,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_charPalette',
                'm_weaponPalette', 'm_weaponResRef', 'm_falseColor',
                'm_bDualAttack', 'm_bInvulnerable',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {
    'id-000': dict(id=0x2000, facing=3),
    'id-100': dict(id=0x2100, facing=5),
    'id-100-mirror': dict(id=0x2100, facing=10, mirror=1),
    'id-200': dict(id=0x2200, facing=3),
    'id-200-mirror': dict(id=0x2200, facing=3, mirror=1),
    'id-300': dict(id=0x2300, facing=3),
    'id-300-mirror': dict(id=0x2300, facing=3, mirror=1),
    'id-400-default-assert': dict(id=0x2400, facing=3),
}
