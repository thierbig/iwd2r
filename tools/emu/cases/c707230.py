"""0x707230 CGameSprite::SetSequence, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 94 of the 141
basic blocks of the original.
"""
import world

CASE = world.case(0x707230, 1827, 'CGameSprite', 'CGameSprite::SetSequence', clean=True)

SETS = {
    'draw-0': {'seed': 27},
    'draw-1': {'seed': 9, 'set': {
        'this.m_pArea': 0,
        'this.m_equipment.m_items[18]': 0,
        'this.m_animation.m_animation': 0,
        'chitin.m_pObjectGame.m_visibleArea': 15,
    }},
    'draw-2': {'seed': 26},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 37},
    'draw-5': {'seed': 39, 'set': {'CGameAnimationType->GetMoveScale#0.ret': 1}},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 6, 'set': {'arg0': 5}},
    'draw-8': {'seed': 1},
    'draw-9': {'seed': 26, 'set': {'this.m_animation.m_animation': 0}},
    'draw-10': {'seed': 39, 'set': {'this.m_animation.m_animation': 0}},
    'draw-11': {'seed': 39, 'set': {'arg0': 0}},
    'draw-12': {'seed': 31},
    'draw-13': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
