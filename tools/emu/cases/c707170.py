"""0x707170 CGameSprite::SetIdleSequence, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x707170, 126, 'CGameSprite', 'CGameSprite::SetIdleSequence')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
    'seq-idle': {'seed': 0, 'set': {'this.m_nSequence': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
