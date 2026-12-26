"""0x57E580 CProjectileSpellHit::AIUpdate, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 32
basic blocks of the original.
"""
import world

CASE = world.case(0x57E580, 392, 'CProjectileSpellHit', 'CProjectileSpellHit::AIUpdate')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 31},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 570},
    'draw-4': {'seed': 6, 'set': {'GetNumberSequences#0.ret': 2}},
    'draw-5': {'seed': 7},
    'draw-6': {'seed': 29},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
