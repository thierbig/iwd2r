"""0x6556C0 CScreenOptions::CheckGraphicModeOptions, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 35 of the 35
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6556C0, 582, 'CScreenOptions', 'CScreenOptions::CheckGraphicModeOptions')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 2, 'set': {
        'this.m_bSoftSrcKeyBlt': 0,
        'arg0.GetControl(0x9).m_bSelected': 0,
        'arg0.GetControl(0x38).m_bSelected': 0,
    }},
    'draw-5': {'seed': 2, 'set': {'SetSoftBltFast#0.ret': 0, 'arg0.GetControl(0x5).m_bSelected': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
