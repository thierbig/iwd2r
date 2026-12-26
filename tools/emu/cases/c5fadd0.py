"""0x5FADD0 CScreenConnection::EngineInitialized, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 42 of the 44
basic blocks of the original.
No set reaches 0x5FAE95, 0x5FAEA6 (CUIManager::AddPanel).
"""
import world

CASE = world.case(0x5FADD0, 590, 'CScreenConnection', 'CScreenConnection::EngineInitialized')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
