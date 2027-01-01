"""0x4406B0 CCacheStatus::Update, in a made-up world (tools/emu/world.py).

18 sets found by the set search in that module; together they reach 371 of
the 426 basic blocks of the original, every set EQUAL.

Fixture notes (all forced by the made-up world, none changes the contract
measured in the original's own code):
- g_pBaldurChitin->field_4A28 is pinned 0 (single-size layout).  At the
  double-size layout the original passes the locked rectangle as the clip to
  BKTextOut/BKRender where ours resets it to (0, 0, width, height) -- the
  DEVIATION documented in docs/evidence/4406B0.md -- so those branches are
  left for a live run, not swept as EQUAL here.
- CVidInf::BKLock's rect argument is an input here (the lock copies it, it
  never writes it back); world's generic non-const-reference fill is disabled
  for it (no_fill).
- C2DArray::Find's CString& search argument is likewise an input; its call
  record (a stack temporary on the original vs the game member on ours) is
  skipped and its non-const-reference fill disabled.
- The two ours-only helpers reached from the row -- iwd2r::RenderBorderMosaic
  (returns false so both sides take the original's direct mosaic Render path)
  and render::stone_frame::Load -- are stubbed on our side (add_stubs); their
  own static state would otherwise show one-sided heap/image writes.
- Return values of CVidFont::GetStringLength and the CNetwork/CProgressBar
  minibar values are bounded to realistic non-negative values: the original
  divides string lengths with an arithmetic shift (sar) where ours uses a C
  division, which differs only for negative lengths; and the removed
  multiplayer path never supplies remote progress hints.
"""
import world

CASE = world.case(0x4406B0, 8674, 'CCacheStatus', 'CCacheStatus::Update',
                  skip=('C2DArray::Find',),
                  range={r'GetStringLength#\d+\.ret$': (0, 1, 2, 7, 15, 64, 200, 401),
                         r'GetPlayerID#\d+\.ret$': (0, 0, 0, 1, 2, 3),
                         r'GetRemoteActionProgres#\d+\.ret$': (0, 1, 2, 5, 10, 100),
                         r'GetRemoteActionTarget#\d+\.ret$': (0, 1, 2, 5, 10, 100)},
                  no_fill=('CVidInf::BKLock:0', 'C2DArray::Find:0'),
                  add_stubs=({'name': 'iwd2r::RenderBorderMosaic', 'side': 'ours',
                              'exe': 0,
                              'ours_map': '?RenderBorderMosaic@iwd2r@@YA_NAAVCVidMosaic@@HHABVCRect@@IH@Z',
                              'conv': 'cdecl', 'nargs': 6, 'pop': 0,
                              'default': {'ret': 0}, 'inline_ok': True},
                             {'name': 'render::stone_frame::Load', 'side': 'ours',
                              'exe': 0, 'ours_map': '?Load@stone_frame@render@@YAXXZ',
                              'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                              'default': {'ret': 0}, 'inline_ok': True}))

SETS = {
    'draw-0': {'seed': 81, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-1': {'seed': 13, 'set': {'chitin.field_4A28': 0, 'BKLock#0.ret': 1, 'arg8': 1}, 'fix': {}},
    'draw-2': {'seed': 14, 'set': {'chitin.field_4A28': 0, 'arg2': 0}, 'fix': {}},
    'draw-3': {'seed': 14, 'set': {
        'chitin.field_4A28': 0,
        'this.m_dwLastUpdateTickCount': 7045,
        'arg6': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 39, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-5': {'seed': 31, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-7': {'seed': 1, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-8': {'seed': 45, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-9': {'seed': 13, 'set': {'chitin.field_4A28': 0, 'this.m_bWaiting': 1}, 'fix': {}},
    'draw-10': {'seed': 77, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-11': {'seed': 13, 'set': {'chitin.field_4A28': 0, 'arg2': 3}, 'fix': {}},
    'draw-12': {'seed': 14, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-13': {'seed': 24, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-14': {'seed': 67, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-15': {'seed': 96, 'set': {'chitin.field_4A28': 0}, 'fix': {}},
    'draw-16': {'seed': 24, 'set': {
        'chitin.field_4A28': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_familiarResRefs[24].0x14': 'void*'}},
    'draw-17': {'seed': 39, 'set': {
        'chitin.field_4A28': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'chitin.m_pObjectGame.m_familiarResRefs[24].0x14': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
