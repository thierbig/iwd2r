"""0x61C650 CUIControlButtonCharGenPortrait::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 40 of the 41
basic blocks of the original.
No set reaches 0x61c8a1: the dead `add esp,0x10` after the noreturn
UtilAssert 0x780C00 (our UTIL_ASSERT(bResult), id 0x32fd).
The CDimm::GetResObject stub plants a bitmap object by default, so
CResHelper<CResBitmap>::SetResRef always succeeds and the pRes == NULL
arms stayed dark; draw-1 pins the first load NULL (silhouette fallback
0x61c792/0x61c7b2), pRes-still-NULL pins the 0x61c8bf exit (dtor +
return FALSE).  Both sides fail identically (pRes = NULL, cResRef = "",
no CRes::Request), so the sets stay EQUAL.
"""
import world

CASE = world.case(0x61C650, 671, 'CUIControlButtonCharGenPortrait', 'CUIControlButtonCharGenPortrait::Render')

SETS = {
    'draw-0': {'seed': 17, 'fix': {}},
    'draw-1': {'seed': 5, 'set': {'GetResObject#0.ret': 0}, 'fix': {}},
    'draw-2': {'seed': 2, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 1, 'fix': {}},
    'draw-5': {'seed': 5, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-6': {'seed': 8, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'pres-null-exit': {'seed': 5, 'set': {'GetResObject#0.ret': 0, 'GetResObject#1.ret': 0, 'GetResObject#2.ret': 0}, 'fix': {}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
