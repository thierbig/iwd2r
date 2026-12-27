"""0x625E10 CScreenInventory::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 35 of the 39
basic blocks of the original. pgame-null (field_524=0 + chitin.m_pObjectGame=0) fires the 1071 pGame assert at 625e85; spell-level-0 (field_520=0) fires the 1750 assert at 625f23; 625e9a/625f39/625f41/625f57 stay dead: fall-throughs after noreturn UtilAssert 0x780c00
"""
import world

CASE = world.case(0x625E10, 574, 'CScreenInventory', 'CScreenInventory::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 8, 'fix': {}},
    'draw-1': {'seed': 3, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 12, 'fix': {}},
    'draw-4': {'seed': 833, 'fix': {}},
    'draw-5': {'seed': 12, 'set': {'this.field_520': 10}, 'fix': {}},
    'draw-6': {'seed': 30, 'set': {'this.field_524': 0, 'chitin.m_pObjectGame': 0}, 'fix': {}},
    'draw-7': {'seed': 8, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-8': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
