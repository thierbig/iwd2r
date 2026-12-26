"""0x69A840 CScreenWorldMap::OnMapMouseUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 14
basic blocks of the original.
No set reaches 0x69A8A6, 0x69A8B2 (CScreenWorldMap::FindAreaHit), 0x69A8E0
(CScreenWorldMap::OnAreaMouseClick).
"""
import world

CASE = world.case(0x69A840, 224, 'CScreenWorldMap', 'CScreenWorldMap::OnMapMouseUp')

SETS = {
    'draw-0': {'seed': 6, 'set': {'this.m_nSelectedArea': 4294967294}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6, 'set': {'this.m_nSelectedArea': 4294967294, 'this.m_nEngineState': 1}},
    'draw-3': {'seed': 6, 'set': {
        'this.m_nSelectedArea': 4294967294,
        'this.m_nEngineState': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
