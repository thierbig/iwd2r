"""0x4D46F0 CUIManager::ShiftPanels(const CPoint& pt) -- add a scroll
delta to every panel's origin, sourcing each panel's base origin.

Exe listing (0x4D46F0, 24 instrs, end 0x4d4724): `mov ecx,[ecx+0xb2] /
test / je 0x4d4724` -- m_lPanels head (0xAE + CPtrList head@4),
GetHeadPosition INLINED, empty list -> bare ret 4.  Walk loop 0x4d4701
over MFC CPtrList nodes {pNext@0, pPrev@4, data@8}: per iteration
`esi=[ebx]` pt.x, `edi=[ebx+4]` pt.y (re-read each pass), `eax=node+8`
panel, then `[panel+0x24] = [panel+0x2c] + pt.x` and `[panel+0x28] =
[panel+0x30] + pt.y` -- m_ptOrigin = m_ptBaseOrigin + pt (CUIPanel.h:
0024 m_ptOrigin, 002C m_ptBaseOrigin).  OVERWRITE, not += : the old
origin value is never read.  Loop cursor is `mov ecx,[ecx]` at node+0,
tested before the stores (stores still execute on the last iteration).
NO callee calls anywhere -- the whole row is a data walk.

Ours (src/CUIManager.cpp:464) shapes identically: GetHeadPosition/
GetNext through the instantiated compat CTypedPtrList (runs REAL on the
planted nodes) and `pPanel->m_ptOrigin = pPanel->m_ptBaseOrigin + pt`.
NO stubs at all -- the row is the free tripwire shape (any surprise call
would show as a callee mismatch).  Manager offsets resolve live from the
build PDB ours-side (m_lPanels); panel origin/base-origin offsets
resolve live ours-side (m_ptOrigin, m_ptBaseOrigin) vs frozen exe
literals 0x24/0x2c.  The CPoint& arg is pushed as a pointer to an 8-byte
blob written after Machine exists (_build prezeroes arg blocks).  No
callee return exists to flip, so the sensitivity proof is the data
matrix: distinct pt values and panel counts drive per-panel writes that
must match across sides, the empty-list set proves the walk is gated on
the head, and the stale-origin set proves the store is an overwrite.

Sets cover pass at two panels, empty list, negative/zero shifts, five
panels, and a stale origin that must be replaced (not accumulated).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIManager::ShiftPanels',
    'short': 'CUIManager::ShiftPanels',
    'exe': 0x4D46F0,
    'ours': '?ShiftPanels@CUIManager@@QAEXABVCPoint@@@Z',
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO

    panels = inp['panels']          # list of (base_x, base_y, stale_x, stale_y)
    this = blk_alloc(CASE['this_size'])
    pt = blk_alloc(8)
    nodes = [blk_alloc(12) for _ in panels]
    pblobs = [blk_alloc(0x40) for _ in panels]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', pt, 8, 'ref')])
    # CPoint blob (x, y) -- written after Machine exists because _build
    # prezeroes every arg block.
    m.uc.mem_write(pt, struct.pack('<2i', inp['dx'], inp['dy']))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        head_off = layout.our_offsets(pdb, 'CUIManager')['m_lPanels'][0] + 4
        pnl = layout.our_offsets(pdb, 'CUIPanel')
        org_off = pnl['m_ptOrigin'][0]
        base_off = pnl['m_ptBaseOrigin'][0]
    else:
        head_off = 0xB2
        org_off, base_off = 0x24, 0x2C

    chain = nodes + [0]
    for i, (node, blob) in enumerate(zip(nodes, pblobs)):
        bx, by, sx, sy = panels[i]
        m.uc.mem_write(blob + base_off, struct.pack('<2i', bx, by))
        m.uc.mem_write(blob + org_off, struct.pack('<2i', sx, sy))
        m.uc.mem_write(node, struct.pack('<III', chain[i + 1], 0, blob))
    head = nodes[0] if panels else 0
    m.uc.mem_write(this + head_off, struct.pack('<I', head))
    return m


SETS = {
    # pass at two panels: origin = base + pt for both
    'pass-two-panels': dict(dx=3, dy=4,
                            panels=[(10, 20, 0, 0), (100, 200, 7, 8)]),
    # empty list: head null, bare ret -- free tripwire (no calls anywhere)
    'empty-list': dict(dx=3, dy=4, panels=[]),
    # negative scroll delta
    'negative-shift': dict(dx=-5, dy=-9, panels=[(10, 20, 0, 0)]),
    # zero delta: origins must equal the base origins exactly
    'zero-shift': dict(dx=0, dy=0, panels=[(11, 22, 33, 44)]),
    # walk order and count stress at five panels
    'five-panels': dict(dx=1, dy=2,
                        panels=[(1, 1, 0, 0), (2, 2, 0, 0), (3, 3, 0, 0),
                                (4, 4, 0, 0), (5, 5, 0, 0)]),
    # stale origins must be REPLACED (overwrite, not += accumulation)
    'stale-origin-overwrite': dict(dx=10, dy=10,
                                   panels=[(7, 8, 500, 600)]),
}
