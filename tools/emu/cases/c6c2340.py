"""0x6C2340 CGameAnimationTypeMonsterAnkheg::CGameAnimationTypeMonsterAnkheg ctor.

animationID & 0xF00 switch: only 0x000 valid (MAKH, scale 6, ellipse
24x18, personalSpace 5); default UtilAssert(m_currentVidCell != NULL
&& m_currentVidCellHole != NULL).  MIRROR_BAM gates the extend/hole
SetResRefs and clears six m_bShadowOn flags.  Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterAnkheg::'
             'CGameAnimationTypeMonsterAnkheg'),
    'short': 'MonsterAnkheg::ctor',
    'exe': 0x6C2340,
    'ours': ('CGameAnimationTypeMonsterAnkheg::'
             'CGameAnimationTypeMonsterAnkheg'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterAnkheg',
    'this_size': 0xE60,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_currentVidCellHole', 'm_g1VidCellBase',
                'm_g1VidCellExtend', 'm_g1VidCellHoleBase',
                'm_g1VidCellHoleExtend', 'm_bAboveGround',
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
    'g000': dict(id=0x000, facing=3),
    'g000-mirror': dict(id=0x000, facing=10, mirror=1),
    'g100-default-assert': dict(id=0x100, facing=3),
}
