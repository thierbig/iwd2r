"""0x5D4380 CScreenChapter::StartChapter, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.
0x5D4434 (add esp,0x10) is dead: it follows the noreturn UtilAssert call
0x780C00 at 0x5D442F (line 1232), and the jne 0x5D441D skips the whole
block when StartText succeeds, so no input can reach it.
"""
import world

CASE = world.case(0x5D4380, 201, 'CScreenChapter', 'CScreenChapter::StartChapter')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 6, 'set': {'GetCurrentChapter#0.ret': 0, 'this.m_pTextList': 0}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
