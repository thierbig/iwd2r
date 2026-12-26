"""0x697F90 CUIControlButtonClock::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 5 of the 8
basic blocks of the original.
No set reaches the assertion at 0x697FA0. No set reaches 0x697FB5, 0x697FDB
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x697F90, 92, 'CUIControlButtonClock', 'CUIControlButtonClock::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
