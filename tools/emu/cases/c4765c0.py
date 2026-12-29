"""Emulation case: CGameArea::OnActionButtonDblClk  (exe 0x4765C0).

In-bounds center-on-click: exe 0x4765c2-0x47665e gates on
  pt.x >= rViewPort.left  (0x4765c2 cmp/jl -> 0x476676 exit)
  pt.x <  rViewPort.right (0x4765d2 cmp/jge)
  pt.y >= rViewPort.top   (0x4765e2 cmp/jl)
  pt.y <  rViewPort.bottom(0x4765f2 cmp/jge)
  state word == 0         (0x476600 mov ecx,[0x8cf6dc] g_pBaldurChitin;
                           0x476606 mov edx,[ecx+0x1c54] -> CInfGame;
                           0x47660c cmp word ptr [edx+0x1b96],0 / jne)
then 0x476616-0x476624 user32!CopyRect(&local, &rViewPort) through the
IAT slot 0x8474d8 (import table: USER32.dll CopyRect, stdcall, pops 8),
reads R-L (0x476625-0x476636) and B-T (0x476632-0x47663c) out of the
copied local -> cdq/sub/sar/neg (trunc-toward-zero, the standard signed
div-by-2 sequence) -> 0x47663e call 0x5cdfc0
CInfinity::GetWorldCoordinates(&pt) (returns &CPoint, callee pops 8) ->
0x476652 call 0x5d11f0 CInfinity::SetViewPosition(wx - (R-L)/2,
wy - (B-T)/2, TRUE).

Ours (src/CGameArea.cpp OnActionButtonDblClk) matches the exe arm for
arm IN THE EMU'S REGIME, with two deliberate iwd2r deviations layered
on top -- both invisible here because the layout globals this regime
reads are all zero, which collapses them to identity:
  !IsOnPanels(pt)  -- ours' extra middle gate (iwd2r::IsOnWorldPanels).
     exe 0x4765c2-0x47665e has no panel gate; ours adds it because in
     the beside-panels layout the screen view spans the panels too
     (src/ScreenLayout.h).  With s_floating/s_standing empty and
     s_besideLayout NULL, IsOnWorldPanels is false for every point, so
     the gate cannot fire here.  The gate-true arm is NEEDS-STATE: it
     needs the fork's platform-layer panel layout, which the exe has no
     counterpart of -- planting it would DIFF BY DESIGN.
  GetClearView() dims -- exe divides by the copied rViewPort's R-L/B-T
     (0x476625-0x47663c); ours divides by GetClearView() ==
     AbovePanels(rViewPort) (src/CInfinity.cpp DEVIATION "The world
     goes on beside the panels"; ours' SetViewPosition clamps against
     GetClearView too, CInfinity.cpp "GetClearView for the width
     too").  AbovePanels is identity while s_besideLayout is NULL, so
     the dims equal the planted rect here -- pinned exactly by the
     odd-width set (7/5).  The beside-panels regime is the same
     NEEDS-STATE.

rViewPort.PtInRect out-of-line through the user32!PtInRect IAT import
(ours 0x52f94a call [__imp__PtInRect@12]; the exe inlines the same
inclusive-left/exclusive-right compares -- ours-only iat stub,
inline_ok, ret computed from the planted rect/pt), g_pBaldurChitin->
GetObjectGame()->GetState() == 0 out-of-line (stubbed, inline_ok: the
exe inlines both derefs), inline CRect copy via movups (no CopyRect
call -- exe-only iat stub, inline_ok), GetWorldCoordinates /
SetViewPosition twin stubs with x/y/flag COMPARED (the row's substance:
pins (wx - (R-L)/2, wy - (B-T)/2, 1)).

Stub needs added to machine.py for this case:
  copy_n      -- CopyRect's 16-byte copy: a 2-arg ABI whose length is
                 the callee's property ('copy' reads n from a third
                 stack arg the exe never pushes).
  store_point -- GetWorldCoordinates' CPoint handoff: the exe reads the
                 RETURNED pointer's target, ours' MSVC2022 caller reads
                 its own hidden-sret buffer; the action writes the (x,y)
                 pair through each side's own buffer and returns the
                 planted point for the exe's [eax] read.

Layout (live ours-side offsets asserted against the exe literals,
c424180 pattern): m_cInfinity at +0x4CC (exe 0x476606's counterpart
frames), rViewPort at +0x514 (L/T/R/B at +0/4/8/12 -- RECT order is
Windows-compat, fixed).  this window 0x600 covers +0x520.
"""

from struct import pack

CASE = {
    'name': 'CGameArea::OnActionButtonDblClk',
    'short': 'c4765c0',
    'exe': 0x4765C0,
    'ours': 'CGameArea::OnActionButtonDblClk',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x600,     # covers rViewPort L/T/R/B at +0x514..+0x520
    'members': (),
    'field_mapped': False,
    'extra': {
        'gwc_orig': 0x5CDFC0,
        'gwc_ours': ('map', '?GetWorldCoordinates@CInfinity@@QAE?AVCPoint@@ABV2@@Z'),
        'svp_orig': 0x5D11F0,
        'svp_ours': ('map', '?SetViewPosition@CInfinity@@QAEHHHE@Z'),
        # Ours-only: the exe inlines both gate derefs (0x476600/0x476606
        # chain, word 0x1b96); ours calls them out-of-line.
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gst_ours': ('map', '?GetState@CInfGame@@QAEFXZ'),
        # Ours-only: user32!PtInRect IAT slot in the ours build (the exe
        # inlines the bounds compares).
        'pir_ours': ('map', '__imp__PtInRect@12'),
        # g_pBaldurChitin: exe .data literal vs ours' build-map global.
        'gbc_orig': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # user32!CopyRect IAT slot (import table), exe side only.
        'copyrect_iat': 0x8474D8,
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    'ci': 0x4CC,      # m_cInfinity (exe reads this+0x4cc as ecx)
    'rect': 0x514,    # rViewPort left/top/right/bottom at +0/4/8/12
    'gchain': 0x1C54, # fake-chitin slot holding the CInfGame ptr
    'state': 0x1B96,  # fake-CInfGame state WORD
}

# sets: pt (x, y), rect (l, t, r, b), state gate word, world point the
# GetWorldCoordinates stub hands back.
_SETS_BASE = {
    'pt': (200, 150),
    'rect': (100, 50, 300, 250),
    'state': 0,
    'wx': 1000,
    'wy': 2000,
}

SETS = {
    # In-bounds center: SVP(1000 - 100, 2000 - 100, 1) = (900, 1900, 1);
    # all three stub calls fire.
    'center': dict(_SETS_BASE),
    # Odd width/height: -(7/2) = -3, -(5/2) = -2 (trunc toward zero --
    # the exe's cdq/sub/sar/neg and ours' C++ / -2 agree); negative
    # world point flows through.
    'odd-width': {**_SETS_BASE, 'rect': (0, 0, 7, 5), 'pt': (3, 2),
                  'wx': -9, 'wy': -15},
    # x == left: inclusive (jl exits only on strictly less) -> arm runs.
    'edge-left': {**_SETS_BASE, 'pt': (100, 150), 'wx': 7, 'wy': -7},
    # x == right: exclusive (jge exits) -> no calls.
    'edge-right': {**_SETS_BASE, 'pt': (300, 150)},
    # y == top: inclusive -> arm runs.
    'edge-top': {**_SETS_BASE, 'pt': (200, 50), 'wx': 3, 'wy': 5},
    # y == bottom: exclusive -> no calls.
    'edge-bottom': {**_SETS_BASE, 'pt': (200, 250)},
    # x == left - 1: strict exit -> no calls.
    'out-left': {**_SETS_BASE, 'pt': (99, 150)},
    # State word nonzero: bounds pass, gate exits at 0x47660c jne ->
    # no CopyRect/GetWorldCoordinates/SetViewPosition.
    'state7': {**_SETS_BASE, 'state': 7},
    # Negative rect and pt: signed compares hold (-100 >= -200, -100 <
    # -40); width 160 -> -(160/2) = -80; SVP(5 - 80, -5 - 40, 1).
    'neg-rect': {**_SETS_BASE, 'rect': (-200, -100, -40, -20),
                 'pt': (-100, -60), 'wx': 5, 'wy': -5},
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'ci': layout.nested_offset(pdb, 'CGameArea', ('m_cInfinity',)),
            'rect': layout.nested_offset(
                pdb, 'CGameArea', ('m_cInfinity', 'rViewPort')),
            # Fake-chitin/fake-CInfGame slots are exe-listing semantics
            # (ours' gate is stubbed out-of-line and never reads them).
            'gchain': _EXE_OFFS['gchain'],
            'state': _EXE_OFFS['state'],
        }
        # Live layout-parity pins: a silent drift here would plant the
        # rect where neither side reads it and fake an EQUAL.
        assert off['ci'] == _EXE_OFFS['ci'], (hex(off['ci']))
        assert off['rect'] == _EXE_OFFS['rect'], (hex(off['rect']))
    else:
        off = dict(_EXE_OFFS)
    # Only the this-window offsets are bounded by this_size; gchain /
    # state live inside the fake chitin/CInfGame blocks.
    for k in ('ci', 'rect'):
        assert off[k] + 4 <= CASE['this_size'], (k, hex(off[k]))
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    npt = blk_alloc(8)            # const CPoint& -- pushed by reference
    chitin = blk_alloc(0x1D00)    # fake CBaldurChitin: [+gchain] -> game
    objgame = blk_alloc(0x1C00)   # fake CInfGame: word [+state] = gate
    wpt = blk_alloc(8)            # world point the stub "returns"
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', npt, 8, 'ref')])

    m.uc.mem_write(npt, pack('<ii', *inp['pt']))
    m.uc.mem_write(wpt, pack('<ii', inp['wx'], inp['wy']))
    m.set_this(off['rect'], pack('<iiii', *inp['rect']))

    # Gate chain: exe inlines g_pBaldurChitin -> +0x1c54 -> word
    # +0x1b96; ours reads the same global then takes the stubbed
    # out-of-line GetObjectGame()/GetState() pair below.  Both sides'
    # globals get the same deterministic chitin block address.
    m.uc.mem_write(addrs['gbc_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + off['gchain'], pack('<I', objgame))
    m.uc.mem_write(objgame + off['state'], pack('<h', inp['state'] & 0x7fff))

    if side == 'orig':
        # exe-only: user32!CopyRect(&local, &rViewPort) via the IAT
        # slot; ours inlines the CRect copy, so inline_ok drops the
        # call from the compared stream.  arg 0 is the exe's stack
        # local (per-side), arg 1 is this+rViewPort -- both masked.
        m.add_stub({
            'name': 'user32!CopyRect',
            'kind': 'iat', 'addr': addrs['copyrect_iat'],
            'conv': 'stdcall', 'nargs': 2, 'pop': 8,
            'arg_masks': [0, 0],
            'action': 'copy_n', 'n': 16,
            'inline_ok': True,
        })

    m.add_stub({
        'name': 'CInfinity::GetWorldCoordinates(const CPoint&)',
        'kind': 'func', 'addr': addrs['gwc_' + side],
        'conv': 'thiscall', 'nargs': 2, 'pop': 8,
        # this = &m_cInfinity and the hidden sret slot are per-side ->
        # masked; &pt is the same deterministic block both sides ->
        # compared (pins the reference the world point comes from).
        'arg_masks': [0, 0, None],
        'action': 'store_point', 'k': 0,
        'x': inp['wx'], 'y': inp['wy'],
        'ret': wpt,   # exe's caller reads [eax]; ours reads the sret
    })

    m.add_stub({
        # THE row's substance: x/y/flag COMPARED -- pins
        # (wx - (R-L)/2, wy - (B-T)/2, TRUE) on both sides; this =
        # &m_cInfinity per-side -> masked.
        'name': 'CInfinity::SetViewPosition(INT,INT,BYTE)',
        'kind': 'func', 'addr': addrs['svp_' + side],
        'conv': 'thiscall', 'nargs': 3, 'pop': 0xC,
        'arg_masks': [0, None, None, None],
    })

    if side == 'ours':
        # Ours-only: user32!PtInRect(&rViewPort, pt.x, pt.y) through the
        # ours build's IAT slot; the exe inlines the identical
        # inclusive-left/exclusive-right compares, so inline_ok drops it
        # from the compared stream.  The stub's BOOL must match the exe's
        # inline answer exactly, so it is computed from the same planted
        # rect/pt the exe compares against.
        l, t, r, b = inp['rect']
        px, py = inp['pt']
        m.add_stub({
            'name': 'user32!PtInRect',
            'kind': 'iat', 'addr': addrs['pir_ours'],
            'conv': 'stdcall', 'nargs': 3, 'pop': 0xC,
            'arg_masks': [0, 0, 0],
            # plain stubs carry their return in the 'default' dict
            # (the top-level 'ret' key only survives via an action).
            'default': {'ret': 1 if (l <= px < r and t <= py < b) else 0},
            'inline_ok': True,
        })
        # Ours-only gate calls, inline_ok (the exe inlines both):
        # GetObjectGame reads the planted fake chitin and hands back the
        # fake CInfGame; GetState returns the gate word.
        m.add_stub({
            'name': 'CBaldurChitin::GetObjectGame()',
            'kind': 'func', 'addr': addrs['gog_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'arg_masks': [0],
            'default': {'ret': objgame},
            'inline_ok': True,
        })
        m.add_stub({
            'name': 'CInfGame::GetState()',
            'kind': 'func', 'addr': addrs['gst_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'arg_masks': [0],
            'default': {'ret': inp['state']},
            'inline_ok': True,
        })
    return m
