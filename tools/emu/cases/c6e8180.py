"""0x6E8180 CGameAnimationTypeMonsterIcewindNew::CGameAnimationTypeMonsterIcewindNew ctor.

animationID & 0xF00 switch 0x000/0x100/0x200/0x300/0x400/0x500/0x700
with 0xF0 nibble sub-arms (0x000 00/10/20; 0x100 00/10; 0x200 00/10;
0x400 00/10; 0x500 00/10; 0x700 70/80/90 + Format/UTIL_ASSERT_MSG
default), outer default assert for 0x600/0x800.  field_3416 stays 0 so
the 14-cell base/extend/weapon palette block is skipped; 56 embedded
CVidCell ctors + SetPalette calls, CString field_34E8[3] array
construct_array, CVidBitmap m_bitmap ctor, ChangeDirection real.
Fixture: anim_ctor.py (anchor m_a1VidCellBase)."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': ('CGameAnimationTypeMonsterIcewindNew::'
             'CGameAnimationTypeMonsterIcewindNew'),
    'short': 'MonsterIcewindNew::ctor',
    'exe': 0x6E8180,
    'size': 12512,
    'ours': ('CGameAnimationTypeMonsterIcewindNew::'
             'CGameAnimationTypeMonsterIcewindNew'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonsterIcewindNew',
    'this_size': 0x3510,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_currentVidCellExtend',
                'm_a1VidCellBase', 'm_a1VidCellExtend', 'm_charPalette',
                'm_weaponPalette', 'field_3416', 'm_bitmap',
                'field_34E8', 'field_34DC', 'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_a1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {'g000-h00': {'facing': 3, 'id': 0},
 'g000-h10': {'facing': 3, 'id': 16},
 'g000-h20': {'facing': 3, 'id': 32},
 'g000-h30': {'facing': 3, 'id': 48},
 'g000-mirror': {'facing': 10, 'id': 0, 'mirror': 1},
 'g100-h00': {'facing': 3, 'id': 256},
 'g100-h10': {'facing': 3, 'id': 272},
 'g100-h20': {'facing': 3, 'id': 288},
 'g200-h00': {'facing': 3, 'id': 512},
 'g200-h10': {'facing': 3, 'id': 528},
 'g200-h20': {'facing': 3, 'id': 544},
 'g300': {'facing': 3, 'id': 768},
 'g400-h00': {'facing': 3, 'id': 1024},
 'g400-h10': {'facing': 3, 'id': 1040},
 'g400-h20': {'facing': 3, 'id': 1056},
 'g500-h00': {'facing': 3, 'id': 1280},
 'g500-h10': {'facing': 3, 'id': 1296},
 'g500-h20': {'facing': 3, 'id': 1312},
 'g600-default-assert': {'facing': 3, 'id': 1536},
 'g700-h00-assert': {'facing': 3, 'id': 1792},
 'g700-h60-assert': {'facing': 3, 'id': 1888},
 'g700-h70': {'facing': 3, 'id': 1904},
 'g700-h80': {'facing': 3, 'id': 1920},
 'g700-h90': {'facing': 3, 'id': 1936},
 'g800-default-assert': {'facing': 3, 'id': 2048}}
