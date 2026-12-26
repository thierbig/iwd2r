"""0x7105B0 CGameObject85BFE8::CGameObject85BFE8, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 230 of the 262
basic blocks of the original.
"""
import world

CASE = world.case(0x7105B0, 5820, 'CGameObject85BFE8', 'CGameObject85BFE8::CGameObject85BFE8')

SETS = {
    'draw-0': {'seed': 32, 'set': {'arg0': 3435973635}},
    'draw-1': {'seed': 295, 'set': {'this.m_animation.cResRef': b'M31BSPBO', 'this.m_animation.bLoading': 1}},
    'draw-2': {'seed': 32, 'set': {'arg0': 5}},
    'draw-3': {'seed': 32},
    'draw-4': {'seed': 12},
    'draw-5': {'seed': 295, 'set': {'GetResObject#1.ret': 0}},
    'draw-6': {'seed': 32, 'set': {'arg0': 5, 'GetResObject#1.ret': 0}},
    'draw-7': {'seed': 32, 'set': {'arg0': 3435973635, 'GetResObject#1.ret': 0}},
    'draw-8': {'seed': 32, 'set': {'GetResObject#0.ret': 0}},
    'draw-9': {'seed': 295, 'set': {'GetResObject#0.ret': 0}},
    'draw-10': {'seed': 12, 'set': {'GetResObject#0.ret': 0}},
    'draw-11': {'seed': 32, 'set': {'arg0': 3435973635, 'GetResObject#0.ret': 0}},
    'draw-12': {'seed': 32, 'set': {'arg0': 5, 'GetResObject#0.ret': 0}},
    'draw-13': {'seed': 0},
    'draw-14': {'seed': 12, 'set': {'GetResObject#1.ret': 0}},
    'draw-15': {'seed': 32, 'set': {'GetResObject#1.ret': 0}},
    'draw-16': {'seed': 295},
    'draw-17': {'seed': 32, 'set': {'new#0.0x2': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
