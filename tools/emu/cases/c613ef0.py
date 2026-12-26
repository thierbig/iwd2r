"""0x613EF0 CScreenCreateChar::OnPlayButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 67 of the 80
basic blocks of the original.
No set reaches 0x613F48 (CGameObjectArray::GetDeny), 0x614187, 0x614198,
0x6141A6, 0x6141AF, 0x6141C2, 0x6141D4, 0x6141E4, 0x6141FD, 0x61420F, 0x61421F,
0x614347 (CSound::Play), 0x614352.
"""
import world

CASE = world.case(0x613EF0, 1366, 'CScreenCreateChar', 'CScreenCreateChar::OnPlayButtonClick')

SETS = {
    'draw-0': {'seed': 10, 'set': {'GetShare#0.ret': 0}},
    'draw-1': {'seed': 2, 'set': {'GetShare#0.ret': 0}},
    'draw-2': {'seed': 0, 'set': {'GetShare#0.ret': 0}},
    'draw-3': {'seed': 15, 'set': {'GetShare#0.ret': 0}},
    'draw-4': {'seed': 19, 'set': {'GetShare#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
