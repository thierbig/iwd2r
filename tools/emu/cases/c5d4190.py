"""0x5D4190 CScreenChapter::OnDoneButtonClick, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 35 of the 39
basic blocks of the original.
No set reaches the assertion at 0x5D41A6. No set reaches 0x5D4253, 0x5D4356.
"""
import world

CASE = world.case(0x5D4190, 486, 'CScreenChapter', 'CScreenChapter::OnDoneButtonClick', real=('CScreenChapter::StopText',))

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 3, 'set': {'IsSoundPlaying#0.ret': 1}},
    'draw-4': {'seed': 22},
    'draw-5': {'seed': 2, 'set': {'this.m_nEngineState': 3}},
    'draw-6': {'seed': 10},
    'draw-7': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
