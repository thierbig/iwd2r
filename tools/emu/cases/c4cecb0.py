"""0x4CECB0 CGameTrigger::IsOverActivate(this, const CPoint& pt).

Shape (exe 0x4CECB0-0x4CED04, capstone this segment; ours 0x619370,
objdump this segment) -- IsOver (c4cebe0) minus its gates: NO
unpickable flags test, NO trap arm, NO IsPartyLeader; the whole
function is rect -> polygon -> 1:

    PtInRect(&pt, x, y): exe `lea edx,[esi+0x59A]` then
    `call [0x8474F8]` IAT (0x4CECC6), stdcall 3 args, callee pops 12;
    eax==0 -> straight `ret 4` epilogue (0x4CECD0): return 0, NO poly
    test.  Ours 0x619386 `call [IAT]` -- the REAL user32 import on
    both sides, stubbed symmetrically (iat kind), ret COMPUTED from
    the planted RECT and the pt arg (Windows semantics: left/top
    inclusive, right/bottom exclusive) so any set that moves pt
    across the boundary flips both sides together.  inline_ok is
    irrelevant-safe: both sides really call it.
    m_pPolygon NULL ([esi+0x5DE] exe / ours [esi+0x5DE]) -> BOTH
    sides return 1 without the poly test (0x4CECDF mov eax,1 /
    0x6193BB).
    CVidPoly::IsPtInPoly(m_pPolygon, m_nPolygon, &pt): static cdecl
    BOTH sides, caller cleans (exe 0x4CECF5 `call 0x7C0E40` +
    `add esp,0xC`; ours ILT 0x401feb -> real, same shape).  Args
    clean: the poly pointer and &pt are the same blk addresses both
    sides; m_nPolygon is zero-extended from the same planted word.
    Scripted ret.

NO chitin/game/global state at all on either side (exe never reads
[0x8cf6dc]; ours never reaches g_pBaldurChitin) -- the g2 seam is
deliberately absent, unlike c4cebe0 which needs it for the trap arm.

LAYOUT: exe-identical today.  m_rBounding 0x59A, m_pPolygon 0x5DE,
m_nPolygon 0x5E2 per the exe disasm AND the live PDB (our_offsets:
1434/1502/1506) -- field_mapped stays True to pin the map; today it
is identity for all three members (the drift table in c4cebe0's
docstring is stale: the current build reads the exe offsets too).
All three fields are READ-ONLY here -> planted per side at
ctx['off'][side]; no stores happen in the function.

Returns 'u8': the poly exit truncates (`and eax,0xff` exe /
`movzx eax,al` ours) -- the 'trunc' set drives a stub ret of 0x100
through it; the NULL-poly exit `mov eax,1` and the miss exit carry
PtInRect's 0/1.

SETS cover:
  basic       in rect, poly NULL -> 1.
  rect-out    pt (500,500) far outside -> 0.
  rect-edge   pt on the right/bottom edges (110,220) -> 0 (Windows
              excludes them; stub models PtInRect exactly).
  rect-corner pt on the left/top corner (10,20) -> 1 (inclusive).
  neg-out     negative pt (-5,-3) outside -> 0 (signed compares).
  poly-in     poly set, IsPtInPoly 1 -> 1.
  poly-out    poly set, IsPtInPoly 0 -> 0.
  poly-count  poly set with m_nPolygon 7 (word arg compares in the
              stub log), hit 1 -> 1.
  trunc       IsPtInPoly ret 0x100 -> both sides truncate to 0.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x600             # exe reads through m_nPolygon 0x5E2+2;
                              # the harness only ever ENLARGES the this
                              # block to our_end
PT_SIZE = 8                   # LONG x, LONG y
POLY_SIZE = 0x20              # m_pPolygon target (stub reads nothing)

RECT = (10, 20, 110, 220)     # m_rBounding, planted BOTH sides


def _ptin_rect(px, py):
    # Windows PtInRect: left/top INCLUSIVE, right/bottom EXCLUSIVE.
    l, t, r, b = RECT
    return 1 if (l <= px < r and t <= py < b) else 0


CASE = {
    'name': 'CGameTrigger::IsOverActivate',
    'short': 'Trigger::IsOverActivate',
    'exe': 0x4CECB0,
    'ours': 'CGameTrigger::IsOverActivate',
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': THIS_SIZE,
    'members': ('m_rBounding', 'm_pPolygon', 'm_nPolygon'),
    'field_mapped': True,
    'extra': {
        # USER32 PtInRect IAT: exe slot 0x8474F8 (call 0x4CECC6); ours
        # resolved by import name (real dllimport call at 0x619386).
        'ptinrect_orig': 0x8474F8,
        'ptinrect_ours': ('import', 'PtInRect'),
        'ispoly_orig': 0x7C0E40,   # CVidPoly::IsPtInPoly (static)
        'ispoly_ours': ('map', '?IsPtInPoly@CVidPoly@@SAEPBVCPoint@@FABV2@@Z'),
    },
    'returns': 'u8',
}

W = dict(px=50, py=100, poly=False, polyhit=0, npoly=3)

SETS = {
    'basic':       dict(W),                     # poly NULL -> 1
    'rect-out':    dict(W, px=500, py=500),     # outside -> 0
    'rect-edge':   dict(W, px=110, py=220),     # right/bottom excluded
    'rect-corner': dict(W, px=10, py=20),       # left/top inclusive -> 1
    'neg-out':     dict(W, px=-5, py=-3),       # negative outside -> 0
    'poly-in':     dict(W, poly=True, polyhit=1),
    'poly-out':    dict(W, poly=True, polyhit=0),
    'poly-count':  dict(W, poly=True, polyhit=1, npoly=7),
    'trunc':       dict(W, poly=True, polyhit=0x100),   # u8 truncate -> 0
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    pt = blk_alloc(PT_SIZE)
    poly = blk_alloc(POLY_SIZE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pt', pt, PT_SIZE, 'ref')])

    off = ctx['off'][side]
    # exe header offsets AND the live PDB agree today (identity field
    # map); pinned so a future drift trips the case instead of silently
    # planting the wrong slots
    assert off['m_rBounding'] == 0x59A
    assert off['m_pPolygon'] == 0x5DE
    assert off['m_nPolygon'] == 0x5E2

    # CGameTrigger fields: all READ-ONLY -> planted per side (pre-run
    # plants never enter the compare)
    m.set_this(off['m_rBounding'], struct.pack('<iiii', *RECT))
    m.set_this(off['m_pPolygon'],
               struct.pack('<I', poly if inp['poly'] else 0))
    m.set_this(off['m_nPolygon'], struct.pack('<H', inp['npoly']))
    m.set_arg('pt', 0, struct.pack('<ii', inp['px'], inp['py']))

    # PtInRect: IAT stub on BOTH sides, stdcall 3 args (callee pops 12);
    # ret computed from the same rect/pt values both sides branch on.
    m.add_stub({'name': 'USER32 PtInRect', 'kind': 'iat',
                'addr': addrs['ptinrect_' + side], 'conv': 'stdcall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': _ptin_rect(inp['px'], inp['py'])}})
    # IsPtInPoly(poly, count, pt): static cdecl BOTH sides, caller
    # cleans (add esp,0xc both); args clean (same blk addresses,
    # word-extended count from the same planted npoly).
    m.add_stub({'name': 'CVidPoly::IsPtInPoly', 'kind': 'code',
                'addr': addrs['ispoly_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'default': {'ret': inp['polyhit']}})
    return m
