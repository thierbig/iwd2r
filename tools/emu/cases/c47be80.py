"""Differential emu case for CGameAreaNotes::Invalidate (exe 0x47BE80,
ours CGameAreaNotes.cpp Invalidate).

Mark every note control dirty on the panel-2 map:

    exe 0x47BE80:  push ebx / push esi / mov esi,ecx
    count gate     mov eax,[esi+0x2C] / test / jle 0x47BF09   ; IsEmpty
    engine chain   mov ecx,[0x8CF6DC]     ; g_pBaldurChitin
                   mov ecx,[ecx+0x1C74]   ; m_pEngineMap
                   mov edx,[ecx]          ; vtable
                   push 2                 ; arg push-through for GetPanel
                   call [edx+0xCC]        ; CUIManager* GetManager()
                   mov ecx,eax
                   call 0x4D4000          ; CUIManager::GetPanel(2)
                   test ebx,ebx -> UtilAssert(1406, ...) 0x780C00
    note walk      mov esi,[esi+0x24]     ; m_areaNoteList.m_pNodeHead
    0x47BECD:      mov edi,[esi+8]        ; node->value (CAreaUserNote*)
                   push dword [edi+0xC]   ; m_id
                   mov ecx,ebx
                   call 0x4D2CA0          ; CUIPanel::GetControl(m_id)
                   test eax,eax -> UtilAssert(1417, ...)
                   mov edi,[eax]          ; control vtable
                   mov ecx,eax
                   call [edi+0x50]        ; InvalidateRect()
                   mov esi,[esi]          ; advance node
                   test esi,esi / jne 0x47BECD
                   pop esi / ret          ; 0x47BF0B

Fixture: the interesting callees run REAL on both sides --
exe CUIManager::GetPanel 0x4D4000 (m_bInitialized [+4] gate, m_lPanels
[+0xAE] node walk vs panel m_nID [+0x20], ret 4) and CUIPanel::GetControl
0x4D2CA0 (m_lControls at panel+4, walk vs control m_nID [+0xA], ret 4)
against ours' compiled GetPanel/GetControl twins on planted blobs whose
offsets come from ours' PDB and match the exe literals field for field.
Only the plumbing is stubbed per side: CBaldurEngine::GetManager (rets
the fake manager; pop 0 is REQUIRED -- the exe hoists `push 2` before
the vcall so GetPanel reads its arg from [esp+4] after the stub
returns) and CUIControlBase::InvalidateRect (rets 0; the fake control
vtable page is filled entirely with the stub key so ours' compiled slot
position need not be pinned).  Both dispatches go through fully-filled
fake vtable pages, so no slot offset is asserted.  The two UTIL_ASSERT
arms (c4808a0 shape) are noreturn stub pairs -- termination with the
same name and masked args compares EQUAL between sides; all four args
are masked since ours' __LINE__/file pointers differ by construction.

Planted state per side: chitin seam (exe global 0x8CF6DC, ours
?g_pBaldurChitin@@3PAVCBaldurChitin@@A per c427b20) -> engine object
(vptr -> filled GetManager page) -> m_pEngineMap seam
(exe +0x1C74, ours PDB); CGameAreaNotes this 0x40 with
m_areaNoteList.m_pNodeHead (+0x24) and .m_nCount (+0x2C) and note
blobs 0x34 with m_id (+0xC) exactly per c47bb40; CUIManager blob with
m_bInitialized (+4, DWORD) and m_lPanels head (+0xAE+4 = +0xB2) +
one panel node {+0 next,+4 prev,+8 value} + count (+0xAE+0xC);
CUIPanel blob with m_lControls head (+4+4 = +8) + control nodes +
count and m_nID (+0x20); control blobs 0x40 with vptr -> filled
InvalidateRect page and m_nID (+0xA).

Sets: empty note list (count gate, clean ret), uninitialized manager
(mgr_on 0 -> GetPanel NULL -> assert 1406), panels list empty (head 0
-> assert 1406), panel id miss (only panel 5 in list -> assert 1406),
control miss (GetControl NULL -> assert 1417), single hit, three notes
vs controls listed in opposite order (order-independence), and a
mid-list miss (two clean InvalidateRects then assert 1417 on the
middle note).  Undriven, by design: negative m_nCount (exe gates with
signed jle, ours with IsEmpty ==0 -- differs only for count<0, which
real CPtrList ops cannot produce) and corrupt-list NULL values.

Precedents: c47bb40 (CGameAreaNotes list planting + PDB seams),
c427b20 (chitin seam + filled engine-vtable page + inline_ok stubs),
c47bad0 (UtilAssert noreturn pair + Machine arg_blocks []),
c4808a0 (UtilAssert termination-compare set).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAreaNotes::Invalidate',
    'short': 'CGameAreaNotes::Invalidate',
    'exe': 0x47BE80,
    'ours': ('map', '?Invalidate@CGameAreaNotes@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # Stub interception keys only -- the bytes are never executed.
        'gm_orig': 0x47BF0C,  # exe nop pad right after the body
        'gm_ours': ('map', '?GetManager@CBaldurEngine@@UAEPAVCUIManager@@XZ'),
        'ir_orig': 0x47BF0D,  # exe nop pad
        'ir_ours': ('map',
                    '?InvalidateRect@CUIControlButtonMapAreaMap@@UAEXXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}

SETS = {
    # 'notes': note m_id values, 'ctls': control m_nID values,
    # 'panel_id': the one planted panel's id (None = panels list empty),
    # 'mgr_on': CUIManager::m_bInitialized.
    'empty-list':   {'notes': [], 'ctls': [], 'panel_id': 2, 'mgr_on': 1},
    'uninit':       {'notes': [7], 'ctls': [7], 'panel_id': 2, 'mgr_on': 0},
    'panels-empty': {'notes': [7], 'ctls': [7], 'panel_id': None,
                     'mgr_on': 1},
    'panel-miss':   {'notes': [7], 'ctls': [7], 'panel_id': 5, 'mgr_on': 1},
    'ctrl-null':    {'notes': [7], 'ctls': [], 'panel_id': 2, 'mgr_on': 1},
    'hit1':         {'notes': [7], 'ctls': [7], 'panel_id': 2, 'mgr_on': 1},
    'hit3-rev':     {'notes': [12, 5, 8], 'ctls': [8, 5, 12],
                     'panel_id': 2, 'mgr_on': 1},
    'miss-mid':     {'notes': [21, 99, 22], 'ctls': [21, 22],
                     'panel_id': 2, 'mgr_on': 1},
}

# exe CGameAreaNotes (listing): m_areaNoteList at +0x20 -> head +0x24,
# count +0x2C; CAreaUserNote::m_id +0xC; CBaldurChitin::m_pEngineMap
# +0x1C74; g_pBaldurChitin 0x8CF6DC.  exe CUIManager: m_bInitialized
# +0x4, m_lPanels at +0xAE -> head +0xB2; CUIPanel: m_lControls at
# +0x4 -> head +0x8, m_nID +0x20; CUIControlBase::m_nID +0xA; engine
# vtable GetManager slot +0xCC.  Ours resolves all of these live from
# the build PDB (values verified equal to the exe literals).
EXE_ENG = 0x1C74
EXE_HEAD = 0x24
EXE_COUNT = 0x2C
EXE_ID = 0xC
EXE_BOOL = 0x4
EXE_LPANELS = 0xAE
EXE_LCTRLS = 0x4
EXE_PANEL_ID = 0x20
EXE_CTRL_ID = 0xA


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    notes = inp['notes']
    ctls = inp['ctls']

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x40)
    eng = blk_alloc(0x40)
    vteng = blk_alloc(0x200)
    mgr = blk_alloc(0xC8)
    pnl = blk_alloc(0x40)
    vtctl = blk_alloc(0x200)
    nnodes = [blk_alloc(12) for _ in notes]
    cnodes = [blk_alloc(12) for _ in ctls]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Per-image layout seams: exe frozen (listing), ours live from the
    # build PDB (c47bb40 precedent).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oc = layout.our_offsets(pdb, 'CGameAreaNotes')
        eng_off = layout.our_offsets(pdb,
                                     'CBaldurChitin')['m_pEngineMap'][0]
        head = oc['m_areaNoteList'][0] + 4
        count = oc['m_areaNoteList'][0] + 0xC
        id_off = layout.our_offsets(pdb, 'CAreaUserNote')['m_id'][0]
        mc = layout.our_offsets(pdb, 'CUIManager')
        bool_off = mc['m_bInitialized'][0]
        lpanels = mc['m_lPanels'][0]
        pc = layout.our_offsets(pdb, 'CUIPanel')
        lctrls = pc['m_lControls'][0]
        panel_id = pc['m_nID'][0]
        ctrl_id = layout.our_offsets(pdb, 'CUIControlBase')['m_nID'][0]
    else:
        eng_off, head, count, id_off = EXE_ENG, EXE_HEAD, EXE_COUNT, EXE_ID
        bool_off, lpanels = EXE_BOOL, EXE_LPANELS
        lctrls, panel_id, ctrl_id = EXE_LCTRLS, EXE_PANEL_ID, EXE_CTRL_ID

    # Note payloads: zeroed 0x34-byte CAreaUserNote blobs, m_id planted
    # (c47bb40).  Nodes {+0 pNext, +4 pPrev, +8 value} with backlinks.
    nvals = [m.preseed_heap(0x34, b'\x00' * 0x33, 0) for _ in notes]
    nchain = nnodes + [0]
    for i, node in enumerate(nnodes):
        prev = nnodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', nchain[i + 1], prev,
                                         nvals[i] & 0xFFFFFFFF))
        m.uc.mem_write(nvals[i] + id_off, struct.pack('<I', notes[i]))
    m.uc.mem_write(this + head, struct.pack('<I', nnodes[0] if nnodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', len(notes)))

    # CUIManager: m_bInitialized DWORD + panels list (head at lpanels+4,
    # count at lpanels+0xC) with one panel node, or an empty list when
    # the set asks for no panel at all.
    m.uc.mem_write(mgr + bool_off, struct.pack('<I', inp['mgr_on']))
    if inp['panel_id'] is not None:
        pnode = blk_alloc(12)
        m.uc.mem_write(pnode, struct.pack('<III', 0, 0, pnl))
        m.uc.mem_write(mgr + lpanels + 4, struct.pack('<I', pnode))
        m.uc.mem_write(mgr + lpanels + 0xC, struct.pack('<I', 1))
        m.uc.mem_write(pnl + panel_id, struct.pack('<I', inp['panel_id']))

    # CUIPanel: controls list head at lctrls+4, count at lctrls+0xC;
    # each control blob carries its vptr (filled InvalidateRect page)
    # and m_nID.
    cvals = [blk_alloc(0x40) for _ in ctls]
    cchain = cnodes + [0]
    for i, node in enumerate(cnodes):
        prev = cnodes[i - 1] if i else 0
        m.uc.mem_write(node, struct.pack('<III', cchain[i + 1], prev,
                                         cvals[i] & 0xFFFFFFFF))
    if cnodes:
        m.uc.mem_write(pnl + lctrls + 4, struct.pack('<I', cnodes[0]))
        m.uc.mem_write(pnl + lctrls + 0xC, struct.pack('<I', len(ctls)))
    for i, cv in enumerate(cvals):
        m.uc.mem_write(cv + ctrl_id, struct.pack('<I', ctls[i]))

    # Chitin seam -> engine -> engine-map seam; both dispatch pages are
    # filled with their stub key so no vtable slot is pinned.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + eng_off, struct.pack('<I', eng))
    m.uc.mem_write(eng, struct.pack('<I', vteng))
    for off in range(0, 0x200, 4):
        m.uc.mem_write(vteng + off, struct.pack('<I', addrs['gm_' + side]))
        m.uc.mem_write(vtctl + off, struct.pack('<I', addrs['ir_' + side]))
    for cv in cvals:
        m.uc.mem_write(cv, struct.pack('<I', vtctl))

    m.add_stub({'name': 'CBaldurEngine::GetManager', 'kind': 'code',
                'addr': addrs['gm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': mgr}})
    m.add_stub({'name': 'CUIControlBase::InvalidateRect', 'kind': 'code',
                'addr': addrs['ir_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})

    return m
