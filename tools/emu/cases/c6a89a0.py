"""0x6A89A0 CGameAnimationTypeMonster::CGameAnimationTypeMonster ctor.

animationID & 0xF00 switch over 0x000..0xF00 (all sixteen groups;
0x300 has nested 0x00/0x10/0x20 nibble sub-arms, every path ends at
the shared join 0x6aa9b1 -- no 0x400 fallthrough (ours breaks at
CGameAnimationTypeMonster.cpp:200), and an unmatched nibble joins
SILENTLY, no assert: exe 0x6a8dc2 jne 0x6aa9b1 = set g300-h3-fallthrough's
id 0x330); 0xF00 switches on the low BYTE
over the 22 split-BAM creature ids (0..56) + default assert; 0x000
low-nibble n0/n1 + assert.  Each sub-arm's CVidBitmap field_7D4
SetResRef is stubbed inline_ok and its m_bDoubleSize store compares;
m_combatRounds resrefs in 0xD00 are helper-stubbed.  Fixture:
anim_ctor.py."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeMonster::CGameAnimationTypeMonster',
    'short': 'Monster::ctor',
    'exe': 0x6A89A0,
    'ours': 'CGameAnimationTypeMonster::CGameAnimationTypeMonster',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeMonster',
    'this_size': 0x8B0,
    'members': ('m_animationID', 'm_resRef', 'm_currentVidCell',
                'm_currentVidCellBase', 'm_g1VidCellBase',
                'm_g2VidCellBase', 'm_charPalette', 'm_weaponPalette',
                'm_falseColor', 'field_7D0', 'field_7D4',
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
 'g100-n0': {'facing': 3, 'id': 256},
 'g100-n1': {'facing': 3, 'id': 257},
 'g300-h0-n0': {'facing': 3, 'id': 768},
 'g300-h0-n1-assert': {'facing': 3, 'id': 769},
 'g300-h0-n2': {'facing': 3, 'id': 770},
 'g300-h0-n3-assert': {'facing': 3, 'id': 771},
 'g300-h1-n0': {'facing': 3, 'id': 784},
 'g300-h1-n1': {'facing': 3, 'id': 785},
 'g300-h1-n2-assert': {'facing': 3, 'id': 786},
 'g300-h2-n0': {'facing': 3, 'id': 800},
 'g300-h2-n1': {'facing': 3, 'id': 801},
 'g300-h2-n2-assert': {'facing': 3, 'id': 802},
 'g300-h3-fallthrough': {'facing': 3, 'id': 816},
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
 'gf00-default-assert': {'facing': 3, 'id': 3849},
 'gf00-n0': {'facing': 3, 'id': 3840},
 'gf00-n1': {'facing': 3, 'id': 3841},
 'gf00-n10': {'facing': 3, 'id': 3850},
 'gf00-n11': {'facing': 3, 'id': 3851},
 'gf00-n16': {'facing': 3, 'id': 3856},
 'gf00-n19': {'facing': 3, 'id': 3859},
 'gf00-n2': {'facing': 3, 'id': 3842},
 'gf00-n24': {'facing': 3, 'id': 3864},
 'gf00-n3': {'facing': 3, 'id': 3843},
 'gf00-n36': {'facing': 3, 'id': 3876},
 'gf00-n39': {'facing': 3, 'id': 3879},
 'gf00-n4': {'facing': 3, 'id': 3844},
 'gf00-n41': {'facing': 3, 'id': 3881},
 'gf00-n42': {'facing': 3, 'id': 3882},
 'gf00-n46': {'facing': 3, 'id': 3886},
 'gf00-n47': {'facing': 3, 'id': 3887},
 'gf00-n5': {'facing': 3, 'id': 3845},
 'gf00-n50': {'facing': 3, 'id': 3890},
 'gf00-n56': {'facing': 3, 'id': 3896},
 'gf00-n6': {'facing': 3, 'id': 3846},
 'gf00-n7': {'facing': 3, 'id': 3847},
 'gf00-n8': {'facing': 3, 'id': 3848}}
