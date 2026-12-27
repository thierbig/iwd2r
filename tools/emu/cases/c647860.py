"""0x647860 CScreenMovies::StartMovies, in a made-up world (tools/emu/world.py).

6 sets; they reach 26 of the 35 basic blocks of the original.

Fired:
- 0x6478A3 assert 0x362 (m_pMovies != NULL) via movies-exist (this.m_pMovies=1);
- 0x647902 assert 0x369 (GetPanel(2) on this+0x30 returns NULL) via panel-null
  (pure-tag pin this+0x30.GetPanel(0x2)=0);
- 0x64793E assert 0x370 (GetControl(0) on that panel NULL) via ctl-null
  (pure-tag pin this+0x30.GetPanel(0x2).GetControl(0x0)=0).

Unreached:
- 0x6478B8/0x6478E5/0x647917/0x647953 epilogue cleanup tails after the four
  noreturn UtilAssert 0x780C00 sites (dead once the assert fires);
- 0x6478D0 assert 0x364 (GetPlayedMovies returns NULL): GetPlayedMovies
  0x426600 runs for real on both sides (not stubbed) and always returns the
  freshly new'd list, never NULL — defensive dead assert;
- 0x647A05/0x647A14/0x647A18/0x647A23 last-node/loop-exit region of the
  play-list walk: needs a populated CStringList. The news'd nodes go through
  one-sided m_new/m_delete stubs, so node-state encoding is asymmetric between
  sides and list-populating sets DIFF on encoding, not behavior (both sides
  call the same AddTail/s_ctor_copy sequence).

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
    'movies-exist': {'seed': 4, 'set': {'this.m_pMovies': 1}},
    'panel-null': {'seed': 4, 'set': {'this.m_pMovies': 0, 'this+0x30.GetPanel(0x2)': 0}},
    'ctl-null': {'seed': 4, 'set': {'this.m_pMovies': 0, 'this+0x30.GetPanel(0x2).GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
