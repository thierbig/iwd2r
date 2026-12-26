"""0x6644B0 CScreenSinglePlayer::ResetViewCharacterPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 159 of the 220
basic blocks of the original.
No set reaches the assertions at 0x6644E8, 0x664546, 0x664578, 0x664838,
0x66485A, 0x664C87, 0x664CA4, 0x664D2B, 0x664DBC, 0x664DDB, 0x664DF0, 0x664E18,
0x664E5E, 0x664E7D, 0x664E92, 0x664EBA, 0x664EED, 0x664F20, 0x664F74. No set
reaches 0x66465C (CBaldurEngine::FetchString), 0x664667, 0x66467C, 0x66468D,
0x664C7E, 0x664CEF, 0x664CF9, 0x664D03, 0x664D0D, 0x664D17, 0x664D21, 0x664F02,
0x664FEE (CResRef::operator!=), 0x664FFC and 11 further blocks.

Without the fix (0x6647D8 and 0x66480F, the alignment and the empty line after
it) the sets draw-0, draw-1 differ.

Left out: the order in which the ability modifier and the label are asked for.
"""
import world

CASE = world.case(0x6644B0, 3494, 'CScreenSinglePlayer', 'CScreenSinglePlayer::ResetViewCharacterPanel', skip=('CRuleTables::GetAbilityScoreModifier',))

SETS = {
    'draw-0': {'seed': 8, 'set': {'GetShare#0.ret': 0, 'GetShare#0.out2.m_baseStats.m_name': -1}},
    'draw-1': {'seed': 28, 'set': {'GetShare#0.ret': 0, 'GetShare#0.out2.m_baseStats.m_name': -1}},
    'draw-2': {'seed': 0, 'set': {'GetShare#0.ret': 0, 'GetShare#0.out2.m_baseStats.m_name': -1}},
    'draw-3': {'seed': 1, 'set': {'GetShare#0.ret': 0, 'GetShare#0.out2.m_baseStats.m_name': -1}},
    'draw-4': {'seed': 2, 'set': {'GetShare#0.ret': 0, 'GetShare#0.out2.m_baseStats.m_name': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
