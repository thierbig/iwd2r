"""0x5E4900 CScreenCharacter::OnCustomizeBiographyButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x5E4900, 274, 'CScreenCharacter', 'CScreenCharacter::OnCustomizeBiographyButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
