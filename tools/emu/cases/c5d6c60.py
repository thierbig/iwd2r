"""0x5D6C60 CScreenCharacter::EngineGameInit, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 103 of the 135
basic blocks of the original.
No set reaches the assertions at 0x5D6FB7, 0x5D6FE1, 0x5D701B, 0x5D7055,
0x5D708F, 0x5D70C9, 0x5D7103, 0x5D713D, 0x5D7177, 0x5D71B1, 0x5D71E8, 0x5D721F,
0x5D7256, 0x5D728D. No set reaches 0x5D6D29, 0x5D6D3E (CUIManager::AddPanel),
0x5D6DC1, 0x5D6DE9.
"""
import world

CASE = world.case(0x5D6C60, 1629, 'CScreenCharacter', 'CScreenCharacter::EngineGameInit')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
