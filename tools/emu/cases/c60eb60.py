"""0x60EB60 CScreenCreateChar::UpdateSkillsPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 60 of the 69
basic blocks of the original.
No set reaches the assertions at 0x60ED27, 0x60ED53, 0x60EE06, 0x60EEA0. No set
reaches 0x60EC13, 0x60ED68, 0x60EEB5.
"""
import world

CASE = world.case(0x60EB60, 1025, 'CScreenCreateChar', 'CScreenCreateChar::UpdateSkillsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
