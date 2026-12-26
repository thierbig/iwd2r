"""0x6CBD40 CGameAnimationTypeCharacter::GetAnimationPalette, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 11 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x6CBD40, 192, 'CGameAnimationTypeCharacter', 'CGameAnimationTypeCharacter::GetAnimationPalette', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 2, 'set': {'this.m_currentVidCell': 0}},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
