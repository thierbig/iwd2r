"""0x66A010 CScreenSpellbook::sub_66A010, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 4
counted basic blocks of the original.
The seeds with arg0 >= 7 fire the nIndex < 8 assert arm at 0x66A01D
(id 0x4c, __LINE__ 76); block 0x66A030 is the dead add esp,0x10 behind
the noreturn UtilAssert 0x780C00, unreachable by construction.
"""
import world

CASE = world.case(0x66A010, 47, 'CScreenSpellbook', 'CScreenSpellbook::sub_66A010')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
