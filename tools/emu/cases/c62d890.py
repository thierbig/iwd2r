"""0x62D890 CUIControlButtonInventorySlot::OnLButtonUp -- the inventory slot
button's left-button release (evidence docs/evidence/62D890.md; the body fix
is add6e233, GLM's comment on #219).

Shape, verified instruction-by-instruction against the exe listing
(0x62D890-0x62DA0F, `ret 8` -- CPoint by value as two dword stack slots,
exethiscall) and our build's own listing (base 0x755290, same three gates):

  1. pInventory = g_pBaldurChitin->m_pEngineInventory (exe `mov eax,
     ds:0x8CF6DC; mov esi,[eax+0x1C68]`, ours the same field at 0x1C68);
     NULL -> CUtil::UtilAssert(0x19B9, ...) -- never driven (the assert is
     noreturn and both sides seed a live inventory).
  2. !pInventory->m_bMultiPlayerViewable (exe [esi+0x518], ours 0x518 after
     #246's CScreenInventory pack; the
     CScreenInventory drift) -> return with ZERO calls and ZERO writes.
  3. field_666 == 0 -> straight to the base handler with the RAW point
     (exe 0x62d9fb; no field clear -- nothing was dragging).
  4. field_666 != 0 and IsOver(pt): exe inlines the four rect compares off
     this+0xE/+0x12/+0x16/+0x1A (0x62d8d8-0x62d8ff); ours calls the
     out-of-line ?IsOver@CUIControlBase@@QAEHABVCPoint@@@Z (0x702890), whose
     body is those same four compares -- it runs REAL (no stub, so no call
     event) and cannot skew the verdict.  Inside: field_66A != 0 ->
     BeginSwap / SwapWithSlot(m_nID, TRUE, -1, TRUE) / EndSwap; field_66A
     == 0 -> straight to the tail.  Base handler gets the RAW point.
  5. field_666 != 0, not IsOver: nSlot = GetSlotByPosition(pt).
     - nSlot == -1 (portrait): pt += m_pPanel->m_ptOrigin FIRST, then
       GetPortraitByPosition(pt).  THE FIX (add6e233): the exe adds the
       panel offset INTO its only coordinate locals and never restores them
       (0x62d945 `add ebp,ecx` = offset y in EBP, 0x62d94d `mov
       [esp+0x1c],edx` = offset x back into the incoming pt.x slot), so the
       base-handler tail at 0x62d9dd forwards the OFFSET point on BOTH
       portrait paths -- hit (0x62d973-0x62d982 -> EndSwap) and miss
       (0x62d95f-0x62d971 -> SwapWithSlot(m_nID, TRUE, -1, TRUE) ->
       EndSwap).  Ours reassigns `pt` before both calls (src/CScreenInventory
       .cpp:5903), so the same two stub sites and the same tail see the
       offset point; a case built against the pre-fix body would DIFF on the
       CUIControlButton::OnLButtonUp args of sets portrait-hit/portrait-miss
       (the raw point there).  Ours also writes BOTH incoming arg slots back
       ([ebp+8]/[ebp+0xC]); the exe rewrites only x -- stack-region writes
       are dropped non-strict, and the two sides' base-handler ARGS are the
       compared observable.
     - nSlot == 50 (appearance): BeginSwap, SwapWithAppearance; FALSE ->
       SwapWithSlot(m_nID, FALSE, -1, TRUE) -- the exe's `push eax` after
       `test eax,eax` pushes the 0 the call returned (0x62d9a5) -- then
       EndSwap.
     - else: BeginSwap, SwapWithSlot(nSlot, TRUE, -1, TRUE); FALSE ->
       SwapWithSlot(m_nID, FALSE, -1, TRUE), EndSwap.
     All three paths: base handler with the RAW point, then field_666 = 0.
  6. Tail: field_666 = 0 (exe 0x62d9e6 dword store; both sides store it
     before the base call) and the base handler 0x4D4E10 with the two dword
     args (`ret 8`).

Layout: the inherited CUIControlBase fields are identical on both sides
(pack(push,2): m_pPanel +0x6, m_nID +0xA, m_ptOrigin +0xE, m_size +0x16),
and since #257 packed the inventory controls and their bases to the exe
layout this class's own flags sit at the exe's 0x666/0x66A on both sides
(before it, OUR CUIControlButton was 2 bytes larger and they sat at
0x668/0x66C).  CASE['field_mapped'] stays on and every seed still goes
through ctx['off'][side], so a future drift fails the asserts below loudly;
CScreenInventory::m_bMultiPlayerViewable is now 0x518 on both sides
(#246's pack moved it off 0x4E0) and CUIPanel::m_ptOrigin is 0x24 on both.

Stub policy: every game call the body makes is stubbed under ONE name per
callee (thiscall; pops taken from the exe's own `ret n` tails: base /
GetSlotByPosition / GetPortraitByPosition / SwapWithPortrait ret 8,
SwapWithSlot ret 0x10, BeginSwap/EndSwap/SwapWithAppearance bare ret), so
the call log -- including the base handler's forwarded point -- IS the
compared contract.  The stubs are the seam: GetSlotByPosition,
GetPortraitByPosition, SwapWithAppearance and SwapWithSlot rets are scripted
per set to choose the arms.

MEASURED (oracle emu, 13 sets): every set EQUAL on this worktree's build.
Against a build of the PRE-FIX body (the add6e233 hunk reverted in
src/CScreenInventory.cpp, nothing else changed) the same 13 sets give
exactly 3 DIFF -- portrait-hit, portrait-miss, portrait-miss-origin-negative
-- each on the base-handler args (`[5] orig ... ['this','0x6c','0xe6']` /
`ours ... ['this','0x8','0x1e']`), i.e. the case pins the fix and nothing
else moved; portrait-hit-origin-zero stays EQUAL, as documented in its set
comment.  See docs/evidence/62D890.md for the measurement.
"""

import struct

CASE = {
    'name': 'CUIControlButtonInventorySlot::OnLButtonUp',
    'short': 'InvSlot::OnLButtonUp',
    'exe': 0x62D890,
    'ours': 'CUIControlButtonInventorySlot::OnLButtonUp',
    'convention': 'thiscall',
    'this_class': 'CUIControlButtonInventorySlot',
    'this_size': 0x680,
    'members': ('m_pPanel', 'm_nID', 'm_ptOrigin', 'm_size',
                'field_666', 'field_66A'),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        # CBaldurChitin::m_pEngineInventory: exe +0x1C68 (ours the same
        # offset, still resolved live below)
        'chitin': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'base': 0x4D4E10,
        'base_ours': ('map', 'CUIControlButton::OnLButtonUp'),
        'slot': 0x626050,
        'slot_ours': ('map', 'CScreenInventory::GetSlotByPosition'),
        'portrait': 0x626140,
        'portrait_ours': ('map', 'CScreenInventory::GetPortraitByPosition'),
        'begin': 0x62F100,
        'begin_ours': ('map', 'CScreenInventory::BeginSwap'),
        'end': 0x62F230,
        'end_ours': ('map', 'CScreenInventory::EndSwap'),
        'swap': 0x62F360,
        'swap_ours': ('map', 'CScreenInventory::SwapWithSlot'),
        'swpor': 0x6305B0,
        'swpor_ours': ('map', 'CScreenInventory::SwapWithPortrait'),
        'swapp': 0x630930,
        'swapp_ours': ('map', 'CScreenInventory::SwapWithAppearance'),
    },
    'returns': 'void',
}

EXE_INV = 0x1C68                # CBaldurChitin::m_pEngineInventory
EXE_VIEWABLE = 0x518            # CScreenInventory::m_bMultiPlayerViewable
EXE_PANEL_ORIGIN = 0x24         # CUIPanel::m_ptOrigin


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    off = ctx['off'][side]
    this = blk_alloc(CASE['this_size'])
    panel = blk_alloc(0x40)                 # CUIPanel: m_ptOrigin at +0x24
    inv = blk_alloc(0x520)                  # CScreenInventory (m_bMultiPlayerViewable 0x518)
    chitin = blk_alloc(0x2000)              # CBaldurChitin (exe 0x1C68)
    px = blk_alloc(4)
    py = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt.x', px, 4, 'val'), ('pt.y', py, 4, 'val')])
    m.set_arg('pt.x', 0, pack('<i', inp['pt'][0]))
    m.set_arg('pt.y', 0, pack('<i', inp['pt'][1]))

    if side == 'ours':
        import layout
        pdb = ctx['pdb']
        bo = layout.our_offsets(pdb, 'CBaldurChitin')
        so = layout.our_offsets(pdb, 'CScreenInventory')
        po = layout.our_offsets(pdb, 'CUIPanel')
        # live layout asserts: the drifts this case documents must fail loudly
        # rather than let a seed miss its plant (c480480/c42fa60 pattern)
        assert off['m_pPanel'] == 6 and off['m_ptOrigin'] == 0xE
        assert off['m_size'] == 0x16
        assert off['field_666'] == 0x666 and off['field_66A'] == 0x66A
        a_inv = bo['m_pEngineInventory'][0]
        a_view = so['m_bMultiPlayerViewable'][0]
        a_porg = po['m_ptOrigin'][0]
        assert a_inv == EXE_INV == 0x1C68
        assert a_view == EXE_VIEWABLE and a_porg == EXE_PANEL_ORIGIN
    else:
        a_inv = EXE_INV
        a_view = EXE_VIEWABLE
        a_porg = EXE_PANEL_ORIGIN

    # this: the panel link, the id the swap arms pass, the rect IsOver tests,
    # the two gate flags (all through ctx['off'][side] -- the +2 own-member
    # drift of this class is bridged by field_map on the tail store)
    m.set_this(off['m_pPanel'], pack('<I', panel))
    m.set_this(off['m_nID'], pack('<I', inp.get('nid', 42)))
    m.set_this(off['m_ptOrigin'], pack('<ii', inp['rect'][0], inp['rect'][1]))
    m.set_this(off['m_size'], pack('<ii', inp['rect'][2], inp['rect'][3]))
    m.set_this(off['field_666'], pack('<i', inp['drag']))
    m.set_this(off['field_66A'], pack('<i', inp['swapflag']))

    # panel origin: the portrait offset the exe adds into pt (and into the
    # incoming pt.x slot) before GetPortraitByPosition and the base tail
    m.uc.mem_write(panel + a_porg, pack('<ii', inp['origin'][0],
                                        inp['origin'][1]))
    # inventory: the viewable gate
    m.uc.mem_write(inv + a_view, pack('<i', inp['viewable']))

    # g_pBaldurChitin -> fixture chitin -> m_pEngineInventory
    m.uc.mem_write(addrs['chitin' if side == 'orig' else 'chitin_ours'],
                   pack('<I', chitin))
    m.uc.mem_write(chitin + a_inv, pack('<I', inv))

    def stub(name, key, nargs, pop, **kw):
        m.add_stub({'name': name, 'kind': 'code',
                    'addr': addrs[key + ('' if side == 'orig' else '_ours')],
                    'conv': 'thiscall', 'nargs': nargs, 'pop': pop, **kw})

    stub('CUIControlButton::OnLButtonUp', 'base', 2, 8,
         default={'ret': 0})
    stub('CScreenInventory::GetSlotByPosition', 'slot', 2, 8,
         default={'ret': inp.get('slot', 0)})
    stub('CScreenInventory::GetPortraitByPosition', 'portrait', 2, 8,
         default={'ret': inp.get('portrait', -1)})
    stub('CScreenInventory::BeginSwap', 'begin', 0, 0, default={'ret': 0})
    stub('CScreenInventory::EndSwap', 'end', 0, 0, default={'ret': 0})
    stub('CScreenInventory::SwapWithSlot', 'swap', 4, 0x10,
         default={'ret': 0}, rets=list(inp.get('swapslot', [1])))
    stub('CScreenInventory::SwapWithPortrait', 'swpor', 2, 8,
         default={'ret': 0})
    stub('CScreenInventory::SwapWithAppearance', 'swapp', 0, 0,
         default={'ret': inp.get('appearance', 0)})
    return m


# the rect every set starts from: m_ptOrigin (10,20), m_size (30,40) ->
# IsOver for 10 <= x <= 40 and 20 <= y <= 60.
RECT = (10, 20, 30, 40)
INSIDE = (25, 30)
OUTSIDE = (8, 30)

SETS = {
    # 1. the viewable gate wins over everything: no calls, no writes
    'not-viewable': dict(pt=INSIDE, rect=RECT, drag=1, swapflag=1,
                         viewable=0, origin=(100, 200)),
    # 2. no drag in progress: base handler with the RAW point, no writes
    'no-drag-base-raw': dict(pt=INSIDE, rect=RECT, drag=0, swapflag=1,
                             viewable=1, origin=(100, 200)),
    # 3. inside + field_66A: Begin/swap(m_nID,1,-1,1)/End, raw point forward
    'inside-swap-slot': dict(pt=INSIDE, rect=RECT, drag=1, swapflag=1,
                             viewable=1, origin=(100, 200)),
    # 4. inside, field_66A == 0: straight to the tail, raw point, clear 666
    'inside-no-swap-tail': dict(pt=INSIDE, rect=RECT, drag=1, swapflag=0,
                                viewable=1, origin=(100, 200)),
    # 5. the inclusive upper bounds of IsOver (x == ox+cx, y == oy+cy)
    'inside-upper-edge': dict(pt=(40, 60), rect=RECT, drag=1, swapflag=1,
                              viewable=1, origin=(100, 200)),
    # 6. slot hit, swap ok: Begin/swap(nSlot)/End, raw point forward
    'slot-swap-ok': dict(pt=OUTSIDE, rect=RECT, drag=1, swapflag=0,
                         viewable=1, origin=(100, 200), slot=7,
                         swapslot=[1]),
    # 7. slot hit, swap refused -> the m_nID fallback swap, then End
    'slot-swap-fail-fallback': dict(pt=OUTSIDE, rect=RECT, drag=1,
                                    swapflag=0, viewable=1, origin=(100, 200),
                                    slot=7, swapslot=[0]),
    # 8. slot 50 -> appearance path, kept
    'slot50-appearance-ok': dict(pt=OUTSIDE, rect=RECT, drag=1, swapflag=0,
                                 viewable=1, origin=(100, 200), slot=50,
                                 appearance=1),
    # 9. slot 50, appearance refused -> the m_nID fallback swap
    'slot50-appearance-fail': dict(pt=OUTSIDE, rect=RECT, drag=1, swapflag=0,
                                   viewable=1, origin=(100, 200), slot=50,
                                   appearance=0),
    # 10. PORTRAIT HIT -- the fix: GetPortraitByPosition AND the base handler
    # both get the point offset by the panel origin (100+x, 200+y)
    'portrait-hit': dict(pt=OUTSIDE, rect=RECT, drag=1, swapflag=0,
                         viewable=1, origin=(100, 200), slot=-1,
                         portrait=3),
    # 11. PORTRAIT MISS -- same offset point, then the m_nID swap fallback
    'portrait-miss': dict(pt=OUTSIDE, rect=RECT, drag=1, swapflag=0,
                          viewable=1, origin=(100, 200), slot=-1,
                          portrait=-1),
    # 12. zero panel origin: offset point == raw point (the fix is invisible
    # by construction -- keeps the case honest about what it is pinning)
    'portrait-hit-origin-zero': dict(pt=OUTSIDE, rect=RECT, drag=1,
                                     swapflag=0, viewable=1, origin=(0, 0),
                                     slot=-1, portrait=0),
    # 13. negative panel origin: offset point < raw point on both axes
    'portrait-miss-origin-negative': dict(pt=OUTSIDE, rect=RECT, drag=1,
                                          swapflag=0, viewable=1,
                                          origin=(-40, -20), slot=-1,
                                          portrait=-1),
}
