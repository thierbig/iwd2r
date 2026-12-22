"""0x6B0A00 CGameAnimationTypeMonsterLarge::CGameAnimationTypeMonsterLarge ctor.

Only animation group 0x000 is valid ((animationID & 0xF00) != 0 hits
UtilAssert); MIRROR_BAM gates the extend SetResRef/SetPalette and
SetPaletteEntry(GetTransparentColor) tail.  Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeMonsterLarge::CGameAnimationTypeMonsterLarge',
    'short': 'MonsterLarge::ctor',
    'exe': 0x6B0A00,
    'ours': 'CGameAnimationTypeMonsterLarge::CGameAnimationTypeMonsterLarge',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterLarge',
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
    'g000-id0': dict(id=0x000, facing=3),
    'g000-id5': dict(id=0x005, facing=10),
    'g000-id5-mirror': dict(id=0x005, facing=10, mirror=1),
    'g100-default-assert': dict(id=0x100, facing=3),
}
