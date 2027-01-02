"""0x6C40B0 CGameAnimationTypeCharacter::CGameAnimationTypeCharacter ctor.

First switch animationID & 0xF (nibble 0/1/5 -> sndFreq 5; default 4 +
FAL_01B), then animationID & 0xF00 groups 0x000..0x500 over low nibbles
0..5 and the high-nibble 0/nonzero string branches (armor/paper-doll/
height-code tables; default asserts for bad nibbles and group >0x500).
Four CVidPalette ctors, five body cells + weapon/shield/helmet palettes,
MIRROR_BAM-independent; ChangeDirection real.  Fixture: anim_ctor.py.

Left out: id 0x200, the human man with a wizard's body. Ours gives him the
men's weapons (WQL), the exe the women's (DEVIATION in the source)."""

import anim_ctor

CASE = anim_ctor.prepare({
    'name': 'CGameAnimationTypeCharacter::CGameAnimationTypeCharacter',
    'short': 'Character::ctor',
    'exe': 0x6C40B0,
    'ours': 'CGameAnimationTypeCharacter::CGameAnimationTypeCharacter',
    'convention': 'thiscall',
    'this_class': 'CGameAnimationTypeCharacter',
    'this_size': 0x1450,
    'members': ('m_animationID', 'm_resRef', 'm_resRefPaperDoll',
                'm_heightCode', 'm_heightCodeHelmet',
                'm_heightCodeShieldPaperDoll', 'm_armorCode',
                'm_armorMaxCode', 'm_currentVidCell', 'm_g1VidCellBase',
                'm_charPalette', 'm_weaponPalette', 'm_shieldPalette',
                'm_helmetPalette', 'm_bEquipHelmet', 'm_falseColor',
                'm_nSndFreq', 'm_extendDirectionTest'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'anchor': 'm_g1VidCellBase',
    'returns': 'ptr',
})


def build(side, inp, pe, addrs, ctx):
    return anim_ctor.build_anim(CASE, side, inp, pe, addrs, ctx)


SETS = {'g000-h0-n0': {'facing': 3, 'id': 0},
 'g000-h0-n1': {'facing': 3, 'id': 1},
 'g000-h0-n2': {'facing': 3, 'id': 2},
 'g000-h0-n3': {'facing': 3, 'id': 3},
 'g000-h0-n4': {'facing': 3, 'id': 4},
 'g000-h0-n5': {'facing': 3, 'id': 5},
 'g000-h1-n0': {'facing': 3, 'id': 16},
 'g000-h1-n1': {'facing': 3, 'id': 17},
 'g000-h1-n2': {'facing': 3, 'id': 18},
 'g000-h1-n3': {'facing': 3, 'id': 19},
 'g000-h1-n4': {'facing': 3, 'id': 20},
 'g000-h1-n5': {'facing': 3, 'id': 21},
 'g000-n6-assert': {'facing': 3, 'id': 6},
 'g100-h0-n0': {'facing': 3, 'id': 256},
 'g100-h0-n1': {'facing': 3, 'id': 257},
 'g100-h0-n2': {'facing': 3, 'id': 258},
 'g100-h0-n3': {'facing': 3, 'id': 259},
 'g100-h0-n4': {'facing': 3, 'id': 260},
 'g100-h0-n5': {'facing': 3, 'id': 261},
 'g100-h1-n0': {'facing': 3, 'id': 272},
 'g100-h1-n1': {'facing': 3, 'id': 273},
 'g100-h1-n2': {'facing': 3, 'id': 274},
 'g100-h1-n3': {'facing': 3, 'id': 275},
 'g100-h1-n4': {'facing': 3, 'id': 276},
 'g100-h1-n5': {'facing': 3, 'id': 277},
 'g100-n6-assert': {'facing': 3, 'id': 262},
 'g200-h0-n1': {'facing': 3, 'id': 513},
 'g200-h0-n2': {'facing': 3, 'id': 514},
 'g200-h0-n3': {'facing': 3, 'id': 515},
 'g200-h0-n4': {'facing': 3, 'id': 516},
 'g200-h0-n5': {'facing': 3, 'id': 517},
 'g200-h1-n0': {'facing': 3, 'id': 528},
 'g200-h1-n1': {'facing': 3, 'id': 529},
 'g200-h1-n2': {'facing': 3, 'id': 530},
 'g200-h1-n3': {'facing': 3, 'id': 531},
 'g200-h1-n4': {'facing': 3, 'id': 532},
 'g200-h1-n5': {'facing': 3, 'id': 533},
 'g200-n6-assert': {'facing': 3, 'id': 518},
 'g300-h0-n0': {'facing': 3, 'id': 768},
 'g300-h0-n1': {'facing': 3, 'id': 769},
 'g300-h0-n2': {'facing': 3, 'id': 770},
 'g300-h0-n3': {'facing': 3, 'id': 771},
 'g300-h0-n4': {'facing': 3, 'id': 772},
 'g300-h0-n5': {'facing': 3, 'id': 773},
 'g300-h1-n0': {'facing': 3, 'id': 784},
 'g300-h1-n1': {'facing': 3, 'id': 785},
 'g300-h1-n2': {'facing': 3, 'id': 786},
 'g300-h1-n3': {'facing': 3, 'id': 787},
 'g300-h1-n4': {'facing': 3, 'id': 788},
 'g300-h1-n5': {'facing': 3, 'id': 789},
 'g300-n6-assert': {'facing': 3, 'id': 774},
 'g400-h0-n0': {'facing': 3, 'id': 1024},
 'g400-h0-n1': {'facing': 3, 'id': 1025},
 'g400-h0-n2': {'facing': 3, 'id': 1026},
 'g400-h0-n3': {'facing': 3, 'id': 1027},
 'g400-h0-n4': {'facing': 3, 'id': 1028},
 'g400-h0-n5-assert': {'facing': 3, 'id': 1029},
 'g400-n6-assert': {'facing': 3, 'id': 1030},
 'g500-h0-n0': {'facing': 3, 'id': 1280},
 'g500-h0-n1': {'facing': 3, 'id': 1281},
 'g500-h0-n2': {'facing': 3, 'id': 1282},
 'g500-h0-n3': {'facing': 3, 'id': 1283},
 'g500-h0-n4': {'facing': 3, 'id': 1284},
 'g500-h0-n5': {'facing': 3, 'id': 1285},
 'g500-h1-n0': {'facing': 3, 'id': 1296},
 'g500-h1-n1': {'facing': 3, 'id': 1297},
 'g500-h1-n1-assert': {'facing': 3, 'id': 1297},
 'g500-h1-n2': {'facing': 3, 'id': 1298},
 'g500-h1-n3': {'facing': 3, 'id': 1299},
 'g500-h1-n4': {'facing': 3, 'id': 1300},
 'g500-h1-n5': {'facing': 3, 'id': 1301},
 'g500-n6-assert': {'facing': 3, 'id': 1286},
 'g600-default-assert': {'facing': 3, 'id': 1536}}
