"""0x5EA620 CScreenCharacter::ResetCustomizeBiographyPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 20 of the 20
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5EA620, 431, 'CScreenCharacter', 'CScreenCharacter::ResetCustomizeBiographyPanel')

SETS = {
    'draw-0': {'seed': 20},
    'draw-1': {'seed': 20, 'set': {'CUIControlEditMultiLine->SetText#0.ret': 256}},
    'draw-2': {'seed': 20, 'set': {'FetchString#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
