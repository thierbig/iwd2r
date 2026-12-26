"""0x40FCD0 CAIScriptFile::Clear, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 23 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x40FCD0, 236, 'CAIScriptFile', 'CAIScriptFile::Clear')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_curResponse': 0, 'this.m_curScript': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_curCondition': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_curResponseSet': 0}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
