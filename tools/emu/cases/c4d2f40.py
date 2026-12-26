"""0x4D2F40 CUIPanel::OnMouseMove(const CPoint&) - differential emu case.

Exe shape (objdump 0x4D2F40-0x4D2F98):
  guards: m_bActive [this+0xF4] test -> exit when clear;
    m_bNeedMouseMove BYTE [this+0x109] test -> exit when clear
  esi = [this+0xC] (m_lControls tail); walk TAIL-first with GetPrev
  per control: BYTE [ctl+0x20] (m_bNeedMouseMove) test -> skip when
    clear; inline bounds relX/relY in [0, size] INCLUSIVE both ends;
    call [vt+0x08] IsOverPixel(&localPt) - eax!=0 -> dispatch
  dispatch: call [vt+0x14] OnMouseMove(relX, relY) - CPoint BY VALUE
    as two dword pushes - then straight to the epilogue: first dispatch
    ends the function (void; eax never set, stale guard value)
  ret 4

Ours (src/CUIPanel.cpp:245) is the same guard/walk/skip/dispatch shape
through the compat CTypedPtrList (runs real on the planted layout,
c552590 precedent).

Fixture: as c4d2d80 plus the two m_bNeedMouseMove bytes (panel +0x109
via our_offsets, control +0x20 frozen CUIControlBase layout); the
control handlers are vstubs, IsOverPixel ret from the set.  hit-first
with TWO dispatching controls pins exit-after-first-dispatch through
the call-list length; isover-false pins the full walk with no dispatch.

'void': the exe leaves eax stale (guard-value leftover), so only the
stub sequence and writes are compared, not the return.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::OnMouseMove(const CPoint&)',
    'short': 'CUIPanel::OnMouseMove: mm guards + skip flags + dispatch',
    'exe': 0x4D2F40,
    'ours': ('map', '?OnMouseMove@CUIPanel@@QAEXABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}

# Fake CUIControlBase vtable vstubs (slot order frozen in
# CUIControlBase.h; 0x61000200 = the c4d2cc0 stub-page family).
SETA = 0x61000210
ISOV = 0x61000214
MMV = 0x61000218
LBV = 0x6100021C
DCV = 0x61000220
RBV = 0x61000224

# Planted panel geometry; bounds INCLUSIVE both ends.
ORG = (10, 20)
SZ = (100, 60)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    panel = blk_alloc(CASE['this_size'])
    manager = blk_alloc(0x40)
    ctl1 = blk_alloc(0x40)
    ctl2 = blk_alloc(0x40)
    cvt = blk_alloc(0x40)
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    pt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', panel, CASE['this_size'],
                [('pt', pt, 8, 'ref')])

    px = inp.get('px', 50)
    py = inp.get('py', 50)
    act = inp.get('act', 1)
    pnlmm = inp.get('pnlmm', 1)
    nctl = inp.get('nctl', 2)
    ctlmm = inp.get('ctlmm', 1)
    isover = inp.get('isover', 1)

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        cp = our_offsets(pdb, 'CUIPanel')
        p_mgr = cp['m_pManager'][0]
        p_act = cp['m_bActive'][0]
        p_pnlmm = cp['m_bNeedMouseMove'][0]
    else:
        p_mgr, p_act, p_pnlmm = 0, 0xF4, 0x109

    m.set_this(0, b'\x00' * CASE['this_size'])
    m.uc.mem_write(panel + p_mgr, struct.pack('<I', manager))
    m.uc.mem_write(panel + p_act, struct.pack('<I', act))
    m.uc.mem_write(panel + p_pnlmm, struct.pack('<B', pnlmm))

    nctl_list = {0: (0, 0), 1: (n1, n1), 2: (n1, n2)}[nctl]
    m.uc.mem_write(panel + 8, struct.pack('<I', nctl_list[0]))
    m.uc.mem_write(panel + 0xC, struct.pack('<I', nctl_list[1]))
    m.uc.mem_write(panel + 0x10, struct.pack('<I', nctl))
    m.uc.mem_write(n1, struct.pack('<III', n2 if nctl == 2 else 0, 0, ctl1))
    m.uc.mem_write(n2, struct.pack('<III', 0, n1, ctl2))

    for ctl in (ctl1, ctl2):
        m.uc.mem_write(ctl, struct.pack('<I', cvt))
        m.uc.mem_write(ctl + 0x20, struct.pack('<B', ctlmm))
    for off, val in ((0x04, SETA), (0x08, ISOV), (0x14, MMV),
                     (0x18, LBV), (0x20, DCV), (0x24, RBV)):
        m.uc.mem_write(cvt + off, struct.pack('<I', val))
    m.uc.mem_write(pt, struct.pack('<ii', px, py))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CUIControlBase::IsOverPixel', 'kind': 'code',
                'addr': ISOV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF, None],
                'default': {'ret': isover}})
    m.add_stub({'name': 'CUIControlBase::OnMouseMove', 'kind': 'code',
                'addr': MMV, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    return m


SETS = {
    # Inactive panel: straight exit, no calls.
    'inactive':      dict(act=0),
    # Panel m_bNeedMouseMove clear: second guard rejects, no calls.
    'no-panel-mm':   dict(pnlmm=0),
    # Empty list: guards pass, no walk.
    'empty':         dict(nctl=0),
    # Both controls' m_bNeedMouseMove clear: walk skips everything, no
    # virtual calls at all.
    'no-ctl-mm':     dict(ctlmm=0),
    # Point outside the panel bounds (INCLUSIVE corner semantics).
    'miss':          dict(px=500, py=500),
    'edge-in':       dict(px=ORG[0] + SZ[0], py=ORG[1] + SZ[1]),
    'edge-out':      dict(px=ORG[0] + SZ[0] + 1, py=ORG[1] + SZ[1] + 1),
    # IsOverPixel false on both controls: 2 ISOV calls, no dispatch.
    'isover-false':  dict(isover=0),
    # Two dispatching controls but the exe exits after the FIRST
    # OnMouseMove - exactly one ISOV + one MM call pins that.
    'hit-first':     dict(),
    # Single dispatching control.
    'single-hit':    dict(nctl=1),
}
