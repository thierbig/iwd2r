"""0x69A640 CScreenWorldMap::OnMapMouseDown, in a made-up world (tools/emu/world.py).

9 sets; they reach 28 of the 30 basic blocks of the original.
The two unreached blocks 0x69A6C9 and 0x69A7DD are the dead `add esp,0x10`
tails behind the noreturn UtilAssert 0x780C00 calls at 0x69A6C4 / 0x69A7D8.
Asserts at 0x69A6B4 (pGame != NULL) and 0x69A7C8 (pArea != NULL) are
reached by assert-pgame / assert-parea (EQUAL(assert)).
A bare random-seed run (seed 924) shows a content DIFF in the garbage
CResRef at GetVisibleArea()->m_resRef: exe CopyToString 0x78A9F0 and ours
are logic-identical (memcpy 8 + NUL + operator=(char const*)), but the
fake-pool pointers drift 8 bytes because ours calls the CString default
ctor out-of-line (s_ctor stub) where the exe inlines the 0x8C1758
empty-template assign — fixture allocation drift, not a logic difference.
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
    # pGame NULL -> assert at 0x69A6B4 (line 1495)
    'assert-pgame': {'seed': 2, 'set': {'chitin.m_pObjectGame': 0}},
    # pt (10,10) left of origin (50,50): `jl 0x69A7A3` bounds-fail entry
    'bounds-fail-jl': {'seed': 2, 'set': {
        'this.m_nEngineState': 1,
        'this.m_bInControl': 1,
        'this.m_bClickedArea': 0,
        'arg0.0x0': 10,
        'arg0.0x4': 10,
        'this.m_pMapControl.m_ptOrigin.0': 50,
        'this.m_pMapControl.m_ptOrigin.4': 50,
        'this.m_pMapControl.m_size.0': 50,
        'this.m_pMapControl.m_size.4': 50,
    }},
    # FindAreaHit hits, GetArea returns NULL -> assert at 0x69A7C8 (line 1513)
    'assert-parea': {'seed': 2, 'set': {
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
        'GetArea#0.ret': 0,
    }},
    # both flag bits set -> m_bOverSelectedArea + InvalidateArea (0x69A7EB)
    'over-selected': {'seed': 2, 'set': {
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
        'GetArea#0.ret.m_dwFlags': 5,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
