"""0x546AA0 CRuleTables::GetEncumbranceMod, in a made-up world (tools/emu/world.py).

4 draw sets found by the search in that module, plus one pinning
arg0 = NULL: the pSprite != NULL assert arm 546ac2 (id 0x1a38), which the
draws never fire. 11 of the 12 basic blocks; 546ad7 = the dead
add esp,0x10 behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x546AA0, 191, 'CRuleTables', 'CRuleTables::GetEncumbranceMod', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'null-sprite': {'arg0': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
