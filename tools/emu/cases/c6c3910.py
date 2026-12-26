"""0x6C3910 CGameAnimationTypeMonsterAnkheg::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 39 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x6C3910, 1019, 'CGameAnimationTypeMonsterAnkheg', 'CGameAnimationTypeMonsterAnkheg::Render', real=('CAIObjectType::SetRadius',), clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 1, 'set': {'this.m_currentVidCell': 0}},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
