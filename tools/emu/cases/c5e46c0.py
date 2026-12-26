"""0x5E46C0 CScreenCharacter::OnInformationButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x5E46C0, 274, 'CScreenCharacter', 'CScreenCharacter::OnInformationButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
