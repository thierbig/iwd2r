"""0x609460 CScreenCreateChar::ResetCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 31
basic blocks of the original.
No set reaches the assertions at 0x609476, 0x609518, 0x60957D.
"""
import world

CASE = world.case(0x609460, 377, 'CScreenCreateChar', 'CScreenCreateChar::ResetCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 222, 'set': {'this.m_pPortraits': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pPortraits': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'UpdatePortraitList#1.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
