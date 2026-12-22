"""0x6D0520 CGameAnimationTypeCharacterOld::CGameAnimationTypeCharacterOld ctor.

First low-nibble switch (0/1/5 sndFreq 5; else 4 + FAL_01B); group
switch: groups 0x000..0x300 all UTIL_ASSERT_MSG("Old animation code")
(noreturn stub on both sides), group 0x400 low-nibble 0..5 arm table
+ default assert, any other group hits the outer default assert.
MIRROR_BAM gates extend/shadow SetResRefs, char palette extends and
weapon/shield/helmet extends; ChangeDirection real.  The big 34 KB
class has dozens of embedded cells and four palettes; fixture:
anim_ctor.py (anchor m_g1VidCellBase, shift +4)."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeCharacterOld::'
             'CGameAnimationTypeCharacterOld'),
    'short': 'CharacterOld::ctor',
    'exe': 0x6D0520,
    'ours': ('CGameAnimationTypeCharacterOld::'
             'CGameAnimationTypeCharacterOld'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacterOld',
    'this_size': 0x34C0,
    'members': ('m_animationID', 'm_resRef', 'm_shadowResRef',
                'm_heightCode', 'm_heightCodeHelmet', 'm_armorCode',
                'm_armorMaxCode', 'm_currentVidCell', 'm_g1VidCellBase',
                'm_g1VidCellExtend', 'm_charPalette', 'm_weaponPalette',
                'm_shieldPalette', 'm_helmetPalette',
                'm_currentVidCellShadow', 'm_currentVidCellShadowBase',
                'm_falseColor', 'm_bEquipHelmet',
                'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {'g000-old-assert': {'facing': 3, 'id': 0},
 'g100-old-assert': {'facing': 3, 'id': 256},
 'g200-old-assert': {'facing': 3, 'id': 512},
 'g300-old-assert': {'facing': 3, 'id': 768},
 'g400-n0': {'facing': 3, 'id': 1024},
 'g400-n0-mirror': {'facing': 10, 'id': 1024, 'mirror': 1},
 'g400-n1': {'facing': 3, 'id': 1025},
 'g400-n1-mirror': {'facing': 10, 'id': 1025, 'mirror': 1},
 'g400-n2': {'facing': 3, 'id': 1026},
 'g400-n3': {'facing': 3, 'id': 1027},
 'g400-n4': {'facing': 3, 'id': 1028},
 'g400-n4-mirror': {'facing': 3, 'id': 1028, 'mirror': 1},
 'g400-n5': {'facing': 3, 'id': 1029},
 'g400-n6-assert': {'facing': 3, 'id': 1030},
 'g500-default-assert': {'facing': 3, 'id': 1280}}
