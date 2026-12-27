"""0x4B1700 CGameEffectSparkle::ApplyEffect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 29 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x4B1700, 605, 'CGameEffectSparkle', 'CGameEffectSparkle::ApplyEffect', real=('CGameObject::GetPos',), clean=True)

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.m_dwFlags': 3}},
    'draw-1': {'seed': 2, 'set': {'this.m_dwFlags': 1}},
    'draw-2': {'seed': 12, 'set': {'this.m_dwFlags': 1}},
    'draw-3': {'seed': 0, 'set': {'this.m_dwFlags': 3, 'arg0.m_animation.m_animation': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_dwFlags': 3}},
    'draw-5': {'seed': 1, 'set': {'this.m_dwFlags': 3}},
    # m_source == (-1,-1): the walk-towards-source offset is skipped and
    # the sparkle position just steps one pixel down (je 0x4b17ab ->
    # 0x4b17fd, ours' ptPos.y++ else-arm).
    'source-offscreen': {'seed': 5, 'set': {'this.m_dwFlags': 3,
                                            'this.m_source.0': -1,
                                            'this.m_source.4': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
