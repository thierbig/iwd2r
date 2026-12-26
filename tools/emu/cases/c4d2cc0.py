"""0x4D2CC0 CUIPanel::IsOver(const CPoint&) - differential emu case.

Exe shape (objdump 0x4D2CC0-0x4D2D18):
  sub esp,0x10; eax = ecx (this)
  CRect built on the stack from [this+0x24]/[this+0x28] (m_ptOrigin)
  and [this+0x34]/[this+0x38] (m_size.cx/cy): left/top = origin,
  right/bottom = origin + size (ctor inlined)
  manager chain: ecx = [this] (m_pManager) -> [ecx+0x10] (m_pWarp)
    -> edx = [ecx] (vtable); push &rect; push nID=[this+0x20];
    call [edx+0x10] NormalizePanelRect, thiscall, callee pops 8
  pt ref arg read at [esp+0x1c]: push [pt+4] (y); push [pt] (x);
    push &rect; call [0x8474F8] USER32 PtInRect IAT, stdcall pops 12
  pop edi/esi; add esp,0x10; ret 4

Ours (src/CUIPanel.cpp:189) is the same three-step shape; the exe's
inlined CRect ctor + PtInRect appear in ours as the compat
mfc_geometry CRect::PtInRect -> user32 dllimport (real IAT call both
sides, stubbed at each image's own slot, ret COMPUTED from the planted
rect bounds and pt so any set that crosses the boundary flips both).

Not compared: the rect bytes live on each side's own stack frame and
stack addresses are image-shaped, so the &rect lanes are masked; the
compared lanes are the NormalizePanelRect (nID) and PtInRect (pt.x /
pt.y) argument values, the stub sequence, and the returned BOOL.

Fixture: panel script 0x12A zero-seeded with every field the body
reads planted (origin (10,20), size (100,60) -> rect (10,20,110,80),
m_nID, m_pManager); manager script 0xCA with m_pWarp behind a fake
vtable (NormalizePanelRect slot +0x10, c4d3e70 shape); the point in a
ref arg block both sides address identically.

Windows PtInRect: left/top INCLUSIVE, right/bottom EXCLUSIVE - what
the stub computes; the boundary sets pin that both sides feed it the
same rect corners through the same call lanes.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::IsOver(const CPoint&)',
    'short': 'CUIPanel::IsOver: rect build + warp normalize + PtInRect',
    'exe': 0x4D2CC0,
    'ours': ('map', '?IsOver@CUIPanel@@QAEHABVCPoint@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {
        # exe IAT slot vs ours' user32 dllimport (c4cebe0 precedent).
        'ptinrect_orig': 0x8474F8,
        'ptinrect_ours': ('import', 'PtInRect'),
    },
    'returns': 'u8',
}

NORMV = 0x61000200  # CWarp::NormalizePanelRect vstub (vtable slot +0x10)

# Planted panel geometry: origin (10,20), size (100,60) -> right 110 /
# bottom 80.  Windows PtInRect: left/top INCLUSIVE, right/bottom
# EXCLUSIVE - what the stub computes.
RECT = (10, 20, 110, 80)


def _ptin_rect(px, py):
    l, t, r, b = RECT
    return 1 if (l <= px < r and t <= py < b) else 0


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    panel = blk_alloc(CASE['this_size'])
    manager = blk_alloc(0xCA)
    warp = blk_alloc(0x20)
    wvt = blk_alloc(0x40)
    pt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', panel, CASE['this_size'],
                [('pt', pt, 8, 'ref')])

    px = inp.get('px', 50)
    py = inp.get('py', 50)
    nid = inp.get('nid', 0x11)

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        cm = our_offsets(pdb, 'CUIManager')
        cp = our_offsets(pdb, 'CUIPanel')
        o_warp = cm['m_pWarp'][0]
        p_mgr = cp['m_pManager'][0]
        p_nid = cp['m_nID'][0]
        p_org = cp['m_ptOrigin'][0]
        p_sz = cp['m_size'][0]
    else:
        o_warp = 0x10
        p_mgr, p_nid, p_org, p_sz = 0, 0x20, 0x24, 0x34

    # Zero seed: no 0xAAAAAAAA ever dereferenced; plant every field the
    # body reads (manager, nID, origin, size) explicitly.
    m.set_this(0, b'\x00' * CASE['this_size'])
    m.uc.mem_write(manager + o_warp, struct.pack('<I', warp))
    m.uc.mem_write(panel + p_mgr, struct.pack('<I', manager))
    m.uc.mem_write(panel + p_nid, struct.pack('<I', nid))
    m.uc.mem_write(panel + p_org, struct.pack('<ii', RECT[0], RECT[1]))
    m.uc.mem_write(panel + p_sz,
                   struct.pack('<ii', RECT[2] - RECT[0], RECT[3] - RECT[1]))
    m.uc.mem_write(pt, struct.pack('<ii', px, py))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # CWarp behind a fake vtable; NormalizePanelRect at slot +0x10.
    m.uc.mem_write(warp, struct.pack('<I', wvt))
    m.uc.mem_write(wvt + 0x10, struct.pack('<I', NORMV))

    m.add_stub({'name': 'CWarp::NormalizePanelRect', 'kind': 'code',
                'addr': NORMV, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                # &r is a stack address - differs across frames.
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, None],
                'default': {'ret': 0}})
    # user32 PtInRect at each image's own IAT/import (c4cebe0); ret
    # computed from the same rect bounds/pt both sides branch on.
    m.add_stub({'name': 'USER32 PtInRect', 'kind': 'iat',
                'addr': addrs['ptinrect_' + side], 'conv': 'stdcall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'arg_masks': [None, 0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': _ptin_rect(px, py)}})
    return m


SETS = {
    # Center hit.
    'center':          dict(px=50, py=50),
    # Straight misses.
    'outside-x':       dict(px=200, py=50),
    'outside-y':       dict(px=50, py=200),
    'negative':        dict(px=-5, py=-5),
    # Boundary semantics: left/top inclusive, right/bottom exclusive.
    'edge-left-in':    dict(px=10, py=50),
    'edge-right-out':  dict(px=110, py=50),
    'edge-top-in':     dict(px=50, py=20),
    'edge-bottom-out': dict(px=50, py=80),
    # nID propagation through the NormalizePanelRect lane.
    'alt-id':          dict(nid=0x33),
}
