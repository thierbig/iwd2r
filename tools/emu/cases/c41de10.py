"""0x41DE10 CAIScriptFile::ParseObjectAtomic, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x41DE10, 269, 'CAIScriptFile', 'CAIScriptFile::ParseObjectAtomic', real=('CAIObjectType::SetSpecialCase',), clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
