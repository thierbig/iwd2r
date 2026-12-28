"""0x613A30 CScreenCreateChar::DeleteCharacter, in a made-up world (tools/emu/world.py).

6 sets; they reach 14 of the 15 basic blocks of the original.
null-game pins chitin.m_pObjectGame to 0 so the pGame != NULL assert
at 0x613A44 fires both sides (exe id 0x1c78 line 7288, ours its own
id, EQUAL(assert)). null-sprite pins GetShare#0.ret/out2 to SUCCESS/0
AND Delete#0.ret to SUCCESS: Delete then succeeds with a NULL out
sprite, both lanes skip the virtual delete and write INVALID_INDEX to
this+0x4e2, and the pSprite == NULL arm at 0x613AF6 runs (its own ret
0x613B05). 0x613A59 stays unreached: dead add esp,0x10 behind the
noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x613A30, 230, 'CScreenCreateChar', 'CScreenCreateChar::DeleteCharacter', ret='BOOLEAN')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
    'null-game': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'null-sprite': {'seed': 0, 'set': {'GetShare#0.ret': 0, 'GetShare#0.out2': 0, 'Delete#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
