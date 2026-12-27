"""0x621F40 CUIControlButtonCharGenSubRaceSelection::GetHelp, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 40 of the 41
basic blocks of the original. missed 0x6220F5 is the assert tail behind the noreturn UtilAssert 0x780C00
"""
import world

CASE = world.case(0x621F40, 448, 'CUIControlButtonCharGenSubRaceSelection', 'CUIControlButtonCharGenSubRaceSelection::GetHelp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nID': 1}, 'fix': {}},
    'draw-1': {'seed': 4, 'set': {'this.m_nID': 4}, 'fix': {}},
    'draw-2': {'seed': 1, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {
        'this.m_nID': 2,
        'arg0.m_nRace': 5,
        'chitin.m_pObjectGame.m_ruleTables.m_tSrList.m_nSizeX': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 14, 'set': {
        'this.m_nID': 1,
        'chitin.m_pObjectGame.m_ruleTables.m_tSrList.m_default': b'7',
    }, 'fix': {}},
    'draw-5': {'seed': 2, 'fix': {}},
    'draw-6': {'seed': 3, 'set': {'this.m_nID': 1}, 'fix': {}},
    'draw-7': {'seed': 6, 'fix': {}},
    'draw-8': {'seed': 14, 'set': {'this.m_nID': 4}, 'fix': {}},
    'draw-9': {'seed': 27, 'set': {'this.m_nID': 3}, 'fix': {}},
    'draw-10': {'seed': 0, 'set': {
        'this.m_nID': 2,
        'arg0.m_nRace': 5,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-11': {'seed': 0, 'set': {'this.m_nID': 1}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
