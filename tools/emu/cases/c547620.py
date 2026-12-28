"""0x547620 CRuleTables::sub_547620, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 5 of the 6
basic blocks of the original. 'null-sprite' pins arg1 (pSprite, [esp+0xc])
to NULL to drive the pSprite != NULL assert arm 547629 (id 0x1c7f,
__LINE__ 7295); the last block 547642 is a dead add esp,0x10 behind the
noreturn UtilAssert 0x780c00.
"""
import world

CASE = world.case(0x547620, 72, 'CRuleTables', 'CRuleTables::sub_547620', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'null-sprite': {'arg1': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
