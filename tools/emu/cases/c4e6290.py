"""0x4E6290 CUIControlButtonScrollBar::BKRender, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 12
basic blocks of the original (the EQUAL(assert) set drives the assert arm
0x4e633c..0x4e634c itself).
NOT tested: 0x4e6351 `add esp,0x10`, the dead stack tail behind the
noreturn UtilAssert 0x780c00 (line 9240) -- unreachable by construction,
nothing can execute it after the assert.
"""
import world

CASE = world.case(0x4E6290, 214, 'CUIControlButtonScrollBar', 'CUIControlButtonScrollBar::BKRender')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
