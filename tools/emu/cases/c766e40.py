"""0x766E40 CMarker::Render, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
"""
import world

# Named by decorated symbol: the friendly name 'CMarker::Render' is
# ambiguous in our build (CGameSprite* and CInfinity* overloads); the
# original at 0x766E40 is the CGameSprite* one (ret 0xc, 3 stack args).
CASE = world.case(0x766E40, 176, 'CMarker',
                  '?Render@CMarker@@QAEXPAVCVidMode@@HPAVCGameSprite@@@Z')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'arg2.m_animation.m_animation': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
