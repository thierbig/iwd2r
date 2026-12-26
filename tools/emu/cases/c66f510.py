"""0x66F510 CScreenStart::UpdateMainPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 66 of the 70
basic blocks of the original.
No set reaches the assertions at 0x66F53D, 0x66F570. No set reaches 0x66F584.

Without the fix (commit f65b22356) the sets draw-0, draw-3, draw-4 differ.
"""
import world

CASE = world.case(0x66F510, 981, 'CScreenStart', 'CScreenStart::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nEngineState': 1}},
    'draw-1': {'seed': 5, 'set': {'this.m_nEngineState': 2}},
    'draw-2': {'seed': 2, 'set': {'this.m_nEngineState': 0}},
    'draw-3': {'seed': 1, 'set': {'this.m_nEngineState': 1}},
    'draw-4': {'seed': 3, 'set': {'this.m_nEngineState': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
