"""0x647860 CScreenMovies::StartMovies, in a made-up world (tools/emu/world.py).

9 sets; they reach 30 of the 35 basic blocks of the original
(--start case --seeds 60 --rounds 400: 204 EQUAL, 253 EQUAL(assert), 3 NULL).

Fired:
- 0x6478A3 assert 0x362 (m_pMovies != NULL) via movies-exist (this.m_pMovies=1);
- 0x647902 assert 0x369 (GetPanel(2) on this+0x30 returns NULL) via panel-null
  (pure-tag pin this+0x30.GetPanel(0x2)=0);
- 0x64793E assert 0x370 (GetControl(0) on that panel NULL) via ctl-null
  (pure-tag pin this+0x30.GetPanel(0x2).GetControl(0x0)=0);
- 0x647A05/0x647A14/0x647A18/0x647A23 the empty-description arm of the
  play-list walk via remove-mid/remove-head/remove-tail: three enumerated
  movies, one with an empty description, so the walk hits CStringList::RemoveAt
  at 0x7FB689 and relinks around it — middle, head (prev NULL) and tail
  (next NULL).  The walk also proves the fixed continue-from-next behaviour:
  after removing B, C is still visited and shown (evidence of 2026-12-25).

Unreached:
- 0x6478B8/0x6478E5/0x647917/0x647953 epilogue cleanup tails after the four
  noreturn UtilAssert 0x780C00 sites (dead once the assert fires);
- 0x6478D0 assert 0x364 (GetPlayedMovies returns NULL): GetPlayedMovies
  0x426600 runs for real on both sides (not stubbed) and always returns the
  freshly new'd list, never NULL — defensive dead assert.

Mechanics of the list sets: the enumeration pin is ini<Movies.None> (the
key-list form, double-NUL-terminated bytes); each key needs its ini gate int,
its ResolveFileName#k.ret and its FindFirstFileA#k handle, and the walk reads
its descriptions from GetMovieDescription#k.out1 (bytes — a str pin is
silently ignored).  On the original's side the CStringList machinery runs on
the remove_at/free_node model (LIST_REMOVE_AT now covers 0x7FB689, the
CStringList instantiation, next to CPtrList's 0x727D50): same relink, then
ours-style freeing without the MFC free-list recycling that ours' compat list
does not keep either.  Both sides end with identical list cells.  The one
skipped cell, new#0+0x18 (m_nBlockSize), is a model artifact, not a
difference: the model's CPlex action stores 1 there so a block holds one
node, as ours' per-node allocation does, while the real block size is 10 on
both sides — 0x426642 push 0xa into the original's ctor 0x7fb43d, ours'
CStringList() default 10.  The skip holds byte-wise: a skipped byte leaves
the comparer's cell runs before they merge (world.py), so re-run seeds that
re-use the placement address cannot smuggle it under a neighbouring key.
"""
import world

CASE = world.case(0x647860, 531, 'CScreenMovies', 'CScreenMovies::StartMovies',
                  skip=('new#0+0x18',))

_SET_MOVIES = {
    'this.m_pMovies': 0,
    'ini<Movies.None>': b'A\x00B\x00C\x00\x00',
    'ini<Movies.A>': 1,
    'ini<Movies.B>': 1,
    'ini<Movies.C>': 1,
    'ResolveFileName#0.ret': 1,
    'ResolveFileName#1.ret': 1,
    'ResolveFileName#2.ret': 1,
    'FindFirstFileA#0': 5,
    'FindFirstFileA#1': 5,
    'FindFirstFileA#2': 5,
}


def _remove_set(descriptions):
    s = dict(_SET_MOVIES)
    for k, text in enumerate(descriptions):
        s[f'GetMovieDescription#{k}.out1'] = text
    return {'seed': 4, 'set': s}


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
    'remove-mid': _remove_set([b'Alpha', b'', b'Gamma']),
    'remove-head': _remove_set([b'', b'Alpha', b'Gamma']),
    'remove-tail': _remove_set([b'Alpha', b'Beta', b'']),
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
