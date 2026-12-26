"""0x4BBCB0 CGameEffectVisualSpellHit::ApplyEffect, in a made-up world (tools/emu/world.py).

23 sets, found by the search in that module; they reach 100 of the 142
basic blocks of the original.
"""
import world

CASE = world.case(0x4BBCB0, 1961, 'CGameEffectVisualSpellHit', 'CGameEffectVisualSpellHit::ApplyEffect', real=('CGameObject::GetPos',), clean=True)

SETS = {
    'draw-0': {'seed': 1, 'set': {'this.m_dwFlags': 17}},
    'draw-1': {'seed': 22, 'set': {'this.m_dwFlags': 38}},
    'draw-2': {'seed': 9, 'set': {'this.m_dwFlags': 36}},
    'draw-3': {'seed': 3, 'set': {'this.m_dwFlags': 32}},
    'draw-4': {'seed': 0, 'set': {'this.m_dwFlags': 28}},
    'draw-5': {'seed': 5, 'set': {'this.m_dwFlags': 22}},
    'draw-6': {'seed': 4, 'set': {'this.m_dwFlags': 0}},
    'draw-7': {'seed': 10, 'set': {'this.m_dwFlags': 39}},
    'draw-8': {'seed': 2, 'set': {'this.m_dwFlags': 12}},
    'draw-9': {'seed': 3, 'set': {'this.m_dwFlags': 4}},
    'draw-10': {'seed': 6, 'set': {'this.m_dwFlags': 14}},
    'draw-11': {'seed': 8, 'set': {'this.m_dwFlags': 2}},
    'draw-12': {'seed': 11, 'set': {'this.m_dwFlags': 29}},
    'draw-13': {'seed': 12, 'set': {'this.m_dwFlags': 26}},
    'draw-14': {'seed': 13, 'set': {'this.m_dwFlags': 16}},
    'draw-15': {'seed': 14, 'set': {'this.m_dwFlags': 18}},
    'draw-16': {'seed': 20, 'set': {'this.m_dwFlags': 21}},
    'draw-17': {'seed': 23, 'set': {'this.m_dwFlags': 6}},
    'draw-18': {'seed': 4, 'set': {'this.m_dwFlags': 10}},
    'draw-19': {'seed': 5, 'set': {'this.m_dwFlags': 9}},
    'draw-20': {'seed': 5, 'set': {'this.m_dwFlags': 1}},
    'draw-21': {'seed': 7, 'set': {'this.m_dwFlags': 28}},
    'draw-22': {'seed': 15, 'set': {'this.m_dwFlags': 17}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
