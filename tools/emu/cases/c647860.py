"""0x647860 CScreenMovies::StartMovies, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 23 of the 35
basic blocks of the original.
No set reaches the assertions at 0x6478A3, 0x6478D0, 0x647902, 0x64793E. No set
reaches 0x647A05, 0x647A14, 0x647A18, 0x647A23.

Left out: the block size of the new list of films (1 in the original, 10 in
ours).
"""
import world

CASE = world.case(0x647860, 531, 'CScreenMovies', 'CScreenMovies::StartMovies', skip=('new#0+0x18',))

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'this.m_pMovies': 0,
        'ini<Movies.Potion>': 1,
        'ini<Movies.default>': 1,
        'ini<Movies.A>': 1,
        'ini<Movies.00TEST01>': 1,
        'ResolveFileName#0.ret': 1,
        'ResolveFileName#1.ret': 1,
        'ResolveFileName#2.ret': 1,
        'FindFirstFileA#0': 5,
    }},
    'draw-1': {'seed': 24, 'set': {
        'this.m_pMovies': 0,
        'ini<Movies.Potion>': 1,
        'ini<Movies.default>': 1,
        'ini<Movies.A>': 1,
        'ini<Movies.00TEST01>': 1,
        'ResolveFileName#0.ret': 0,
        'ResolveFileName#1.ret': 0,
        'ResolveFileName#2.ret': 1,
        'FindFirstFileA#0': 5,
    }},
    'draw-2': {'seed': 8, 'set': {
        'this.m_pMovies': 0,
        'ini<Movies.Potion>': 1,
        'ini<Movies.default>': 1,
        'ini<Movies.A>': 1,
        'ini<Movies.00TEST01>': 1,
        'ResolveFileName#0.ret': 0,
        'ResolveFileName#1.ret': 1,
        'ResolveFileName#2.ret': 1,
        'FindFirstFileA#0': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
