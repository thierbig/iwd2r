"""0x60C700 CScreenCreateChar::ResetSkillsPanel, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 50 of the 53
basic blocks of the original.
"""
import world

CASE = world.case(0x60C700, 784, 'CScreenCreateChar', 'CScreenCreateChar::ResetSkillsPanel')

SETS = {
    'draw-0': {'seed': 23, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 0, 'fix': {}},
    'draw-3': {'seed': 367, 'set': {'arg0.GetControl(0x19)': 0}, 'fix': {}},
    'draw-4': {'seed': 563, 'set': {'arg0.GetControl(0x16)': 0}, 'fix': {}},
    'draw-5': {'seed': 25, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 8, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
