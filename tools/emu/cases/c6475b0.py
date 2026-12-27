"""0x6475B0 CScreenMovies::OnMovieItemSelect, in a made-up world (tools/emu/world.py).

7 sets; they reach 23 of the 30 basic blocks of the original.

Fired:
- 0x6475CE assert 0x362 (m_pMovies == NULL with nItem != current selection)
  via movies-null;
- 0x6475FB assert 0x364 (GetPanel(2) NULL) via panel-null (pure-tag pin
  this+0x30.GetPanel(0x2)=0);
- 0x647622 assert 0x36B (GetControl(0) on that panel NULL) via ctl0-null
  (pure-tag pin this+0x30.GetPanel(0x2).GetControl(0x0)=0).

Unreached:
- 0x6475E4/0x647610/0x647637/0x6476A2 epilogue cleanup tails after noreturn
  UtilAssert 0x780C00;
- 0x64768D assert 0x377 (second GetPanel(2) NULL): GetPanel is a pure stub —
  the same question must return the same answer, so the second call cannot
  return NULL after the first succeeded;
- 0x6476C3 deselect-skip when the previous selection is not -1: that selection
  member (this+0x2AC) is unnamed in our headers, and flat pins to unnamed
  members are silent no-ops in the harness;
- 0x6476D8 tail of the FindOrAddMovieItem walk for a multi-entry list.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
