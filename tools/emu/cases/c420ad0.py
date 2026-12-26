"""0x420AD0 CAIScriptFile::GetParameter, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 28 of the 28
basic blocks of the original.
"""
import world

CASE = world.case(0x420AD0, 439, 'CAIScriptFile', 'CAIScriptFile::GetParameter', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 3}},
    'draw-1': {'seed': 2, 'set': {'arg0': 3}},
    'draw-2': {'seed': 1, 'set': {'arg0': 3}},
    'draw-3': {'seed': 14, 'set': {'arg0': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
