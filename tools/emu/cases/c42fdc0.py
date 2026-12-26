"""0x42FDC0 CGameSprite::SetResRef, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
"""
import world

CASE = world.case(0x42FDC0, 87, 'CGameSprite', 'CGameSprite::SetResRef', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': b''}},
    'draw-1': {'seed': 1, 'set': {'arg0': b'NONE'}},
    'draw-2': {'seed': 2, 'set': {'arg0': b'00TEST01'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
