"""0x621F40 CUIControlButtonCharGenSubRaceSelection::GetHelp, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 31 of the 41
basic blocks of the original.
No set reaches 0x62201D, 0x622021, 0x622045, 0x62204D, 0x622051, 0x622055,
0x622068, 0x622070, 0x62207B, 0x6220F5.
"""
import world

CASE = world.case(0x621F40, 448, 'CUIControlButtonCharGenSubRaceSelection', 'CUIControlButtonCharGenSubRaceSelection::GetHelp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 2, 'arg0.m_nRace': 5}},
    'draw-1': {'seed': 4, 'set': {'this.m_nID': 4}},
    'draw-2': {'seed': 0, 'set': {'this.m_nID': 1}},
    'draw-3': {'seed': 1, 'set': {'this.m_nID': 3}},
    'draw-4': {'seed': 3, 'set': {'this.m_nID': 1}},
    'draw-5': {'seed': 6, 'set': {'this.m_nID': 1}},
    'draw-6': {'seed': 14, 'set': {'this.m_nID': 4}},
    'draw-7': {'seed': 27, 'set': {'this.m_nID': 3}},
    'draw-8': {'seed': 8, 'set': {'this.m_nID': 3}},
    'draw-9': {'seed': 10, 'set': {'this.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
