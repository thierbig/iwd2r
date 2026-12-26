"""0x723390 CGameSprite::SetMonkAbilities, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 75 of the 76
basic blocks of the original. Block 0x7237a1 is left out: it is the
operator-new-returned-NULL tail (je 0x7237a1 after every arm's call to
new, storing NULL into m_items[10]); ours assumes new throws, so the
same input cannot take that path in ours.
"""
import world

CASE = world.case(0x723390, 1099, 'CGameSprite', 'CGameSprite::SetMonkAbilities', clean=True)

SETS = {
    'draw-0': {'seed': 10, 'set': {'GetClassLevel#0.ret': 16}},
    'draw-1': {'seed': 1, 'set': {'GetClassLevel#0.ret': 10}},
    'draw-2': {'seed': 0, 'set': {'GetClassLevel#0.ret': 1}},
    'draw-3': {'seed': 3, 'set': {'GetClassLevel#0.ret': 12}},
    'draw-4': {'seed': 5, 'set': {'GetClassLevel#0.ret': 14}},
    'draw-5': {'seed': 14, 'set': {'GetClassLevel#0.ret': 26}},
    'draw-6': {'seed': 26, 'set': {'GetClassLevel#0.ret': 21}},
    'draw-7': {'seed': 28, 'set': {'GetClassLevel#0.ret': 8}},
    'draw-8': {'seed': 42, 'set': {'GetClassLevel#0.ret': 15}},
    'draw-9': {'seed': 54, 'set': {'GetClassLevel#0.ret': 30}},
    'draw-10': {'seed': 59, 'set': {'GetClassLevel#0.ret': 4}},
    'draw-11': {'seed': 0, 'set': {'GetClassLevel#0.ret': 0}},
    'draw-12': {'seed': 2, 'set': {'GetClassLevel#0.ret': 0}},
    'draw-13': {'seed': 8, 'set': {'GetClassLevel#0.ret': 31}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
