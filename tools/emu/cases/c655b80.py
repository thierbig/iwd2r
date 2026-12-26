"""0x655B80 CScreenOptions::UpdateGraphicsPanel, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 91 of the 121
basic blocks of the original.
No set reaches the assertions at 0x655BAB, 0x655BE1, 0x655C6B, 0x655D00,
0x655D7A, 0x655DF2, 0x655E6C, 0x655EA9, 0x655F01, 0x655F6D, 0x655FD8, 0x65600D,
0x65604E. No set reaches 0x655C0E, 0x655C97, 0x655FB8, 0x655FC1
(CUIControlButton3State::SetSelected).
"""
import world

CASE = world.case(0x655B80, 1283, 'CScreenOptions', 'CScreenOptions::UpdateGraphicsPanel')

SETS = {
    'draw-0': {'seed': 3, 'set': {'chitin.cVideo.m_bIs3dAccelerated': 0}},
    'draw-1': {'seed': 1, 'set': {'arg0': 1}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 2, 'set': {
        'chitin.cVideo.cVidBlitter.m_bSoftSrcKeyBlt': 1,
        'chitin.m_bFullscreen': 0,
    }},
    'draw-6': {'seed': 3},
    'draw-7': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
