"""0x6B2E80 CGameAnimationTypeMonsterLarge16::GetAnimationPalette, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 8 of the 10
basic blocks of the original.
"""
import world

CASE = world.case(0x6B2E80, 118, 'CGameAnimationTypeMonsterLarge16', 'CGameAnimationTypeMonsterLarge16::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 7, 'set': {'this.m_currentVidCell': 0}},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
