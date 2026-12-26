"""0x6ADA70 CGameAnimationTypeMonsterOld::CGameAnimationTypeMonsterOld ctor.

animationID & 0xF00 switch over 0x000..0xE00 with low-nibble sub-arms
(MBAS_GR, MBER_BL/CA/PO, MDOG_WI/WA/MO, MDOP_GR, MGHL/RE/GA,
MSLI_GR/OL/MU/OC, MSPI GI/HU/PH/SW/WR, MWLF WO/DI/WI/VA/DR,
MXVT/MTAS, MZOM combat rounds, MWER/MGWE) + default assert; each
sub-arm's CVidBitmap SetResRef (field_7AA) is stubbed inline_ok and its
m_bDoubleSize store compares.  MIRROR_BAM gates extend SetResRef /
SetPalette and SetPaletteEntry / shadow flags.  Fixture: anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeMonsterOld::CGameAnimationTypeMonsterOld',
    'short': 'MonsterOld::ctor',
    'exe': 0x6ADA70,
    'ours': 'CGameAnimationTypeMonsterOld::CGameAnimationTypeMonsterOld',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterOld',
    'this_size': 0x870,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_g1VidCellBase', 'm_g1VidCellExtend', 'm_charPalette',
                'm_falseColor', 'field_7A6', 'field_7AA',
                'm_bDetectedByInfravision', 'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {'g000-mirror': {'facing': 3, 'id': 0, 'mirror': 1},
 'g000-n0': {'facing': 3, 'id': 0},
 'g000-n1': {'facing': 3, 'id': 1},
 'g000-n2-assert': {'facing': 3, 'id': 2},
 'g100-mirror': {'facing': 3, 'id': 256, 'mirror': 1},
 'g100-n0': {'facing': 3, 'id': 256},
 'g100-n1': {'facing': 3, 'id': 257},
 'g200-n0': {'facing': 3, 'id': 512},
 'g200-n1': {'facing': 3, 'id': 513},
 'g200-n2': {'facing': 3, 'id': 514},
 'g200-n3': {'facing': 3, 'id': 515},
 'g400-n0': {'facing': 3, 'id': 1024},
 'g400-n1': {'facing': 3, 'id': 1025},
 'g400-n2': {'facing': 3, 'id': 1026},
 'g400-n3': {'facing': 3, 'id': 1027},
 'g500-n0': {'facing': 3, 'id': 1280},
 'g500-n1': {'facing': 3, 'id': 1281},
 'g600': {'facing': 3, 'id': 1536},
 'g700-n0': {'facing': 3, 'id': 1792},
 'g700-n1': {'facing': 3, 'id': 1793},
 'g700-n2': {'facing': 3, 'id': 1794},
 'g700-n3': {'facing': 3, 'id': 1795},
 'g800': {'facing': 3, 'id': 2048},
 'g900-n0': {'facing': 3, 'id': 2304},
 'g900-n1': {'facing': 3, 'id': 2305},
 'g900-n2': {'facing': 3, 'id': 2306},
 'g900-n3': {'facing': 3, 'id': 2307},
 'g900-n4': {'facing': 3, 'id': 2308},
 'g900-n5': {'facing': 3, 'id': 2309},
 'ga00-n0': {'facing': 3, 'id': 2560},
 'ga00-n1': {'facing': 3, 'id': 2561},
 'ga00-n2': {'facing': 3, 'id': 2562},
 'ga00-n3': {'facing': 3, 'id': 2563},
 'ga00-n4': {'facing': 3, 'id': 2564},
 'ga00-n5': {'facing': 3, 'id': 2565},
 'gb00-n0': {'facing': 3, 'id': 2816},
 'gb00-n1': {'facing': 3, 'id': 2817},
 'gb00-n2': {'facing': 3, 'id': 2818},
 'gb00-n3': {'facing': 3, 'id': 2819},
 'gb00-n4': {'facing': 3, 'id': 2820},
 'gb00-n5': {'facing': 3, 'id': 2821},
 'gc00-n0': {'facing': 3, 'id': 3072},
 'gc00-n1': {'facing': 3, 'id': 3073},
 'gc00-n2': {'facing': 3, 'id': 3074},
 'gd00': {'facing': 3, 'id': 3328},
 'gd00-mirror': {'facing': 3, 'id': 3328, 'mirror': 1},
 'ge00-n0': {'facing': 3, 'id': 3584},
 'ge00-n1': {'facing': 3, 'id': 3585},
 'ge00-n2': {'facing': 3, 'id': 3586},
 'gf00-default-assert': {'facing': 3, 'id': 3840}}
