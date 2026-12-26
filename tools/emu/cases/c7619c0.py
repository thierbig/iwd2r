"""0x7619C0 CGameSprite::PlayBardSong, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x7619C0, 239, 'CGameSprite', 'CGameSprite::PlayBardSong')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
