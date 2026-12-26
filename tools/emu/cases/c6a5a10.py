"""0x6A5A10 CGameAnimationTypeAmbientStatic::CGameAnimationTypeAmbientStatic ctor.

animationID & 0xF00 switch 0x000..0x700 (nibble string splits for
0x200..0x600) + default assert; MIRROR_BAM gates the extend SetResRef /
SetPalette and the SetPaletteEntry(GetTransparentColor) / m_bShadowOn
pairs.  Fixture: anim_ctor.py (fake video mode + MIRROR_BAM planted)."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeAmbientStatic::'
             'CGameAnimationTypeAmbientStatic'),
    'short': 'AmbientStatic::ctor',
    'exe': 0x6A5A10,
    'ours': ('CGameAnimationTypeAmbientStatic::'
             'CGameAnimationTypeAmbientStatic'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbientStatic',
    'this_size': 0x610,
    'members': ('m_animationID', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_charPalette',
                'm_falseColor', 'm_bInvulnerable', 'm_extendDirectionTest'),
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
    'g200-lo': dict(id=0x200, facing=3),
    'g200-hi': dict(id=0x210, facing=3),
    'g200-hi-mirror': dict(id=0x210, facing=10, mirror=1),
    'g300-lo': dict(id=0x300, facing=3),
    'g300-hi': dict(id=0x310, facing=3),
    'g300-hi-mirror': dict(id=0x310, facing=5, mirror=1),
    'g400-lo': dict(id=0x400, facing=3),
    'g400-hi': dict(id=0x410, facing=3),
    'g500-lo': dict(id=0x500, facing=3),
    'g500-hi': dict(id=0x510, facing=3),
    'g600-lo': dict(id=0x600, facing=3),
    'g600-hi': dict(id=0x610, facing=3),
    'g700': dict(id=0x700, facing=3),
    'g700-mirror': dict(id=0x700, facing=3, mirror=1),
    'g800-default-assert': dict(id=0x800, facing=3),
}
