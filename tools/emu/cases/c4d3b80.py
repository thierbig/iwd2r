"""0x4D3B80 CUIManager::fInit(CWarp*, CResRef, int) -- UI resource load.

exe (0x4D3B80, thiscall ret 0x10 = CResRef by value (2 dwords) + pWarp +
bDoubleSize): guards on [this+4] (m_bInitialized) == 1 -> je early-out;
assigns m_cResRef ([this+8], 8 bytes) via CResRef::operator= (exe
0x78ac30 / ours sret-form ??4CResRef@@QAE?AV0@ABV0@@Z -- SHAPE absorbed:
both sides stubbed inline_ok with action store_this writing the two
param dwords through the receiver, so the per-side sret/ABI dance stays
out of the compare); stores m_pWarp [this+0x10], zeroes [this],
[+0x14..+0x28], [+0x2E]=1, byte [+0x2D]=1, [+0x32]=-1, [+0x76]=0, and
three CRect::SetRect(rect,0,0,0,0) calls through function-pointer slot
ds:0x8474CC (unbound on the raw image -- c4d39b0 pattern; write_args
stores the four zeros so the exe side zeroes +0x7A/+0x8A/+0x9A like
ours' inline SetRect).  Then pRes = g_pChitin->cDimm.GetResObject(
&cResRef-copy, 1002 (0x3ea), TRUE): exe reads g_pChitin (0x8cf6d8),
adds 0x542 (its cDimm offset), ours reads its own g_pChitin slot and
its own cDimm offset -- receivers MASKED (arg_masks[0]=0), stub returns
the planted CResUI block.  Demand (exe 0x401400 / ours
?Demand@CResUI@@QAEPAXXZ) gated: NULL -> je early-out BEFORE the
m_bDoubleSize store; nonzero -> [this+0xAA]=bDoubleSize, GetPanelNo
(exe 0x4014a0), and a per-panel loop (exe direct calls 0x401460
GetPanel / 0x401520 GetControlNo / 0x4014c0 GetControl, `test byte
[eax+0x1a],0x2` wFlags filter, operator new 0x7fc95b (0x12a bytes),
CUIPanel ctor 0x4d2750, CreateControl 0x76d370, CTypedPtrList::AddTail
0x7fbe4e for m_lPanels [this+0xAE] and pPanel->m_lControls
[panel+4]); ours is the same chain via ILT thunks (??0CUIPanel@@
0x8163a0, ?CreateControl@CUIControlBase@@ 0x7ff650, compat
?AddTail@CPtrList@@ 0x907d80).  Loop tail: [this+4]=1, Release (exe
0x401ba0), g_pChitin->cDimm.ReleaseResObject(pRes) (exe 0x787ce0).

The panel loop is NOT exercised: GetPanelNo is stubbed to 0 on both
sides (loop skipped symmetrically), so the panel/control construction
chain is stub-shaped but never driven -- driving it needs a real
UI_PanelHeader_st/Control table fixture and touches Bart-lane
construction (CUIPanel ctor, CUIControlBase::CreateControl); a
follow-up row candidate, noted in the task report.

Sets: 'init' full path (Demand nonzero, no panels); 'demand0' proves
the Demand gate (m_bDoubleSize/+0xAA, m_bInitialized=TRUE, Release and
ReleaseResObject all skipped); 'already' proves the m_bInitialized
guard (no calls at all); 'poison' full path from 0xAA-filled this.
CResUI getter stubs are masked and return the planted block so a stray
loop iteration cannot crash.
"""

import struct

CASE = {
    'name': 'CUIManager::fInit',
    'short': 'fInit: field reset + SetRects + CResUI demand gate',
    'exe': 0x4D3B80,
    'ours': ('map', '?fInit@CUIManager@@QAEXPAVCWarp@@VCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIManager',
    'this_size': 0xCA,
    'members': ('m_bInitialized', 'm_cResRef', 'm_pWarp', 'm_bDoubleSize',
                'm_lPanels'),
    'field_mapped': False,
    'strings': [],
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'opeq_orig': 0x78AC30,
        'opeq_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'demand_orig': 0x401400,
        'demand_ours': ('map', '?Demand@CResUI@@QAEPAXXZ'),
        'gpn_orig': 0x4014A0,
        'gpn_ours': ('map', '?GetPanelNo@CResUI@@QAEHXZ'),
        'gp_orig': 0x401460,
        'gp_ours': ('map', '?GetPanel@CResUI@@QAEPAUUI_PanelHeader_st@@I@Z'),
        'gcn_orig': 0x401520,
        'gcn_ours': ('map', '?GetControlNo@CResUI@@QAEHI@Z'),
        'gc_orig': 0x4014C0,
        'gc_ours': ('map', '?GetControl@CResUI@@QAEPAUUI_Control_st@@II@Z'),
        'rel_orig': 0x401BA0,
        'rel_ours': ('map', '?Release@CResUI@@QAEHXZ'),
        'rro_orig': 0x787CE0,
        'rro_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if inp.get('poison'):
        m.uc.mem_write(this, bytes([0xAA]) * size)
    # Guard state: 0 = uninitialized (full path), 1 = already inited.
    m.uc.mem_write(this + 4, struct.pack('<I', inp.get('init', 0)))

    # Call args: signature order is (pWarp, CResRef by value = 2 dwords,
    # bDoubleSize) -- start() reads self.arg_blocks at run time, so the
    # list is attached after the blob is planted (block_init backfilled
    # to match the constructor snapshot).
    pr = m.preseed_heap(0x10, struct.pack(
        '<4I', 0x44332211, 0x88776655, 0xDE12F00D, inp.get('bsize', 7)), 0)
    m.arg_blocks = [('pwarp', pr + 8, 4, 'val'), ('cr_lo', pr, 4, 'val'),
                    ('cr_hi', pr + 4, 4, 'val'), ('bsize', pr + 0xC, 4, 'val')]
    for n, a, s, _md in m.arg_blocks:
        m.block_init[n] = bytes(m.uc.mem_read(a, s))

    # Chitin object (only its address is used -- the cDimm member is
    # never dereferenced because GetResObject is stubbed) and the
    # per-side g_pChitin slot.
    chitin = blk_alloc(0x600)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # The CResUI "resource" the stubs hand back; content unread
    # (GetPanelNo returns 0 so no table is walked).
    pres = m.preseed_heap(0x100, bytes(0x100), 0)

    # CResRef::operator= -- both sides stubbed (exe 0x78ac30, ours the
    # sret-form ??4CResRef@@QAE?AV0@ABV0@@Z): inline_ok drops the
    # per-side ABI shape from the call list; store_this pins the shared
    # contract m_cResRef ([this+8]) = the two param dwords.
    m.add_stub({'name': 'CResRef::operator=',
                'kind': 'code', 'addr': addrs['opeq_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0],
                'default': {'action': 'store_this',
                            'stores': [(0, 4, 0x44332211),
                                       (4, 4, 0x88776655)]},
                'inline_ok': True})

    # GetResObject: receiver = chitin + per-side cDimm offset, args =
    # per-side local addresses -- all masked; returns the planted block.
    m.add_stub({'name': 'CDimm::GetResObject',
                'kind': 'code', 'addr': addrs['getres_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, 0, 0, 0],
                'default': {'ret': pres}})

    # CResUI getters -- masked receivers (each side hands back its own
    # planted block); Demand's return is the set flip.
    m.add_stub({'name': 'CResUI::Demand',
                'kind': 'code', 'addr': addrs['demand_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': inp.get('demand', 1)}})
    m.add_stub({'name': 'CResUI::GetPanelNo',
                'kind': 'code', 'addr': addrs['gpn_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CResUI::GetPanel',
                'kind': 'code', 'addr': addrs['gp_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CResUI::GetControlNo',
                'kind': 'code', 'addr': addrs['gcn_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CResUI::GetControl',
                'kind': 'code', 'addr': addrs['gc_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CResUI::Release',
                'kind': 'code', 'addr': addrs['rel_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::ReleaseResObject',
                'kind': 'code', 'addr': addrs['rro_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})

    if side == 'orig':
        # Three SetRect(rect,0,0,0,0) through the unbound slot
        # ds:0x8474CC (c4d39b0 pattern): write_args stores the zeros
        # through the rect pointer so the exe side zeroes +0x7A/+0x8A/
        # +0x9A like ours' inline SetRect.
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'cdecl', 'nargs': 5, 'pop': 0x14,
                    'action': 'write_args', 'ret': 1, 'inline_ok': True})

    return m


SETS = {
    'init': {'init': 0, 'demand': 1},
    'demand0': {'init': 0, 'demand': 0},
    'already': {'init': 1, 'demand': 1},
    'poison': {'init': 0, 'demand': 1, 'poison': 0xAA},
}
