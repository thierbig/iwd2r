"""0x6B23B0 CGameAnimationTypeMonsterLarge16::CGameAnimationTypeMonsterLarge16 ctor.

animationID & 0xF00 switch 0x000 (MWYV, falseColor FALSE, scale 8) /
0x100 (MCAR, falseColor FALSE, scale 6, blood 56) + default assert;
MIRROR_BAM gates extend SetResRef/SetPalette and the shadow-flag tail
(falseColor is FALSE for both valid arms).  Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterLarge16::'
             'CGameAnimationTypeMonsterLarge16'),
    'short': 'MonsterLarge16::ctor',
    'exe': 0x6B23B0,
    'ours': ('CGameAnimationTypeMonsterLarge16::'
             'CGameAnimationTypeMonsterLarge16'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLarge16',
    'this_size': 0x960,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_charPalette',
                'm_falseColor', 'm_extendDirectionTest'),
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
    'g000-mirror': dict(id=0x000, facing=10, mirror=1),
    'g100': dict(id=0x100, facing=5),
    'g100-mirror': dict(id=0x100, facing=3, mirror=1),
    'g200-default-assert': dict(id=0x200, facing=3),
}
