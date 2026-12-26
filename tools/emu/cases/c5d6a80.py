"""0x5D6A80 CScreenCharacter::EngineActivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 20 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x5D6A80, 308, 'CScreenCharacter', 'CScreenCharacter::EngineActivated')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 2, 'set': {
        'SetResRef#0.ret': 0,
        'RegisterFont#2.ret': 1,
        'CScreenCharacter->CheckEnablePortaits#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
