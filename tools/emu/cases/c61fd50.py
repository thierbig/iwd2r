"""0x61FD50 CUIControlButtonCharGenHatedRaceSelection::~CUIControlButtonCharGenHatedRaceSelection, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
No set reaches 0x61FDA4 (CVidFont::~CVidFont).
"""
import world

CASE = world.case(0x61FD50, 151, 'CUIControlButtonCharGenHatedRaceSelection', 'CUIControlButtonCharGenHatedRaceSelection::~CUIControlButtonCharGenHatedRaceSelection')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
