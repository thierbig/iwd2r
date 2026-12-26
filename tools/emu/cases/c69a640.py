"""0x69A640 CScreenWorldMap::OnMapMouseDown, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 30
basic blocks of the original.
No set reaches the assertions at 0x69A6B4, 0x69A7C8. No set reaches 0x69A7A3.
"""
import world

CASE = world.case(0x69A640, 507, 'CScreenWorldMap', 'CScreenWorldMap::OnMapMouseDown')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 10,
        'arg0.0x4': 10,
        'this.m_pMapControl.m_ptOrigin.0': 0,
        'this.m_pMapControl.m_ptOrigin.4': 0,
        'this.m_pMapControl.m_size.0': 50,
        'this.m_pMapControl.m_size.4': 50,
        'FindAreaHit#0.ret': 2,
        'GetArea#0.ret.m_dwFlags': 1,
    }},
    'draw-1': {'seed': 13, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 10,
        'arg0.0x4': 10,
        'this.m_pMapControl.m_ptOrigin.0': 0,
        'this.m_pMapControl.m_ptOrigin.4': 0,
        'this.m_pMapControl.m_size.0': 5,
        'this.m_pMapControl.m_size.4': 50,
        'FindAreaHit#0.ret': 2,
        'GetArea#0.ret.m_dwFlags': 1,
    }},
    'draw-2': {'seed': 34, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 10,
        'arg0.0x4': 10,
        'this.m_pMapControl.m_ptOrigin.0': 0,
        'this.m_pMapControl.m_ptOrigin.4': 0,
        'this.m_pMapControl.m_size.0': 50,
        'this.m_pMapControl.m_size.4': 50,
        'FindAreaHit#0.ret': 2,
        'GetArea#0.ret.m_dwFlags': 1,
    }},
    'draw-3': {'seed': 18, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 10,
        'arg0.0x4': 10,
        'this.m_pMapControl.m_ptOrigin.0': 0,
        'this.m_pMapControl.m_ptOrigin.4': 0,
        'this.m_pMapControl.m_size.0': 50,
        'this.m_pMapControl.m_size.4': 50,
        'FindAreaHit#0.ret': -1,
        'GetArea#0.ret.m_dwFlags': 5,
    }},
    'draw-4': {'seed': 26, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 10,
        'arg0.0x4': 10,
        'this.m_pMapControl.m_ptOrigin.0': 0,
        'this.m_pMapControl.m_ptOrigin.4': 0,
        'this.m_pMapControl.m_size.0': 50,
        'this.m_pMapControl.m_size.4': 50,
        'FindAreaHit#0.ret': -1,
        'GetArea#0.ret.m_dwFlags': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
