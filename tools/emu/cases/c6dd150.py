"""0x6DD150 CGameAnimationTypeCharacterOld::GetAnimationPalette, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 11 of the 20
basic blocks of the original.
"""
import world

CASE = world.case(0x6DD150, 212, 'CGameAnimationTypeCharacterOld', 'CGameAnimationTypeCharacterOld::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'arg0': 48}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 1, 'set': {'this.m_currentVidCell': 0}},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
