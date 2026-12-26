"""0x4D3810 CUIPanel::InvalidateRect(const CRect*) - differential emu case.

Exe shape (objdump 0x4D3810-0x4D3964, SEH prologue elided):
  guard: [this+0xF4] (m_bActive) || [this+0x10A] (m_bInactiveRender)
  pRect != NULL: temp = CRect(m_ptOrigin(+0x24/+0x28), m_size(+0x34/+0x38));
    IntersectRect(&r, pRect, &temp) IAT 0x8474D0;
    IsRectEmpty(&r) IAT 0x8474C0 -> nonzero: return
  [this+0xF2] WORD (m_nRenderCount) == 0: SetRect(&m_rDirty,0,0,0,0) IAT 0x8474CC
  CSingleLock(&m_pManager->field_56, FALSE) ctor 0x7E6CBB; Lock(-1) 0x7E6CE2;
    m_nRenderCount = BYTE [0x8AB948] (CUIManager::RENDER_COUNT); Unlock 0x7E6CF7
  pRect != NULL: OffsetRect(&r, -origin.x, -origin.y) IAT 0x8474C8;
    UnionRect(&m_rDirty, &m_rDirty, &r) IAT 0x847508
  pRect == NULL: m_rDirty = (0, 0, m_size.cx, m_size.cy) direct stores
  m_pManager != NULL: m_pWarp->NormalizePanelRect(m_nID, m_rDirty)
    vcall [vt+0x10] (slot frozen in CWarp.h, both images)

Ours (src/CUIPanel.cpp:469) is the same shape; the divergence is WHERE the
rect math lives: the exe calls five user32 IAT slots, ours compiles
CRect::IntersectRect / CRect::UnionRect as real out-of-line map functions
whose bodies inline the compat arithmetic (ILTs 0x41d2b9 -> 0x496c90,
0x401d52 -> 0x778d30) and inlines IsRectEmpty / OffsetRect / SetRect
entirely (cmp chains at 0x8167b8/0x8167c4, stores at 0x816844+).  So all
five exe IAT stubs are exe-ONLY with inline_ok: the call entries drop from
the compared stream while the stub actions still recompute the real rect
state ('intersect' per call, added for c793820; 'offset_rect' /
'union_rect' added here beside it) so the feed-forward into the final
m_rDirty stays a compared write lane.  IsRectEmpty writes nothing; its
per-set ret is COMPUTED from the planted geometry (the same inputs ours'
inline cmp chains see), so the isect-empty set exercises the TRUE ret=1
exit rather than a knob.

CSingleLock: fake CCriticalSection vtables planted at m_pManager+0x56 per
side (exe Lock/Unlock slots +0xC/+0x14, ours compat +4/+8) pointing at
shared LOCKV/UNLOCKV vstubs; the exe CSingleLock wrappers run NATIVE
unwatched, so each side records exactly one Lock and one Unlock vcall
(c405e00 precedent).  RENDER_COUNT is a runtime static BYTE on both sides
(exe 0x8AB948, ours via the map) planted with the same value; the WORD
store to m_nRenderCount is the compared lane.

'void': only the this-write lanes (m_nRenderCount, m_rDirty), stub args
and call sequence are compared.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUIPanel::InvalidateRect(const CRect*)',
    'short': 'CUIPanel::InvalidateRect: dirty-rect clip lane',
    'exe': 0x4D3810,
    'ours': ('map', '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {
        # exe user32 IAT slots (thunk table, read by call [...])
        'isrectempty_orig': 0x8474C0,
        'offsetrect_orig': 0x8474C8,
        'setrect_orig': 0x8474CC,
        'intersectrect_orig': 0x8474D0,
        'unionrect_orig': 0x847508,
        # CUIManager::RENDER_COUNT static BYTE
        'rc_global': 0x8AB948,
        'rc_ours': ('map', '?RENDER_COUNT@CUIManager@@2EA'),
    },
    'returns': 'void',
}

# vstub page (fresh offsets, past c4d3980's 0x210 block)
NV = 0x61000240       # CWarp::NormalizePanelRect
LOCKV = 0x61000260    # CCriticalSection::Lock (shared vstub)
UNLOCKV = 0x61000280  # CCriticalSection::Unlock (shared vstub)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    panel = blk_alloc(CASE['this_size'])
    mgr = blk_alloc(0x80)
    warp = blk_alloc(0x40)
    wvt = blk_alloc(0x20)
    critvt = blk_alloc(0x20)
    rclip = blk_alloc(16)

    act = inp.get('act', 1)
    inact = inp.get('inact', 0)
    rc = inp.get('rc', 0)          # m_nRenderCount WORD on entry
    rcbyte = inp.get('rcbyte', 3)  # RENDER_COUNT global both sides
    origin = inp.get('origin', (10, 20))
    size = inp.get('size', (300, 200))
    clip = inp.get('clip', (20, 10, 200, 150))
    dirty = inp.get('dirty', (5, 5, 50, 40))
    nullrect = inp.get('nullrect', False)
    nid = inp.get('nid', 7)

    if nullrect:
        # push a 0 cell: 'val' pushes the cell content -> pRect = NULL
        z4 = blk_alloc(4)
        argblocks = [('prect', z4, 4, 'val')]
    else:
        argblocks = [('prect', rclip, 16, 'ref')]

    m = Machine(side, pe, addrs[side], 'thiscall', panel, CASE['this_size'],
                argblocks)

    if side == 'ours':
        from layout import our_offsets
        pdb = Path(pe.path).with_suffix('.pdb')
        cp = our_offsets(pdb, 'CUIPanel')
        offs = {k: cp[k][0] for k in ('m_pManager', 'm_nID', 'm_ptOrigin',
                                      'm_size', 'm_nRenderCount',
                                      'm_bActive', 'm_rDirty',
                                      'm_bInactiveRender')}
    else:
        offs = {'m_pManager': 0x0, 'm_nID': 0x20, 'm_ptOrigin': 0x24,
                'm_size': 0x34, 'm_nRenderCount': 0xF2, 'm_bActive': 0xF4,
                'm_rDirty': 0xF8, 'm_bInactiveRender': 0x10A}
    assert offs == {'m_pManager': 0x0, 'm_nID': 0x20, 'm_ptOrigin': 0x24,
                    'm_size': 0x34, 'm_nRenderCount': 0xF2,
                    'm_bActive': 0xF4, 'm_rDirty': 0xF8,
                    'm_bInactiveRender': 0x10A}, offs

    m.set_this(0, b'\x00' * CASE['this_size'])
    m.uc.mem_write(panel + offs['m_pManager'], struct.pack('<I', mgr))
    m.uc.mem_write(panel + offs['m_nID'], struct.pack('<I', nid))
    m.uc.mem_write(panel + offs['m_ptOrigin'], struct.pack('<2i', *origin))
    m.uc.mem_write(panel + offs['m_size'], struct.pack('<2i', *size))
    m.uc.mem_write(panel + offs['m_nRenderCount'], struct.pack('<H', rc))
    m.uc.mem_write(panel + offs['m_bActive'], struct.pack('<I', act))
    m.uc.mem_write(panel + offs['m_rDirty'], struct.pack('<4i', *dirty))
    m.uc.mem_write(panel + offs['m_bInactiveRender'], struct.pack('<I', inact))

    # manager: m_pWarp at +0x10, embedded CCriticalSection at +0x56
    m.uc.mem_write(mgr + 0x10, struct.pack('<I', warp))
    m.uc.mem_write(warp, struct.pack('<I', wvt))
    m.uc.mem_write(wvt + 0x10, struct.pack('<I', NV))
    if side == 'orig':
        m.uc.mem_write(mgr + 0x56, struct.pack('<I', critvt))
        m.uc.mem_write(critvt + 0x0C, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt + 0x14, struct.pack('<I', UNLOCKV))
        m.uc.mem_write(addrs['rc_global'], bytes([rcbyte]))
    else:
        m.uc.mem_write(mgr + 0x56, struct.pack('<I', critvt))
        m.uc.mem_write(critvt + 0x04, struct.pack('<I', LOCKV))
        m.uc.mem_write(critvt + 0x08, struct.pack('<I', UNLOCKV))
        m.uc.mem_write(addrs['rc_ours'], bytes([rcbyte]))

    if nullrect:
        m.uc.mem_write(z4, b'\x00' * 4)
    else:
        m.uc.mem_write(rclip, struct.pack('<4i', *clip))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # exe-only IAT stubs: ours inlines the rect math (out-of-line CRect
    # methods with inlined bodies, or bare inline stores), so inline_ok
    # drops the call entries; the actions still recompute the real state.
    if side == 'orig':
        pr = max(clip[0], origin[0])
        pt = max(clip[1], origin[1])
        pl = min(clip[2], origin[0] + size[0])
        pb = min(clip[3], origin[1] + size[1])
        iempty = int(pr >= pl or pt >= pb)
        m.add_stub({'name': 'IntersectRect', 'kind': 'iat',
                    'addr': addrs['intersectrect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                    'action': 'intersect', 'inline_ok': True})
        m.add_stub({'name': 'IsRectEmpty', 'kind': 'iat',
                    'addr': addrs['isrectempty_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4,
                    'arg_masks': [0xFFFFFFFF],
                    # ret COMPUTED from the planted geometry -- the same
                    # inputs ours' inline cmp chains see (no knob)
                    'default': {'ret': iempty},
                    'inline_ok': True})
        m.add_stub({'name': 'SetRect', 'kind': 'iat',
                    'addr': addrs['setrect_orig'], 'conv': 'cdecl',
                    'nargs': 5, 'pop': 20,
                    'action': 'write_args', 'inline_ok': True})
        m.add_stub({'name': 'OffsetRect', 'kind': 'iat',
                    'addr': addrs['offsetrect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                    'action': 'offset_rect', 'inline_ok': True})
        m.add_stub({'name': 'UnionRect', 'kind': 'iat',
                    'addr': addrs['unionrect_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF],
                    'action': 'union_rect', 'inline_ok': True})

    # compared calls: the CSingleLock vcalls (both sides) and the warp
    # NormalizePanelRect vcall (both sides, slot +0x10).
    m.add_stub({'name': 'CWarp::NormalizePanelRect', 'kind': 'code',
                'addr': NV, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0xFFFFFFFF, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 1}})
    return m


SETS = {
    # Both render guards off: straight exit, planted state untouched.
    'off':          dict(act=0, inact=0),
    # Inactive-render path proceeds with pRect == NULL.
    'null-rc0':     dict(act=0, inact=1, nullrect=True),
    # Active + NULL rect: SetRect(0,0,0,0) then the full-panel store.
    'null-active':  dict(act=1, nullrect=True),
    # Full clip lane: intersect (20,20,200,150), offset (-10,-20),
    # union with the pre-existing dirty rect -> (5,0,190,130).
    'isect':        dict(),
    # Disjoint clip: true IsRectEmpty ret=1 exit before SetRect; the
    # planted dirty rect must survive untouched.
    'isect-empty':  dict(clip=(1000, 1000, 1100, 1100)),
    # Nonzero render count skips the SetRect(0,0,0,0) reset (real-input
    # call-list flip vs null-active) but the RENDER_COUNT store still lands.
    'rc2-null':     dict(act=1, nullrect=True, rc=2, dirty=(5, 5, 50, 40)),
}
