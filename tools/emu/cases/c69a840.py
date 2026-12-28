"""0x69A840 CScreenWorldMap::OnMapMouseUp, in a made-up world (tools/emu/world.py).

7 sets: 4 found by the search in that module (draw-0..draw-3) and 3
hand-added (isover-yhi, click-hit, click-miss); they reach all 14 basic
blocks of the original.
isover-yhi passes the first three inline IsOver bounds and fails the last
(y > origin.y+cy), reaching 0x69A8A6 only; click-hit runs FindAreaHit
(0x69A8B2) with its stub ret equal to m_nSelectedArea, so OnAreaMouseClick
runs (0x69A8E0); click-miss flips that stub ret so the jne at 0x69A8DE
skips OnAreaMouseClick.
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

    # Outside on the last IsOver bound (y > origin.y+cy): passes the first three
    # bounds, reaches 0x69A8A6, then jumps to 0x69A8D3 with nSelectedArea = -1,
    # so OnAreaMouseClick (0x69A8E0) and FindAreaHit (0x69A8B2) stay unreached.
    'isover-yhi': {'seed': 6, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'this.m_nSelectedArea': 3,
        'this.m_pMapControl.m_ptOrigin.0': 10,
        'this.m_pMapControl.m_ptOrigin.4': 10,
        'this.m_pMapControl.m_size.0': 30,
        'this.m_pMapControl.m_size.4': 30,
        'arg0.0x0': 11,
        'arg0.0x4': 41,
    }},
    # Fully inside: all four bounds pass, FindAreaHit runs (0x69A8B2) and its
    # stub ret equals m_nSelectedArea, so OnAreaMouseClick runs (0x69A8E0).
    'click-hit': {'seed': 6, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'this.m_nSelectedArea': 3,
        'this.m_pMapControl.m_ptOrigin.0': 10,
        'this.m_pMapControl.m_ptOrigin.4': 10,
        'this.m_pMapControl.m_size.0': 30,
        'this.m_pMapControl.m_size.4': 30,
        'arg0.0x0': 15,
        'arg0.0x4': 15,
        'FindAreaHit#0.ret': 3,
    }},
    # Same geometry, FindAreaHit ret differs from m_nSelectedArea: the jne at
    # 0x69A8DE skips OnAreaMouseClick (the control-flow flip of 'click-hit').
    'click-miss': {'seed': 6, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'this.m_nSelectedArea': 3,
        'this.m_pMapControl.m_ptOrigin.0': 10,
        'this.m_pMapControl.m_ptOrigin.4': 10,
        'this.m_pMapControl.m_size.0': 30,
        'this.m_pMapControl.m_size.4': 30,
        'arg0.0x0': 15,
        'arg0.0x4': 15,
        'FindAreaHit#0.ret': 7,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
