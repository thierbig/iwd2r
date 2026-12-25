# Emu case 0x466910 -- CGameAIBase::LeaveAreaLUAPanic
#
# Exe shape (listing of 0x466910, end 0x4669F7):
#   - SEH frame; loads ebp=[this+0x540], ebx=[this+0x544], esi2=[this+0x52C]
#     (m_curAction.m_dest.x/.y and m_curAction.m_specificID; m_curAction at
#     this+0x476, so 0x540-0x476=0xCA=m_dest, 0x52C-0x476=0xB6=m_specificID).
#   - Calls CAIAction::GetString1 (0x41E1B0, sret temp1 @ locals+4) FIRST,
#     then GetString2 (0x452B90, sret temp2 @ locals+0) -- both BEFORE the
#     MP gate, unconditionally.
#   - Gate: mov edx,[0x8cf6d8] (g_pChitin); cmp byte [edx+0x1032],1; jne
#     tail. Our port reads cNetwork.m_bConnectionEstablished via live PDB
#     offsets (conn_u) -- the gate byte is planted at each side's address.
#   - Connected arm: CString copy ctor 0x7FC98F twice (slotA <- temp2, i.e.
#     the GetString2 result; slotB <- temp1, the GetString1 result), then
#     g_pBaldurChitin (0x8cf6dc) -> GetBaldurMessage 0x425CA0 (pure
#     'lea eax,[ecx+0x4888]; ret' -- runs as real code on both sides, ours
#     returns &m_cBaldurMessage via live gbm_u), then SendLeaveAreaLuaPanic
#     0x4381C0 (thiscall, 5 stack args low->high: x, y, id, slotB=sAreaName,
#     slotA=sParchment, callee pops 20; the copies are callee-owned and the
#     stub swallows them).
#   - Tail (both arms, esp is E-0x2C either way because slalp ret 0x14
#     unwinds the 5 pushed args): CString_Destruct 0x7FCC1A on temp2
#     ([esp+0x10] = locals+0) then temp1 ([esp+0x14] = locals+4) -- the
#     caller destructs both getter temporaries itself.
#   - Returns zero-extended word [0x8485C4] (ACTION_DONE) via si/ax.
#
# Ours (src/CGameAIBase.cpp, fix 3fd62a890): named locals sAreaName/sParchment
# hold the getter results before the gate (matching the exe's evaluation
# order, which C++ leaves unspecified) and are destructed in reverse
# declaration order at scope exit -- sParchment (the GetString2 result)
# first, then sAreaName: the same 2-dtor order as the exe tail.
#
# Fixture masks / stubs:
#   - this span: ef.new_this('m_curAction') -- run_case builds the exe side
#     first and ours second with no BLK_PTR reset between them (run.py
#     resets per SET only), so a raw blk_alloc(0x59A) puts ours' receiver
#     at blk+0xa16 while the exe's is blk+0x476; new_this resets the cursor
#     per side and hands both machines the SAME absolute origin (shift 0:
#     m_curAction is 0x476 in both layouts, verified live via ctx['off']).
#   - gs1/gs2: thiscall nargs1 pop4, hidden SRET ptr is a per-side stack
#     temp -> arg_masks [None, 0] (receiver compares clean when
#     cur_u == 0x476; c44dc10 shape), rets_writes hand back two DISTINCT
#     locked CString cells (preseed_heap blobs with nRefs=-1, +12 header):
#     gs1 -> b'AREA1', gs2 -> b'PARCH', so the by-value slot pairing is
#     genuinely verified (a flipped arg order shows up as swapped heap
#     tokens in the slalp stream).
#   - CString copy ctor (exe 0x7FC98F x2 / ours' param copies): compiler
#     traffic on the sanctioned CString representation (this row's evidence
#     doc carries the CString parity waiver) -> assign_ecx copy primitive,
#     inline_ok True (c40ded0/c409090 shape): the store [slot] = [source]
#     still happens, so the by-value slalp slots carry the source temps'
#     cell pointers (slotB <- gs1 cell, slotA <- gs2 cell on both sides)
#     instead of stale per-side garbage; inline_ok hides any compiler-side
#     count asymmetry in the ordered streams.
#   - CString dtor: VISIBLE on both sides -- exe 2 tail dtors vs ours 2
#     scope-exit dtors is exactly the caller-temporary contract being
#     verified; receivers are per-side stack addresses -> arg_masks [0].
#   - slalp: thiscall nargs5 pop20; receiver = GetBaldurMessage() result,
#     a pure lea on both sides with per-side offsets (0x4888 exe vs live
#     gbm_u ours) -> fixture-only mask [0] (same semantic value, different
#     per-side address; c44dc10 gcpn precedent). x/y/id and the two CString
#     slot contents compare unmasked.
#   - chitin/baldur globals are planted per-side unlogged (BLK scratch
#     anchors: chitin = BLK_LO+0x1000 with the gate byte at +0x1032 /
#     +conn_u; baldur = BLK_LO+0x3000, never dereferenced -- the slalp stub
#     only records the receiver).
#
# Sets: disc (gate 0), conn (gate 1, full slalp arm), edge-zero (gate 1,
# zero dest/id), connff (gate 0xFF -- exe 'cmp byte,1' vs ours '== TRUE'
# must both stay disconnected).
#
# Expected streams: conn sets [gs1, gs2, slalp, dtor, dtor]; disc sets
# [gs1, gs2, dtor, dtor]; return u16 0xFFFF either way.

import struct
from pathlib import Path

DST_X = 0xCA  # m_dest within m_curAction (exe getter-relative, frozen)
SP_X = 0xB6   # m_specificID within m_curAction (exe getter-relative, frozen)

CASE = {
    'name': 'CGameAIBase::LeaveAreaLUAPanic',
    'short': '0x466910 LeaveAreaLUAPanic',
    'exe': 0x466910,
    'ours': 'CGameAIBase::LeaveAreaLUAPanic',
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x59A,
    'members': (),
    'field_mapped': True,
    'returns': 'u16',
    'extra': {
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'gs2_orig': 0x452B90,
        'gs2_ours': ('map', '?GetString2@CAIAction@@QBE?AVCString@@XZ'),
        'slp_orig': 0x4381C0,
        'slp_ours': ('map', '?SendLeaveAreaLuaPanic@CBaldurMessage@@QAEEVCPoint@@FVCString@@1@Z'),
        'csctor_orig': 0x7FC98F,
        'csctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'baldur_orig': 0x8CF6DC,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

W = dict(dest=(0x111, 0x222), spid=0x333, conn=0, cstr=b'AREA1',
         cstr2=b'PARCH')

SETS = {
    'disc': dict(W),
    'conn': dict(W, dest=(0x444, 0x555), spid=0x666, conn=1),
    'edge-zero': dict(W, dest=(0, 0), spid=0, conn=1),
    'connff': dict(W, dest=(0x777, 0x888), spid=0x7F7F, conn=0xFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, Machine
    import equip_fixture as ef
    import layout
    import machine

    pdb = Path(ctx['pdb'])
    cur_x = ctx['off']['orig']['m_curAction']
    cur_u = ctx['off']['ours']['m_curAction']
    dst_u = layout.nested_offset(pdb, 'CGameAIBase', ('m_curAction', 'm_dest'))
    sp_u = layout.nested_offset(pdb, 'CGameAIBase', ('m_curAction', 'm_specificID'))
    conn_u = layout.nested_offset(pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
    gbm_u = layout.our_offsets(pdb, 'CBaldurChitin')['m_cBaldurMessage'][0]

    # run.py resets BLK_PTR per SET, not per side -- reset here so both
    # sides allocate the shared this span at the same absolute origin.
    machine.BLK_PTR[0] = machine.BLK_LO
    this_addr, _a, _shift, span = ef.new_this(side, ctx, 'm_curAction', 0x59A)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, span, [])

    chitin = BLK_LO + 0x1000  # gate byte at +0x1032 (exe) / +conn_u (ours)
    baldur = BLK_LO + 0x3000  # slalp receiver anchor; never dereferenced

    w = m.uc.mem_write
    w(addrs['chitin_' + side], struct.pack('<I', chitin))
    w(addrs['baldur_' + side], struct.pack('<I', baldur))
    w(chitin + 0x1032, bytes([inp['conn'] & 0xFF]))
    w(chitin + conn_u, bytes([inp['conn'] & 0xFF]))

    dx, dy = inp['dest']
    w(this_addr + cur_x + DST_X, struct.pack('<ii', dx, dy))
    w(this_addr + cur_u + dst_u, struct.pack('<ii', dx, dy))
    w(this_addr + cur_x + SP_X, struct.pack('<I', inp['spid']))
    w(this_addr + cur_u + sp_u, struct.pack('<I', inp['spid']))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    cdata = inp['cstr']
    blob = struct.pack('<iii', -1, len(cdata), len(cdata)) + cdata + b'\x00'
    cell1 = m.preseed_heap(len(blob), blob, 0) + 12
    cdata2 = inp['cstr2']
    blob2 = struct.pack('<iii', -1, len(cdata2), len(cdata2)) + cdata2 + b'\x00'
    cell2 = m.preseed_heap(len(blob2), blob2, 0) + 12

    gsmasks = [None, 0] if cur_u == cur_x else [0, 0]
    cells = {'gs1': cell1, 'gs2': cell2}
    for nm in ('gs1', 'gs2'):
        m.add_stub({'name': 'CAIAction::' + nm, 'kind': 'code',
                    'addr': addrs[nm + '_' + side], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': gsmasks,
                    'default': {'ret': 0},
                    'rets_writes': [[(0, [cells[nm]])]]})
    # CString copy ctor: compiler traffic on the sanctioned CString
    # representation (row waiver) -> assign_ecx copy primitive, inline_ok
    # (c40ded0 shape): the store [slot] = [source] still happens so the
    # by-value slalp slots carry the source temps' cell pointers on both
    # sides, while any compiler-side count asymmetry stays out of the
    # ordered streams.
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': addrs['csctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'ret': 'ecx', 'inline_ok': True})
    # Caller-owned temporaries: exe 2 tail dtors vs ours 2 scope-exit dtors.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CBaldurMessage::SendLeaveAreaLuaPanic', 'kind': 'code',
                'addr': addrs['slp_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20,
                # receiver = GetBaldurMessage() result: pure lea both sides,
                # per-side offset -> fixture-only mask (c44dc10 gcpn shape).
                'arg_masks': [0],
                'default': {'ret': 0}})
    return m
