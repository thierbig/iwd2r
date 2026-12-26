"""0x619B60 CUIControlButtonCharGenAbilitiesRecall::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 12 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x619B60, 322, 'CUIControlButtonCharGenAbilitiesRecall', 'CUIControlButtonCharGenAbilitiesRecall::OnLButtonClick', ret='BOOLEAN')

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
