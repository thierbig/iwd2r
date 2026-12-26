"""0x40FFA0 CAIScriptFile::ParseConditionalString, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 19 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x40FFA0, 377, 'CAIScriptFile', 'CAIScriptFile::ParseConditionalString', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_curCondition': 0}},
    'draw-1': {'seed': 2, 'set': {'this.m_curCondition': 0}},
    'draw-2': {'seed': 3, 'set': {'this.m_curCondition': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
