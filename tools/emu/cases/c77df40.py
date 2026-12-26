"""0x77DF40 CUIControlButton77DCC0::TimerAsynchronousUpdate, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 32
basic blocks of the original.
No set reaches 0x77E075, 0x77E089, 0x77E093.
"""
import world

CASE = world.case(0x77DF40, 426, 'CUIControlButton77DCC0', 'CUIControlButton77DCC0::TimerAsynchronousUpdate')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1, 'set': {'this.m_nID': 99}},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 0, 'set': {'GetShare#0.out2.m_baseStats.m_hitPoints': 4}},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
