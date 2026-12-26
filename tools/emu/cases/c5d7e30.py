"""0x5D7E30 CScreenCharacter::ResetCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 25
basic blocks of the original.
No set reaches the assertions at 0x5D7E46, 0x5D7EE8, 0x5D7F29.
"""
import world

CASE = world.case(0x5D7E30, 307, 'CScreenCharacter', 'CScreenCharacter::ResetCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_pPortraits': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'GetPortraits#0.ret': 1}},
    'draw-4': {'seed': 0, 'set': {'this.m_pPortraits': 0, 'SetPortrait#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
