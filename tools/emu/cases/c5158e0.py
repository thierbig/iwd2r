"""0x5158E0 CMessageToggleInterface::Run -- auto hide/unhide the world
screen interface.

The exe Run (docs/evidence/5158E0.md): reads m_bHide [this+0xC]; hide
arm -- vcall [sw_vtbl+0xCC] = CUIManager::GetManager (receiver = sw =
[g_pBaldurChitin+0x1C88]) and if mgr->m_bHidden [mgr+0] == 0, calls
CScreenWorld::HideInterface (0x6926A0) then ++m_nAutoUnhideInterface
[sw+0x11CC]; unhide arm (m_bHide == 0) -- if 0 < m_nAutoUnhideInterface,
calls CScreenWorld::UnhideInterface (0x692850) then --m_nAutoUnhideInterface.

ours matches shape-for-shape; the fixture resolves the seams per image
(exe frozen constants / ours live PDB reads): sw pointer planted at
chitin+m_pEngineWorld (exe 0x1C88) so ours' real out-of-line
CBaldurChitin::GetScreenWorld accessor returns it, GetManager rides a
synthetic vtable (slot 0xCC -> shared STUB_PAGE vstub returning the
mgr blob -- c5088a0 precedent), m_bHidden at CUIManager+0.

Fixture: sw is body-WRITTEN (the ++/-- counter at +0x11CC), so it
lives on the preseeded heap and its counter store joins the compared
heap-diff stream; mgr/vtbl/chitin are read-only blk scratch.
HideInterface/UnhideInterface are stubbed (void, thiscall, no stack
args) with the WRONG-callee = RED property: hide sets record only the
HideInterface stub.
"""
import struct

CASE = {
    'name': 'CMessageToggleInterface::Run',
    'short': 'CMessageToggleInterface::Run',
    'exe': 0x5158E0,
    'ours': 'CMessageToggleInterface::Run',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,        # 0xC CMessage head + BOOLEAN m_bHide
    'members': (),
    'extra': {
        'hide_orig': 0x6926A0,
        'hide_ours': ('map', '?HideInterface@CScreenWorld@@QAEXXZ'),
        'unhide_orig': 0x692850,
        'unhide_ours': ('map', '?UnhideInterface@CScreenWorld@@QAEXXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['hide-visible', 'hide-hidden', 'unhide-pending',
             'unhide-zero', 'unhide-boundary'],
}

GOT_MGRSTUB = 0x20          # STUB_PAGE slot for the GetManager vstub
VTBL_MGR = 0xCC             # CBaldurEngine::GetManager vtable slot


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    mgr = blk_alloc(0x20)
    chitin = blk_alloc(0x2000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams (exe frozen; ours live from the PDB so a
    # main layout change can not rot the fixture).
    EXE_SW_IN_CHITIN = 0x1C88   # CBaldurChitin m_pEngineWorld
    EXE_AUTOHIDE = 0x11CC       # CScreenWorld m_nAutoUnhideInterface
    EXE_HIDDEN = 0x0            # CUIManager m_bHidden
    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        sw_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                        ['m_pEngineWorld'][0])
        autohide_off = (layout.our_offsets(pdb, 'CScreenWorld')
                        ['m_nAutoUnhideInterface'][0])
        hidden_off = layout.our_offsets(pdb, 'CUIManager')['m_bHidden'][0]
    else:
        sw_in_chitin, autohide_off, hidden_off = (EXE_SW_IN_CHITIN,
                                                  EXE_AUTOHIDE, EXE_HIDDEN)

    # this: vt dummy, m_bHide +0xC (header comment offset both images).
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + 0xC, struct.pack('<B', inp['hide']))

    # mgr blob (read-only): m_bHidden.
    m.uc.mem_write(mgr + hidden_off, struct.pack('<I', inp['hidden']))

    # Synthetic CScreenWorld vtable: only the GetManager slot is live;
    # any other vcall would jump to 0 and abort loudly.
    vt = bytearray(0x100)
    vt[VTBL_MGR:VTBL_MGR + 4] = struct.pack('<I', STUB_PAGE + GOT_MGRSTUB)

    # sw is body-WRITTEN (counter ++/-- at +0x11CC): preseeded heap so
    # the counter store joins the compared heap-diff stream.
    sw = m.preseed_heap(0x1200, b'', 0)
    vtbl = m.preseed_heap(0x100, bytes(vt), 0)
    m.uc.mem_write(sw + 0x0, struct.pack('<I', vtbl))
    m.uc.mem_write(sw + autohide_off, struct.pack('<I', inp['auto']))

    # Chitin seam: sw pointer where GetScreenWorld reads it.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + sw_in_chitin, struct.pack('<I', sw))

    # CUIManager::GetManager vstub: returns the mgr blob.
    got = STUB_PAGE + GOT_MGRSTUB
    m.add_stub({'name': 'CBaldurEngine::GetManager', 'kind': 'code',
                'addr': got, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': mgr}})

    m.add_stub({'name': 'CScreenWorld::HideInterface', 'kind': 'code',
                'addr': addrs['hide_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenWorld::UnhideInterface', 'kind': 'code',
                'addr': addrs['unhide_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    return m


W = dict(hide=1, hidden=0, auto=0)

SETS = {
    # Hide arm, interface visible: GetManager vcall, HideInterface,
    # counter 0 -> 1.
    'hide-visible': dict(W),
    # Hide arm, already hidden: GetManager vcall happens, no call, no
    # counter change.
    'hide-hidden': dict(W, hidden=1),
    # Unhide arm with pending count 2: UnhideInterface, counter 2 -> 1.
    'unhide-pending': dict(W, hide=0, hidden=1, auto=2),
    # Unhide arm with count 0: nothing at all (no vcall either).
    'unhide-zero': dict(W, hide=0),
    # Unhide boundary: counter 1 -> 0.
    'unhide-boundary': dict(W, hide=0, auto=1),
}
