"""0x42E0C0 CBaldurMessage::OnUpdateDemandCharacterSlot.

exe (0x42E0C0-0x42E1A4, /tmp/task97-nsb10c/e0c0_full.txt):
    SEH frame + CString sPlayerName (inlined ctor: the [0x8c1758] empty
    literal onto the E0-0x10 slot; dtor 0x7FCC1A twice at 0x42e106/
    0x42e18d -- stubbed inline_ok both sides).
    if byte [g_pChitin+0x1032] == 0 (inlined GetSessionOpen) -> dtor,
    ret 0xC with al=0, NO other call.
    nCharacterSlot = (short) WORD [pMessage + [0x85E670]]  (0x42e135
    `mov si,[eax+edx]`: the static is CNetwork::SPEC_MSG_HEADER_LENGTH
    = 3, pefile-verified byte-equal in both PEs -- compare-by-value, no
    planting, c4668b0 rule; the mov-into-si leaves esi bits 16-31 stale)
    bSendCharInfo preset TRUE -- a BYTE stored into the DEAD pMessage
    arg slot at E0+8 (caller stack, dropped from recording, c432a10
    dead-slot rule); overwritten to 0 at 0x42e14f only when
    GetCharacterSlot returns [0x851878] (CGameObjectArray::INVALID_INDEX
    = -1, same no-plant rule)
    GetCharacterSlot 0x5BD650 (0x42e142) on g_pBaldurChitin->
    GetObjectGame() -- exe inlines [bchitin+0x1C54], ours outlined
    trivial accessor, real unstubbed both sides -- with the movsx-clean
    slot arg (stubbed, scripted ret per set)
    GetPlayerName 0x7A7240 (0x42e16a) on g_pChitin+0x952 (the cNetwork
    subobject; ours reads it at its own cNetwork offset -> arg0 masked)
    with (nMsgFrom, &sPlayerName) (stubbed no-op; &out is a stack local)
    sub_42E1B0 0x42E1B0 (0x42e17c, stubbed) on `this` with
    (&sPlayerName, slot, bSend): the exe pushes esi (stale upper 16)
    and the dead-slot dword (stale upper 24 = pMessage bytes 1-3) ->
    compare at the declared SHORT/BOOLEAN widths (0xFFFF/0xFF masks)
    ret 0xC, al=1.  NO CSound local exists here (the only calls in
    0x42E0C0-0x42E1AF are 5BD650/7A7240/42E1B0/7FCC1A x2) -- ours' port
    note claimed a dead CSound and was corrected with this case.

ours (src/CMessage.cpp CBaldurMessage::OnUpdateDemandCharacterSlot):
same shape; GetSessionOpen/GetObjectGame run REAL (trivial accessors
reading the planted bytes, c432a10 precedent); GetCharacterSlot/
GetPlayerName/sub_42E1B0 stubbed at their ('map', ...) addresses; the
CString ctor/dtor shims stubbed inline_ok (inert if the compiler
inlines them).

Seams: one chitin blob serves BOTH globals -- the exe reads the
session byte and cNetwork off g_pChitin 0x8CF6D8 and GetObjectGame off
g_pBaldurChitin 0x8CF6DC, ours likewise g_pChitin->cNetwork and
g_pBaldurChitin->GetObjectGame.  [chitin+0x1032] planted both sides
(exe literal; ours layout.nested_offset(CChitin, cNetwork,
m_bConnectionEstablished) asserted equal); [chitin+0x1C54] = game blob
both sides (ours layout.our_offsets(CBaldurChitin)['m_pObjectGame']
asserted equal).  The receiver CBaldurMessage* is never dereferenced
by either body (only passed to the stubbed helper), so this_class is
None with a sentinel block (c432a10 rule); the exe is a real thiscall
(mov edi,ecx for the helper), so both sides run thiscall with the same
blk_alloc order -> recorded pointers compare.

Message blob: 3 unread spec-header bytes, WORD slot at +3, dwSize
unread but declared (ret 0xC = 3 stack args).  Returns 'u8' (exe sets
al only).

SETS sweep: session closed (al=0, zero recorded calls), slot found
(GetPlayerName + helper(&name, 7, 1), al=1), slot == INVALID_INDEX
(helper(&name, 7, 0), al=1), edges (wire slot -32768 exercising the
dirty-upper-esi push against the sign-extension at the 0xFFFF mask,
nMsgFrom -1, dwSize 0x29A, slot_ret 0 -- still found, bSend 1).
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_CONN_EST = 0x1032       # CNetwork::m_bConnectionEstablished (cNetwork 0x6E0)
EXE_G_GAME_MEMBER = 0x1C54   # CBaldurChitin -> CInfGame*
EXE_SPEC_HDR = 0x85E670      # CNetwork::SPEC_MSG_HEADER_LENGTH (= 3, no plant)
EXE_INVALID_IDX = 0x851878   # CGameObjectArray::INVALID_INDEX (= -1, no plant)

CASE = {
    'name': 'CBaldurMessage::OnUpdateDemandCharacterSlot',
    'short': 'BaldurMessage::OnUpdateDemandCharacterSlot',
    'exe': 0x42E0C0,
    'ours': 'CBaldurMessage::OnUpdateDemandCharacterSlot',
    'convention': 'thiscall',
    # receiver never dereferenced by either body (only passed to the
    # stubbed helper) -> sentinel this, no field_map (c432a10 rule)
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'getslot_orig': 0x5BD650,
        'getslot_ours': ('map', '?GetCharacterSlot@CInfGame@@QAEHH@Z'),
        'getname_orig': 0x7A7240,
        'getname_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'helper_orig': 0x42E1B0,
        'helper_ours': ('map', '?sub_42E1B0@CBaldurMessage@@QAEEAAVCString@@FE@Z'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        # exe ctor is inlined ([0x8c1758] literal store); ours may call the shim
        'csctor_ours': ('map', '??0CString@@QAE@XZ'),
        'bchitin_orig': 0x8CF6DC,
        'bchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u8',
}

W = dict(gso=1, slot=7, slot_ret=3, msg_from=2, dwsize=5)

SETS = {
    # session closed: dtor + al=0, ZERO recorded calls
    'closed': dict(W, gso=0),
    # slot 3 found: GetPlayerName + helper(&name, 7, 1), al=1
    'found': dict(W),
    # slot == INVALID_INDEX: bSend preset overwritten to 0, helper(&name, 7, 0)
    'slot-empty': dict(W, slot_ret=0xFFFFFFFF),
    # boundaries: wire slot -32768 (dirty-upper esi vs sign-extension at
    # the 0xFFFF mask), nMsgFrom -1, dwSize unread-but-declared 0x29A,
    # GetCharacterSlot 0 (still != -1 -> bSend 1)
    'edges': dict(W, slot=-32768, msg_from=-1, dwsize=0x29A, slot_ret=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(0x10)      # receiver sentinel, never dereferenced
    game = blk_alloc(0x40)      # GetCharacterSlot's this; stubbed, no deref
    chitin = blk_alloc(0x2000)  # covers 0x1032 / cNetwork / 0x1C54
    msgblk = blk_alloc(4)
    datablk = blk_alloc(0x20)   # wire blob: 3 header bytes + WORD slot
    szblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('nMsgFrom', msgblk, 4, 'val'),
                 ('pMessage', datablk, 0x20, 'ref'),
                 ('dwSize', szblk, 4, 'val')])

    if side == 'orig':
        off_conn = EXE_CONN_EST
        off_game = EXE_G_GAME_MEMBER
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_conn = layout.nested_offset(
            pdb, 'CChitin', ('cNetwork', 'm_bConnectionEstablished'))
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        assert off_conn == EXE_CONN_EST, \
            f'ours m_bConnectionEstablished drifted: {off_conn:#x}'
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'

    # one chitin blob serves both globals (exe session byte + cNetwork off
    # g_pChitin, GetObjectGame off g_pBaldurChitin; ours likewise)
    m.uc.mem_write(addrs['bchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_conn, struct.pack('<B', inp['gso']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))

    # wire blob: 3 unread spec-header bytes, WORD slot at +3 (the read
    # address is pMessage + CNetwork::SPEC_MSG_HEADER_LENGTH on both
    # sides -- both PEs hold 3 at their static, no planting)
    blob = bytearray(0x20)
    blob[0:3] = b'\x01\x02\x03'
    struct.pack_into('<h', blob, 3, inp['slot'])
    m.uc.mem_write(datablk, bytes(blob))
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['msg_from']))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))

    # GetCharacterSlot: receiver = game (same blob both sides, compared);
    # the slot arg is movsx-clean on the exe and a clean int on ours
    m.add_stub({'name': 'CInfGame::GetCharacterSlot', 'kind': 'code',
                'addr': addrs['getslot_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['slot_ret']}})
    # GetPlayerName: receiver is the cNetwork subobject at per-side
    # offsets (exe chitin+0x952 / ours chitin+offsetof(CChitin,cNetwork))
    # -> mask; &sPlayerName is a per-side stack local -> mask; nMsgFrom
    # compares in full
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'arg_masks': [0, None, 0]})
    # sub_42E1B0: receiver = the same sentinel this (compared); &sSendTo
    # stack local -> mask; the exe's slot push carries stale esi bits
    # 16-31 (`mov si,...`) and its bSend push carries the dead pMessage
    # slot's upper 24 bits -> compare at the declared SHORT/BOOLEAN width
    m.add_stub({'name': 'CBaldurMessage::sub_42E1B0', 'kind': 'code',
                'addr': addrs['helper_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, 0, 0xFFFF, 0xFF]})
    # CString ctor/dtor shims: no-ops, filtered from the call compare
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['csdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['csctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m
