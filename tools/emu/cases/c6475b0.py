"""0x6475B0 CScreenMovies::OnMovieItemSelect, in a made-up world (tools/emu/world.py).

8 sets; they reach 24 of the 30 basic blocks of the original.

Fired:
- 0x6475CE assert line 678 (m_pMovies == NULL with nItem != current
  selection) via movies-null;
- 0x6475FB assert line 682 (GetPanel(2) NULL) via panel-null (pure-tag pin
  this+0x30.GetPanel(0x2)=0);
- 0x647622 assert line 684 (GetControl(0) on that panel NULL) via ctl0-null
  (pure-tag pin this+0x30.GetPanel(0x2).GetControl(0x0)=0);
- 0x6476C3 assert line 640 (GetControl(2) NULL) via ctl2-null (pure-tag pin
  this+0x30.GetPanel(0x2).GetControl(0x2)=0; the earlier note blamed an
  unnamed selection member — wrong, that member drives the 0x64763A
  deselect-skip, which the seed draws already take).

Unreached:
- 0x6475E4/0x647610/0x647637/0x6476A2/0x6476D8 epilogue cleanup tails after
  noreturn UtilAssert 0x780C00 (0x6476D8 belongs to the line-640 assert —
  the earlier note mislabeled it as a list-walk tail);
- 0x64768D assert line 634 (second GetPanel(2) NULL): GetPanel is a pure
  stub — the same question must return the same answer, so the second call
  cannot return NULL after the first succeeded; the exe cannot either,
  nothing destroys panels between the two calls.
"""
import world

CASE = world.case(0x6475B0, 327, 'CScreenMovies', 'CScreenMovies::OnMovieItemSelect', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'panel-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2)': 0}},
    'movies-null': {'seed': 0, 'set': {'this.m_pMovies': 0, 'nItem': 0}},
    'ctl0-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x0)': 0}},
    'ctl2-null': {'seed': 0, 'set': {'this+0x30.GetPanel(0x2).GetControl(0x2)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
