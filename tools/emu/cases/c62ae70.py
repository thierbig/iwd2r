"""0x62AE70 CScreenInventory::IdentifyWithScroll, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 37
basic blocks of the original.
assert-4518 plants chitin.m_pObjectGame = 0 (assert 0x11A6 at 0x62AE9C) and
assert-2116 pins GetPanel(5) NULL (assert 0x844 at 0x62B00C).
Unreachable, both sides: 0x62AEB1/0x62AF83/0x62B021 are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00. 0x62AF6E needs the 0x4AD8 control
table lookup to miss (id comes out of the 0x71D310 result) and 0x62B05D needs
operator new 0x7FC95B to return NULL; neither is steerable with a pin that
binds on both sides.
"""
import world

CASE = world.case(0x62AE70, 563, 'CScreenInventory', 'CScreenInventory::IdentifyWithScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'assert-4518': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'assert-2116': {'seed': 0, 'set': {'this+0x30.GetPanel(0x5)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
