"""0x4D2E60 CUIPanel::OnLButtonDblClk(const CPoint&) - differential emu case.

Exe shape (objdump 0x4D2E60-0x4D2F40):
  guard: m_bActive [this+0xF4] test -> exit 0 when clear
  esi = [this+0xC] (m_lControls tail); walk TAIL-first with GetPrev:
    per iter: ecx = [pos+8] (node->data = control); nextpos = [pos+4]
    (node->pPrev) saved at [esp+0x10]
  inline bounds: relX = pt.x - [this+0x24] must be in [0, [this+0x34]],
    relY likewise against +0x28/+0x38 - INCLUSIVE both ends (jl/jg)
  vtable ecx = [ctl]; call [vt+0x08] IsOverPixel(&localPt) with a stack
    pt copy = (pt - panel origin); eax==0 -> next control
  hit: call [vt+0x20] OnLButtonDblClk(relX, relY) - CPoint BY VALUE as
    two dword pushes; eax!=0 -> return 1, else keep walking
  miss path: xor eax -> 0; ret 4

Ours (src/CUIPanel.cpp:210) is the same guard/walk/bounds/dispatch
shape through the compat CTypedPtrList (GetTailPosition/GetPrev run
real on the planted 7-dword layout, c552590 precedent).

Fixture: panel script 0x12A zero-seeded, m_bActive planted, embedded
list at +4 planted with 0/1/2 controls (nodes {pNext@0,pPrev@4,data@8},
head@+8 tail@+0xC count@+0x10); each control a 0x40 script behind a
fake CUIControlBase vtable (slot order frozen in CUIControlBase.h,
verified identical to the exe: +0x08 IsOverPixel, +0x20 OnLButtonDblClk);
the point in a ref arg block both sides address identically.

IsOverPixel / OnLButtonDblClk are vstubs whose rets come from the set,
so any set that crosses a guard / bounds / IsOverPixel / handler-ret
boundary flips the whole call sequence.  The walk-both set pins the
tail-first iteration order through the call-list order itself.

Not compared: stack addresses of the local pt copy (masked None lane).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::OnLButtonDblClk(const CPoint&)',
    'short': 'CUIPanel::OnLButtonDblClk: active guard + tail walk + dispatch',
    'exe': 0x4D2E60,
    'ours': ('map', '?OnLButtonDblClk@CUIPanel@@QAEHABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u8',
}

# Fake CUIControlBase vtable vstubs (slot order frozen in
# CUIControlBase.h; NORMV 0x61000200 = the c4d2cc0 stub-page family).
SETA = 0x61000210
ISOV = 0x61000214
MMV = 0x61000218
LBV = 0x6100021C
DCV = 0x61000220
RBV = 0x61000224

# Planted panel geometry: origin (10,20), size (100,60).  Bounds are
# INCLUSIVE both ends: rel = pt - origin must be in [0, size].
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
    nctl = inp.get('nctl', 2)
    isover = inp.get('isover', 1)
    ctlret = inp.get('ctlret', 0)

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        cp = our_offsets(pdb, 'CUIPanel')
        p_mgr = cp['m_pManager'][0]
        p_act = cp['m_bActive'][0]
    else:
        p_mgr, p_act = 0, 0xF4

    # Zero seed: no 0xAAAAAAAA ever dereferenced; plant every field the
    # body reads.
    m.set_this(0, b'\x00' * CASE['this_size'])
    m.uc.mem_write(panel + p_mgr, struct.pack('<I', manager))
    m.uc.mem_write(panel + p_act, struct.pack('<I', act))

    # Embedded compat CTypedPtrList at +4: 7-dword layout
    # (vptr,head,tail,count,free,blocks,stride); nodes {next,prev,data}.
    nctl_list = {0: (0, 0), 1: (n1, n1), 2: (n1, n2)}[nctl]
    m.uc.mem_write(panel + 8, struct.pack('<I', nctl_list[0]))
    m.uc.mem_write(panel + 0xC, struct.pack('<I', nctl_list[1]))
    m.uc.mem_write(panel + 0x10, struct.pack('<I', nctl))
    m.uc.mem_write(n1, struct.pack('<III', n2 if nctl == 2 else 0, 0, ctl1))
    m.uc.mem_write(n2, struct.pack('<III', 0, n1, ctl2))

    # Controls behind a fake CUIControlBase vtable (slot order frozen in
    # CUIControlBase.h and verified identical to the exe).
    for ctl in (ctl1, ctl2):
        m.uc.mem_write(ctl, struct.pack('<I', cvt))
    for off, val in ((0x04, SETA), (0x08, ISOV), (0x14, MMV),
                     (0x18, LBV), (0x20, DCV), (0x24, RBV)):
        m.uc.mem_write(cvt + off, struct.pack('<I', val))
    m.uc.mem_write(pt, struct.pack('<ii', px, py))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CUIControlBase::IsOverPixel', 'kind': 'code',
                'addr': ISOV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                # &localPt is a stack address - differs across frames.
                'arg_masks': [0xFFFFFFFF, None],
                'default': {'ret': isover}})
    m.add_stub({'name': 'CUIControlBase::OnLButtonDblClk', 'kind': 'code',
                'addr': DCV, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': ctlret}})
    return m


SETS = {
    # Inactive panel: straight exit, no calls.
    'inactive':        dict(act=0),
    # Empty list: active, no walk, 0.
    'empty':           dict(nctl=0),
    # Active, two controls, point outside the panel bounds: the inline
    # bounds check rejects before any virtual call (INCLUSIVE corners).
    'miss':            dict(px=500, py=500),
    # Boundary polarity: exactly the bottom-right corner is IN.
    'edge-in':         dict(px=ORG[0] + SZ[0], py=ORG[1] + SZ[1],
                            ctlret=1),
    # One past the corner is OUT even with a handler that would hit.
    'edge-out':        dict(px=ORG[0] + SZ[0] + 1, py=ORG[1] + SZ[1] + 1),
    # IsOverPixel false on both controls: 2 ISOV calls, handler never
    # runs, return 0.
    'isover-false':    dict(isover=0),
    # First control (tail) both over AND handler-true: return 1 after
    # exactly one ISOV + one LB call - the dispatch flip.
    'hit-first':       dict(ctlret=1),
    # Handler false: walk continues tail -> head, two full call pairs,
    # return 0 - walk order pinned by call-list order.
    'walk-both':       dict(),
    # Single control hit.
    'single-hit':      dict(nctl=1, ctlret=1),
}
