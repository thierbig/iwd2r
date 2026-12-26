"""0x6BE260 CGameAnimationTypeMonsterLayered::GetAnimationPalette, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 7 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x6BE260, 108, 'CGameAnimationTypeMonsterLayered', 'CGameAnimationTypeMonsterLayered::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 2, 'set': {'this.m_currentVidCell': 0}},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
