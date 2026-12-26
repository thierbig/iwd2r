"""0x546B60 CRuleTables::sub_546B60, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 114 of the 124
basic blocks of the original.
"""
import world

CASE = world.case(0x546B60, 1203, 'CRuleTables', 'CRuleTables::sub_546B60')

SETS = {
    'draw-0': {'seed': 9, 'set': {'this.m_tBAATFGT.m_nSizeX': 64, 'GetClassLevel#2.ret': 2}},
    'draw-1': {'seed': 26},
    'draw-2': {'seed': 14, 'set': {
        'arg1.0x0': 6,
        'GetClassLevel#8.ret': 9,
        'this.m_tBAATFGT.m_nSizeY': 9,
        'this.m_tBAATMAG.m_pArray.0x20': 9,
    }},
    'draw-3': {'seed': 9, 'set': {'GetClassLevel#7.ret': 65}},
    'draw-4': {'seed': 9, 'set': {'this.m_tBAATFGT.m_nSizeX': 64, 'GetClassLevel#0.ret': 1}},
    'draw-5': {'seed': 9, 'set': {
        'this.m_tBAATFGT.m_nSizeX': 64,
        'this.m_tBAATNFG.m_nSizeX': 127,
        'arg3.0x0': 128,
        'GetClassLevel#3.ret': 2,
    }},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 14},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
