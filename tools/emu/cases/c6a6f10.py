"""0x6A6F10 CGameAnimationTypeAmbient::CGameAnimationTypeAmbient ctor.

animationID & 0xF00 switch 0x000..0xB00 (nibble string splits for
0x600..0xA00), default assert; MIRROR_BAM gates the extend SetResRef /
SetPalette and SetPaletteEntry / shadow paths; when !MIRROR_BAM the
m_animationID == 0xC500 special arm sets both shadow flags.  Fixture:
anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeAmbient::CGameAnimationTypeAmbient',
    'short': 'Ambient::ctor',
    'exe': 0x6A6F10,
    'ours': 'CGameAnimationTypeAmbient::CGameAnimationTypeAmbient',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeAmbient',
    'this_size': 0x600,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_charPalette',
                'm_falseColor', 'm_pathSmooth', 'm_listType',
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
    'g100': dict(id=0x100, facing=5),
    'g200': dict(id=0x200, facing=3),
    'g300': dict(id=0x300, facing=3),
    'g400': dict(id=0x400, facing=3),
    'g500': dict(id=0x500, facing=3),
    'g600-lo': dict(id=0x600, facing=3),
    'g600-hi': dict(id=0x610, facing=10),
    'g600-hi-mirror': dict(id=0x610, facing=3, mirror=1),
    'g700-lo': dict(id=0x700, facing=3),
    'g700-hi': dict(id=0x710, facing=3),
    'g800-lo': dict(id=0x800, facing=3),
    'g800-hi': dict(id=0x810, facing=3),
    'g900-lo': dict(id=0x900, facing=3),
    'g900-hi': dict(id=0x910, facing=3),
    'ga00-lo': dict(id=0xA00, facing=3),
    'ga00-hi': dict(id=0xA10, facing=3),
    'ga00-hi-mirror': dict(id=0xA10, facing=10, mirror=1),
    'gb00': dict(id=0xB00, facing=3),
    'g500-c500-special': dict(id=0xC500, facing=3),
    'gc00-default-assert': dict(id=0xC00, facing=3),
}
