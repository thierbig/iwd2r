"""0x609B30 CScreenCreateChar::ResetColorsPanel, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 105 of the 147
basic blocks of the original.
No set reaches the assertions at 0x609F3A, 0x609FA1, 0x60A004, 0x60A04E,
0x60A099, 0x60A0FD, 0x60A18B, 0x60A1D6, 0x60A221, 0x60A26C, 0x60A2B7, 0x60A301.
No set reaches 0x60A371, 0x60A385, 0x60A38B, 0x60A396, 0x60A3AA, 0x60A3B0,
0x60A3BB, 0x60A3CF, 0x60A3D5, 0x60A3F7 (CResRef::operator!=), 0x60A405,
0x60A409, 0x60A40F (CRes::CancelRequest), 0x60A418 and 1 further blocks.
"""
import world

CASE = world.case(0x609B30, 2406, 'CScreenCreateChar', 'CScreenCreateChar::ResetColorsPanel')

SETS = {
    'draw-0': {'seed': 34},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 1, 'set': {'arg1.m_animation.m_animation': 0}},
    'draw-6': {'seed': 1, 'set': {'arg1.m_animation.m_animation': 0, 'Find#0.ret': 256}},
    'draw-7': {'seed': 35},
    'draw-8': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
