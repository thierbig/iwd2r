"""0x69B7F0 CScreenWorldMap::GetTravelTime, in a made-up world (tools/emu/world.py).

8 sets; the 6 draw sets reach 45 of the 49 basic blocks of the original,
'pgame-null' drives the pGame-NULL assertion at 0x69B82B (src line 2133,
verdict EQUAL(assert)), and 'getareaindex-false' drives the bResult
assertion at 0x69B92A (src line 2164): it pins m_nCurrentLink = -1 so the
m_nCurrentLink branch is skipped (je 0x69b8a7 -> 0x69b90b) and pins the
CWorldMap::GetAreaIndex stub result to FALSE (GetAreaIndex#0.ret = 0),
so cmp eax,ebp at 0x69b926 falls through into the assert.
Unreached (and unreachable), all four proven:
- 0x69B840 add esp,0x10: dead tail behind the never-returning UtilAssert
  0x780C00 of the pGame assert.
- 0x69B93F add esp,0x10: dead tail behind the never-returning UtilAssert
  0x780C00 of the bResult assert.
- 0x69B9F4: head != NULL walk arm of the inlined MFC CPtrList destructor
  (0x69b9ed mov eax,[esi+4]; je 0x69b9fa skips it). The while-drain at
  0x69b9c2..0x69b9eb (count-- at [esi+0xC], loop back jne 0x69ba11)
  always empties the list before `delete m_pPath`, so the head is NULL at
  destructor entry on both sides; no path deletes a non-empty list.
"""
import world

CASE = world.case(0x69B7F0, 625, 'CScreenWorldMap', 'CScreenWorldMap::GetTravelTime')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 16},
    'draw-5': {'seed': 8},
    'pgame-null': {'seed': 2, 'set': {'chitin.m_pObjectGame': 0}},
    'getareaindex-false': {'seed': 0, 'set': {
        'this.m_nCurrentLink': 4294967295,
        'GetAreaIndex#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
