"""0x4D4310 CUIManager::OnLButtonDblClk(CPoint) - differential emu case.

Exe shape (objdump 0x4D4310-0x4D43C8) - same walk as OnLButtonDown
(0x4D41D0) but NO focused-control dispatch: the capture gate becomes
"focused == NULL OR capture == KEYBOARD" and the focused pointer is
never dereferenced:
  push esi; esi = ecx
  cmp dword [esi+4],0 ; je exit            ; m_bInitialized
  cmp dword [esi+0x18],0 ; je exit         ; field_18 gate
  ecx = [esi+0x14]; test; jne 0x4d432c     ; focused != NULL ->
  cmp byte [esi+0x2C],2 ; jne exit         ;   capture must be KEYBOARD(2)
0x4d432c: cmp dword [esi],0 ; jne exit     ; m_bHidden gate (walk)
  edi = [esi+0xB6]; test; je exit          ; list tail
  ebp = [0x8474F8]                         ; USER32 PtInRect IAT slot
  reverse walk (node+4 prev, node+8 data): inlined CRect
  (right=ox+cx, bottom=oy+cy), warp chain eax=[panel+0] ->
  ecx=[eax+0x10] -> edx=[ecx]; push &r; push nID=[panel+0x20];
  call [edx+0x10]                          ; NormalizePanelRect slot +0x10
  push pt.y; push pt.x; push &r; call ebp  ; PtInRect, stdcall pops 12
  panel+0xF4 (m_bActive) zero -> next node
  lea ecx,[esp+0x14] (&pt); mov ecx,esi; call 0x4D2E60
                                           ; CUIPanel::OnLButtonDblClk
                                           ; DIRECT (nonvirtual)
  test eax; jne exit                       ; TRUE breaks the walk
  exit: pop esi; ret 8

Ours (src/CUIManager.cpp:313) mirrors every gate and the same walk.
The dbl-click-specific behavior this case pins: the OR-gate
(focused==NULL OR capture==KEYBOARD) - focused nonNULL with the wrong
capture type is a FULL exit (walk blocked), unlike OnLButtonDown where
only the dispatch is skipped; and the focused pointer is never
dereferenced (no vtable fixture needed).

Fixture: same manager/panel/list/warp plants as c4d41d0; PtInRect
stubbed at each image's own import with the ret COMPUTED from the
planted rect and pt; CUIPanel::OnLButtonDblClk stubbed DIRECT both
sides at each image's real address (&pt masked, rets drive the break).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::OnLButtonDblClk(CPoint)',
    'short': 'CUIManager::OnLButtonDblClk: OR-gate + panel walk',
    'exe': 0x4D4310,
    'ours': ('map', '?OnLButtonDblClk@CUIManager@@QAEXVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'extra': {
        # CUIPanel::OnLButtonDblClk - DIRECT call both sides (declared
        # nonvirtual in src/CUIPanel.h, exe calls 0x4D2E60 at 0x4d43a7).
        'pnl_orig': 0x4D2E60,
        'pnl_ours': ('map', '?OnLButtonDblClk@CUIPanel@@QAEHABVCPoint@@@Z'),
        # exe IAT slot vs ours' user32 dllimport (c4cebe0 precedent).
        'ptinrect_orig': 0x8474F8,
        'ptinrect_ours': ('import', 'PtInRect'),
    },
    'returns': 'void',
}

NORMV = 0x61000200  # CWarp::NormalizePanelRect vstub (vtable slot +0x10)

# Planted panel geometry, BOTH panels: origin (10,20), size (100,60) ->
# right 110 / bottom 80.  Windows PtInRect: left/top INCLUSIVE,
# right/bottom EXCLUSIVE - what the stub computes.
RECT = (10, 20, 110, 80)


def _ptin_rect(px, py):
    l, t, r, b = RECT
    return 1 if (l <= px < r and t <= py < b) else 0


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    script = blk_alloc(CASE['this_size'])
    warp = blk_alloc(0x20)
    wvt = blk_alloc(0x40)
    ctl = blk_alloc(0x20)  # focused target - planted, never dereferenced
    vx = blk_alloc(4)
    vy = blk_alloc(4)
    pa = blk_alloc(0x12A)  # panel A (list head)
    pb = blk_alloc(0x12A)  # panel B (list tail - walked first)
    na = blk_alloc(12)
    nb = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', script, CASE['this_size'],
                [('pt.x', vx, 4, 'val'), ('pt.y', vy, 4, 'val')])

    px = inp.get('px', 50)
    py = inp.get('py', 50)
    m.uc.mem_write(vx, struct.pack('<i', px))
    m.uc.mem_write(vy, struct.pack('<i', py))

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        cm = our_offsets(pdb, 'CUIManager')
        cp = our_offsets(pdb, 'CUIPanel')
        o_hid = cm['m_bHidden'][0]
        o_init = cm['m_bInitialized'][0]
        o_warp = cm['m_pWarp'][0]
        o_foc = cm['m_pFocusedControl'][0]
        o_f18 = cm['field_18'][0]
        o_cap = cm['m_nCaptureType'][0]
        p_mgr = cp['m_pManager'][0]
        p_nid = cp['m_nID'][0]
        p_org = cp['m_ptOrigin'][0]
        p_sz = cp['m_size'][0]
        p_act = cp['m_bActive'][0]
    else:
        o_hid, o_init, o_warp, o_foc, o_f18, o_cap = 0, 4, 0x10, 0x14, 0x18, 0x2C
        p_mgr, p_nid, p_org, p_sz, p_act = 0, 0x20, 0x24, 0x34, 0xF4

    # Zero seed: every guard field is planted below explicitly, so no
    # 0xAAAAAAAA ever gets dereferenced.
    m.set_this(0, b'\x00' * CASE['this_size'])
    m.uc.mem_write(script + o_init, struct.pack('<I', inp.get('init', 1)))
    m.uc.mem_write(script + o_f18, struct.pack('<I', inp.get('f18', 1)))
    m.uc.mem_write(script + o_hid, struct.pack('<I', inp.get('hidden', 0)))
    m.uc.mem_write(script + o_cap, bytes([inp.get('cap', 2)]))  # KEYBOARD
    m.uc.mem_write(script + o_foc,
                   struct.pack('<I', 0 if inp.get('no_focus') else ctl))
    # m_lPanels seed at the exe-frozen +0xAE (ours static_asserts it);
    # compat CTypedPtrList layout: (pad, head, tail, count, free, blocks,
    # stride).  Empty list = NULL head/tail, count 0.
    two = 0 if inp.get('empty') else 2
    m.uc.mem_write(script + 0xAE,
                   struct.pack('<7I', 0, na if two else 0,
                               nb if two else 0, two, 0, 0, 10))
    m.uc.mem_write(script + o_warp, struct.pack('<I', warp))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # Panels: m_pManager -> script, ids 0x11/0x22 (NormalizePanelRect's
    # only compared arg), shared rect, active flag.
    for panel, nid in ((pa, 0x11), (pb, 0x22)):
        m.uc.mem_write(panel + p_mgr, struct.pack('<I', script))
        m.uc.mem_write(panel + p_nid, struct.pack('<I', nid))
    m.uc.mem_write(pa + p_org, struct.pack('<ii', RECT[0], RECT[1]))
    m.uc.mem_write(pb + p_org, struct.pack('<ii', RECT[0], RECT[1]))
    m.uc.mem_write(pa + p_sz,
                   struct.pack('<ii', RECT[2] - RECT[0], RECT[3] - RECT[1]))
    m.uc.mem_write(pb + p_sz,
                   struct.pack('<ii', RECT[2] - RECT[0], RECT[3] - RECT[1]))
    act = inp.get('active', 1)
    m.uc.mem_write(pa + p_act, struct.pack('<I', act))
    m.uc.mem_write(pb + p_act, struct.pack('<I', act))

    # 12-byte CTypedPtrList nodes {next, prev, data}: head A (next 0,
    # prev B), tail B (next A, prev 0) - GetPrev walks B then A.
    m.uc.mem_write(na, struct.pack('<3I', 0, nb, pa))
    m.uc.mem_write(nb, struct.pack('<3I', na, 0, pb))

    # CWarp behind a fake vtable; NormalizePanelRect at slot +0x10.
    m.uc.mem_write(warp, struct.pack('<I', wvt))
    m.uc.mem_write(wvt + 0x10, struct.pack('<I', NORMV))

    m.add_stub({'name': 'CWarp::NormalizePanelRect', 'kind': 'code',
                'addr': NORMV, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                # &r is a stack address - differs across frames.
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, None],
                'default': {'ret': 0}})
    # CUIPanel::OnLButtonDblClk - direct call both sides, 1 stack arg
    # (&pt, stack address -> masked).  ret drives the break: rets[0]
    # hits panel B (walked first).
    pnl = {'name': 'CUIPanel::OnLButtonDblClk', 'kind': 'code',
           'addr': addrs['pnl_' + side], 'conv': 'thiscall', 'nargs': 1,
           'pop': 4, 'arg_masks': [0xFFFFFFFF, None],
           'default': {'ret': inp.get('pnl_ret', 0)}}
    if inp.get('pnl_rets') is not None:
        pnl['default']['rets'] = list(inp['pnl_rets'])
    m.add_stub(pnl)
    # user32 PtInRect at each image's own IAT/import (c4cebe0); ret
    # computed from the same rect/pt both sides branch on.
    m.add_stub({'name': 'USER32 PtInRect', 'kind': 'iat',
                'addr': addrs['ptinrect_' + side], 'conv': 'stdcall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'default': {'ret': _ptin_rect(px, py)}})
    return m


SETS = {
    # Guard gates: no calls, no writes, straight exit.
    'notinit':           dict(init=0),
    'no-f18':            dict(f18=0),
    'hidden':            dict(hidden=1),
    'empty':             dict(empty=True),
    # The dbl-click OR-gate: focused nonNULL with capture != KEYBOARD
    # is a FULL exit (walk blocked - contrast OnLButtonDown).
    'focused-cap0-exit': dict(cap=0),
    # Focused nonNULL + KEYBOARD capture: walk proceeds, no dispatch.
    'focused-cap2-walk': dict(pnl_rets=[0, 0]),
    # No focus -> OR-gate passes, walk still runs.
    'no-focus-walk':     dict(pnl_rets=[0, 0]),
    'no-focus-miss':     dict(no_focus=True, px=500, py=500),
    # Both panels hit, handler FALSE each time -> full walk, no break.
    'hit-continue':      dict(pnl_rets=[0, 0]),
    # Hit but panels inactive -> NormalizePanelRect + PtInRect only.
    'inactive':          dict(active=0),
    # First walked panel returns TRUE -> break, second panel never seen.
    'hit-break':         dict(pnl_rets=[1]),
}
