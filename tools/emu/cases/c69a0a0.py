"""0x69A0A0 CScreenWorldMap::OnKeyDown, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 68
basic blocks of the original.
No set reaches the assertions at 0x69A0BA, 0x69A186, 0x69A2A2, 0x69A2DD,
0x69A34E, 0x69A373. No set reaches 0x69A157 (CScreenWorldMap::StopWorldMap),
0x69A160, 0x69A173, 0x69A178, 0x69A183, 0x69A1B2, 0x69A1C0
(CScreenWorldMap::StopWorldMap), 0x69A1C9, 0x69A1DC, 0x69A1EF
(CScreenWorldMap::SetMapView), 0x69A212, 0x69A217, 0x69A225
(CScreenWorldMap::SetMapView), 0x69A248 and 7 further blocks.
"""
import world

CASE = world.case(0x69A0A0, 792, 'CScreenWorldMap', 'CScreenWorldMap::OnKeyDown')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 922},
    'draw-2': {'seed': 84},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 17},
    'draw-5': {'seed': 16},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
