"""0x639E70 CScreenKeymaps::sub_639E70, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.
The 2 misses are dead `add esp,0x10` tails 0x639EDD / 0x639EFC behind the
noreturn UtilAsserts 0x780C00 at lines 1178 / 1187 -- the search's
EQUAL(assert) sets already drive both assert arms themselves.
"""
import world

CASE = world.case(0x639E70, 199, 'CScreenKeymaps', 'CScreenKeymaps::sub_639E70')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 1, 'set': {'this.m_lPopupStack.count': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
