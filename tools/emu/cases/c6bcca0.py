"""0x6BCCA0 CGameAnimationTypeMonsterLayered::CGameAnimationTypeMonsterLayered ctor.

animationID & 0xF00 switch 0x000 (MGNL/S1/HB) / 0x100 (MHOB/S1/BW) /
0x200 (MKOB/SS/BW) + default UtilAssert; two palettes constructed,
MIRROR_BAM gates extend SetResRef/SetPalette and SetPaletteEntry.  The
CString m_weaponResRef[2] array ctor (construct_array) is stubbed
inline_ok.  Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterLayered::'
             'CGameAnimationTypeMonsterLayered'),
    'short': 'MonsterLayered::ctor',
    'exe': 0x6BCCA0,
    'ours': ('CGameAnimationTypeMonsterLayered::'
             'CGameAnimationTypeMonsterLayered'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLayered',
    'this_size': 0xB50,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_charPalette',
                'm_weaponPalette', 'm_weaponResRef',
                'm_nMeleeWeaponReady', 'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {
    'g000': dict(id=0x000, facing=3),
    'g100': dict(id=0x100, facing=5),
    'g200': dict(id=0x200, facing=3),
    'g200-mirror': dict(id=0x200, facing=10, mirror=1),
    'g300-default-assert': dict(id=0x300, facing=3),
}
