"""0x621900 CUIControlButtonMonkPaladinSpecializationSelection::GetHelp, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 34 of the 49
basic blocks of the original.
No set reaches 0x621AB0, 0x621ABD, 0x621ACE, 0x621B1C, 0x621B29, 0x621B3A,
0x621B52, 0x621B5F, 0x621B70, 0x621B88, 0x621B95, 0x621BA6, 0x621C76, 0x621C86
and 1 further blocks.
"""
import world

CASE = world.case(0x621900, 941, 'CUIControlButtonMonkPaladinSpecializationSelection', 'CUIControlButtonMonkPaladinSpecializationSelection::GetHelp')

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 773},
    'draw-4': {'seed': 198},
    'draw-5': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 3}},
    'draw-6': {'seed': 0, 'set': {'arg0.m_startTypeAI.m_nClass': 2}},
    'draw-7': {'seed': 9, 'set': {'arg0.m_startTypeAI.m_nClass': 11}},
    'draw-8': {'seed': 0},
    'draw-9': {'seed': 2},
    'draw-10': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
