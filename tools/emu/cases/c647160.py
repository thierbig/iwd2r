"""0x647160 CScreenMovies::EngineActivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 22 of the 30
basic blocks of the original.
No set reaches the assertions at 0x6471BC, 0x6471D8, 0x647211, 0x647247.
"""
import world

CASE = world.case(0x647160, 353, 'CScreenMovies', 'CScreenMovies::EngineActivated')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 4, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 6, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
