"""0x7124C0 CGameSpriteEquipment::Marshal, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 186 of the 201
basic blocks of the original.
"""
import world

CASE = world.case(0x7124C0, 2944, 'CGameSpriteEquipment', 'CGameSpriteEquipment::Marshal', plain=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 17},
    'draw-2': {'seed': 595, 'set': {'this.m_items[8]': 0, 'this.m_items[6]': 0, 'this.m_items[1]': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 26},
    'draw-5': {'seed': 25},
    'draw-6': {'seed': 512},
    'draw-7': {'seed': 36},
    'draw-8': {'seed': 0, 'set': {'this.m_items[7]': 0}},
    'draw-9': {'seed': 4},
    'draw-10': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
