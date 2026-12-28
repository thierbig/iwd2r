"""0x69CE20 CScreenWorldMap::FindAreaHit, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 20
basic blocks of the original.
'game-null' plants m_pObjectGame = 0 and fires the line-2824
assertion body 0x69ce53.  'area-hit' pins the flags dword of the
GetArea#0.ret object (CWorldMapArea+0x30) to 5 (bit 0x4 set) so the
flags test 0x69cf38 falls into the found block 0x69cf54.
The one miss is the dead tail 0x69ce68 (add esp,0x10 behind the
noreturn UtilAssert 0x780c00).
"""
import world

CASE = world.case(0x69CE20, 354, 'CScreenWorldMap', 'CScreenWorldMap::FindAreaHit')

SETS = {
    'draw-1': {'seed': 38},
    'draw-2': {'seed': 29},
    'game-null': {'seed': 0, 'set': {'chitin.m_pObjectGame': 0}},
    'area-hit': {'seed': 38, 'set': {'GetArea#0.ret.0x30': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
