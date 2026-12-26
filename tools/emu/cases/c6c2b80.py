"""0x6C2B80 CGameAnimationTypeMonsterAnkheg::GetEllipseRect, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
"""
import world

CASE = world.case(0x6C2B80, 19, 'CGameAnimationTypeMonsterAnkheg', 'CGameAnimationTypeMonsterAnkheg::GetEllipseRect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
