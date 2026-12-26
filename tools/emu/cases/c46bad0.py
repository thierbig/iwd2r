"""0x46BAD0 CGameArea::sub_46BAD0, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 69 of the 143
basic blocks of the original.
"""
import world

CASE = world.case(0x46BAD0, 2442, 'CGameArea', 'CGameArea::sub_46BAD0', real=('CGameObject::GetPos', 'CGameObject::GetPos'))

SETS = {
    'draw-0': {'seed': 33},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 25},
    'draw-5': {'seed': 29, 'set': {'CGameSprite->GetVertListPos#0.ret.0x0': 0}},
    'draw-6': {'seed': 757, 'set': {'CGameSprite->GetVertListPos#0.ret.0x0': 0}},
    'draw-7': {'seed': 17},
    'draw-8': {'seed': 20},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
