"""CASE 0x43AE40 CBaldurMessage::StartDeleteAreaPoll(CString, BOOLEAN) -> BOOLEAN
(multiplayer 'open a delete-area vote' helper, G5-NET group; c43b1a0 shape).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')).
CNetwork sits at chitin+0x952 on both sides (ours' CChitin::cNetwork rel
asserted == 0x952, live PDB read); the session gates chitin+0x1032/0x1033
are CNetwork rels 0x6E0/0x6E1 on ours (asserted) and exe literals; the
local player id is exe literal chitin+0x104C == CNetwork rel 0x6FA
(asserted).  sAreaString is a BY-VALUE CString arg: the pushed dword IS
m_pchData, pointing at a planted CStringData header (nRefs 1, len == alloc
== la) + chars + NUL, so the exe's [m_pchData-8] alloc read (0x43af25) and
ours' GetLength read agree.

Waivers (each verified against the listings, exe 0x43ae40..0x43b01e vs
ours 0x69ea40..., sibling-build ILT preview):
 1. Session gates: exe inlines the [g_pChitin]+0x1032 byte test (0x43ae61)
    and the +0x1033 byte test (0x43ae77); ours also inlines the branch but
    reaches the bytes through real GetSessionOpen (0x6ae8d0) and
    GetSessionHosting (0x6ae880) accessor calls (unstubbed, pure) over the
    same planted bytes -- the c43b1a0 waiver-1 mechanism.
 2. bResend: exe tests the LOW BYTE of the arg slot (0x43ae85
    mov 0x28(%esp),%cl / test cl,cl); ours compares the dword to FALSE.
    Driven values 0/1 agree.  The exe then REUSES the dead arg2 slot
    (E0+8) as the loop counter (0x43ae97/0x43aea4 BYTE-style) and
    dead-saves esp into it (0x43aefe) -- all stack writes, dropped.
 3. Loop: exe re-reads MAX_PLAYERS [0x84d59c]=6 from the image at every
    tail (0x43aee8, pefile-verified) and g_pChitin per iteration
    (0x43ae9f), masks the counter with `and $0xff,%esi` (0x43aea8); ours
    folds 6 (CMultiplayerSettings::MAX_PLAYERS asserted == 6 in ours'
    image) and uses a plain BYTE local -- driven values identical.
 4. Vote constants: exe reads image bytes [0x84cf76]=0x65 (EMPTY) /
    [0x84cf77]=0x70 (PENDING) (0x43aedf/0x43aed3, pefile-verified); ours
    folds DELETEAREA_EMPTY_VOTE / DELETEAREA_PENDING_VOTE (both asserted
    == the same bytes in ours' image) -- compared through the vote-byte
    writes in the final state.
 5. Arrays: exe stores voters as DWORDs [this+0x82+4i] (0x43aebc) and
    votes as BYTEs [this+0x7c+i] (0x43aed9/0x43aee4); ours same offsets,
    live-asserted via layout.our_offsets(pdb,'CBaldurMessage').
 6. m_idLocalPlayer: exe compares the voter id against the dword
    [chitin+0x104C] (0x43aecb); ours CNetwork::m_idLocalPlayer rel 0x6FA
    (asserted).  Same plant either way.
 7. Param copy: exe copy-constructs the SetDeleteAreaString argument into
    the slot [esp] via copy ctor 0x7fc98f (push ecx reserve at E0-36 /
    push edx=&arg1, 0x43aef7..0x43af03) -- that slot doubles as the
    callee's by-value arg (its ret 4 pops it; there is NO push at the
    call site 0x43af0a); ours does the same by-value pass with its own
    copy ctor.  Both sides' copy ctor stubbed assign_ecx deref=True,
    inline_ok=True: reduces to temp.m_pchData = resb+12, a stack write,
    dropped by keep().
 8. SetDeleteAreaString runs REAL on both sides (exe 0x43b030 / ours
    ?SetDeleteAreaString@CBaldurMessage@@QAEXVCString@@@Z, out-of-line):
    its CString operator=(const CString&) is stubbed assign_ecx
    deref=True both sides (exe 0x7fcd07 / ours ??4CString@@QAEAAV0@ABV0@
    @Z) -- refcount dance vs alloc-copy both reduce to the one observable
    member store [this+0x74] = resb+12, compared.
 9. GetTickCount: exe calls through IAT slot 0x847300 (0x43af13) and adds
    the folded 0x1388; ours calls its replay-aware platform wrapper
    ?GetTickCount@@YAIXZ (iwd2r_platform clock.obj, reached through the
    ILT thunk 0x411fbd -> jmp 0x88dbd0; NOT a kernel32 import) and adds
    folded 5000.  Both stubbed under the name 'GetTickCount' (kind 'iat'
    on the exe slot, kind 'code' on ours' function body), rets [0x1000]
    -> timeout 0x2388 stored at [this+0x78] (0x43af1e), compared.
10. Length mask: exe reads the FULL alloc dword [m_pchData-8]
    (0x43af25), masks with `and $0xff,%ebx` (0x43af30) for the threshold
    (lea eax,[ebx+1] vs [0x8abe0c]=0x4000, 0x43af36..0x43af43), the
    GetBuffer arg (0x43af66) and the copy count; buf[0] gets cl = the
    FULL length's low byte (0x43af63), which equals the masked byte on
    every driven set.  Ours masks once (GetLength() & 0xff) and uses it
    everywhere.  Wire size = masked + 1 on both sides (exe [esp+0x10]
    saved 0x43af3f / ours cnt).
11. Buffer: the 0x4000 threshold keeps the operator-new heap arm
    (0x43af4c) and the NULL arm (0x43af5d) DEAD on every driven set (max
    wire 256 < the 0x110 watch), and the epilogue's operator-delete
    (0x43af52) is skipped by the ebp==0x8d8fe4 compare; both sides take
    the static arm (exe 0x8d8fe4, ours ?STATICBUFFER@@3PAEA, both watched
    as 'wxbuf').  CreateBuffer/DestroyBuffer are inlined on BOTH sides
    (no map symbol ours-side; ours' CreateBuffer is a file-static inline
    at src/CMessage.cpp:57).  Buffer CONTENT equality rides the image
    watch, so verdicts are EQUAL(state), accepted by sweep.
12. Copy: exe rep movsd/movsb (0x43af7c..0x43af8a) vs ours' CRT memcpy
    import (stubbed 'copy', c43b1a0/c4297c0 rule); GetBuffer (exe
    0x7fcffe / ours ?GetBuffer@CString@@QAEPADH@Z) runs REAL on both
    sides over the planted header (nMinBufLength <= alloc -> no realloc,
    pure).
13. Message constants: exe reads image bytes [0x84cf72]=0x6b (type) /
    [0x84cf73]=0x73 (subtype) and ORs the dwords [0x85e660]=0x100
    (SEND_ALL_PLAYERS) | [0x85e664]=0x200 (SEND_GUARANTEED) (0x43af63-tail
    push sequence), all pefile-verified; ours folds 0x6b/0x73 (asserted
    in ours' image) and really loads its own SEND_ALL_PLAYERS /
    SEND_GUARANTEED statics (both asserted == the exe dwords).  Same push
    order, compared through the send event's args.
14. SendSpecificMessage stubbed as a COMPARED call both sides (exe
    0x7a84f0, ret 24 / ours map); arg_masks exclude the &CString temp
    (slot 1 -- stack pointer on both sides) and the buffer pointer
    (slot 5) -- this, flags, type, subtype and size are compared for
    real.
15. Dtor asymmetry: ret 8 (0x43b01a/0x43b00e bail) -> the exe dtors the
    SSM temp AND the by-value param on every exit (0x43b008 gates arm /
    success tail); ours has the same objects but a different count/order;
    ctd stubbed inline_ok=True both sides.

Undriven arms (documented, not emulated): the heap arm 0x43af4c +
operator delete, the NULL-buffer arm 0x43af5d and the operator-delete
epilogue are dead under the live 0x4000 threshold; a voter id outside
0/0..5 never occurs (GetPlayerID rets are planted 0..7).

Sets: session closed; hosting off (both bail FALSE); resend (bResend=1:
loop skipped, no GetPlayerID calls, voters/votes untouched, message still
sent); poll (ids 0,7,2,3,0,4 vs local 2 -> EMPTY/PENDING mix); poll-local
(all ids == local -> all EMPTY); poll-zero (all ids 0 -> all EMPTY);
255-byte area (mask boundary, wire 256); 256-byte area (mask to 0, wire
1); 300-byte area (mask to 44, wire 45).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::StartDeleteAreaPoll',
    'short': 'StartDeleteAreaPoll',
    'exe': 0x43AE40,
    'ours': ('map', '?StartDeleteAreaPoll@CBaldurMessage@@QAEEVCString@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0xA0,           # exe writes reach this+0x99
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: mov al,1 / xor al,al both sides
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 0x110}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'pid': 0x7A7220,
        'pid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'gtc': 0x847300,         # exe GetTickCount IAT slot
        'gtc_ours': ('map', '?GetTickCount@@YAIXZ'),  # platform wrapper
        'ssm': 0x7A84F0,
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString'
                     '@@IEEPAXI@Z'),
        'ctc': 0x7FC98F,         # copy ctor (exe param copy)
        'ctc_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'sas': 0x7FCD07,         # operator=(const CString&)
        'sas_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctol': 0x7FCC88,        # ctor from LPCTSTR ("" temp)
        'ctol_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        # image constants: exe-only asserts except where ours really loads
        'staticsize': 0x8ABE0C,
        'msgtype': 0x84CF72,
        'msgsub': 0x84CF73,
        'empty': 0x84CF76,
        'pending': 0x84CF77,
        'maxplayers': 0x84D59C,
        'maxplayers_ours': ('map',
                            '?MAX_PLAYERS@CMultiplayerSettings@@2EB'),
        'sendall': 0x85E660,
        'sendall_ours': ('map', '?SEND_ALL_PLAYERS@CNetwork@@2HB'),
        'guar': 0x85E664,
        'guar_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        # ours-only const-value asserts (exe reads the image bytes above)
        'otype_ours': ('map', '?MSG_TYPE_DELETEAREA@CBaldurMessage@@2EB'),
        'osub_ours': ('map',
                      '?MSG_SUBTYPE_DELETEAREA_POLL@CBaldurMessage@@2EB'),
        'oempty_ours': ('map',
                        '?DELETEAREA_EMPTY_VOTE@CBaldurMessage@@2EB'),
        'opend_ours': ('map',
                       '?DELETEAREA_PENDING_VOTE@CBaldurMessage@@2EB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    la = len(inp['res'])
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    resb = blk_alloc(12 + la + 1)          # CStringData header + chars + NUL
    aarea = blk_alloc(4)                   # by-value CString: holds m_pchData
    aresend = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sAreaString', aarea, 4, 'val'),
                 ('bResend', aresend, 4, 'val')])
    # by-value CString arg: the pushed dword IS m_pchData
    m.set_arg('sAreaString', 0, pack('<I', resb + 12))
    m.set_arg('bResend', 0, pack('<I', inp['resend']))

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<I', m.uc.mem_read(a('staticsize'), 4))[0] \
            == 0x4000
        assert struct.unpack('<B', m.uc.mem_read(a('msgtype'), 1))[0] == 0x6b
        assert struct.unpack('<B', m.uc.mem_read(a('msgsub'), 1))[0] == 0x73
        assert struct.unpack('<B', m.uc.mem_read(a('empty'), 1))[0] == 0x65
        assert struct.unpack('<B', m.uc.mem_read(a('pending'), 1))[0] == 0x70
        assert struct.unpack('<B', m.uc.mem_read(a('maxplayers'), 1))[0] == 6
        assert struct.unpack('<I', m.uc.mem_read(a('sendall'), 4))[0] == 0x100
    else:
        # ours' out-of-line consts must carry the same values the exe
        # reads from its image (whether ours loads or folds them)
        assert struct.unpack('<B', m.uc.mem_read(a('maxplayers'), 1))[0] == 6
        assert struct.unpack('<B', m.uc.mem_read(a('otype'), 1))[0] == 0x6b
        assert struct.unpack('<B', m.uc.mem_read(a('osub'), 1))[0] == 0x73
        assert struct.unpack('<B', m.uc.mem_read(a('oempty'), 1))[0] == 0x65
        assert struct.unpack('<B', m.uc.mem_read(a('opend'), 1))[0] == 0x70
        assert struct.unpack('<I', m.uc.mem_read(a('sendall'), 4))[0] == 0x100
    # SEND_GUARANTEED: real out-of-line load on BOTH sides (send arm)
    assert struct.unpack('<I', m.uc.mem_read(a('guar'), 4))[0] == 0x200

    # CNetwork lives at chitin+0x952 on both sides; the session gates are
    # CNetwork rels 0x6E0/0x6E1 (== chitin+0x1032/0x1033) and the local
    # player id is rel 0x6FA (== chitin+0x104C) -- exe literals, read live
    # for ours and asserted equal (drift = loud).
    net_open, net_hosting, net_local = (0x6E0, 0x6E1, 0x6FA)
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rel = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        assert rel == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == net_open
        assert net['m_bIsHost'][0] == net_hosting
        assert net['m_idLocalPlayer'][0] == net_local
        msg = layout.our_offsets(pdb, 'CBaldurMessage')
        assert msg['m_bDeleteAreaPolling'][0] == 0x73
        assert msg['m_sDeleteAreaString'][0] == 0x74
        assert msg['m_dwDeleteAreaTimeout'][0] == 0x78
        assert msg['m_pnDeleteAreaVotes'][0] == 0x7c
        assert msg['m_pnDeleteAreaVoters'][0] == 0x82
    netbase = chitin + 0x952
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(netbase + net_open, bytes([inp['open']]))
    m.uc.mem_write(netbase + net_hosting, bytes([inp['hosting']]))
    m.uc.mem_write(netbase + net_local, pack('<I', inp['local']))
    # planted CStringData: nRefs 1, len == alloc == la; chars at ptr
    m.uc.mem_write(resb, pack('<iii', 1, la, la) + inp['res'] + b'\0')

    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': a('pid'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}, 'rets': list(inp['pid'])})
    if side == 'orig':
        m.add_stub({'name': 'GetTickCount', 'kind': 'iat', 'addr': a('gtc'),
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}, 'rets': list(inp['gtc'])})
    else:
        m.add_stub({'name': 'GetTickCount', 'kind': 'code',
                    'addr': a('gtc'), 'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                    'default': {'ret': 0}, 'rets': list(inp['gtc'])})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': a('ctc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': a('sas'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': True, 'inline_ok': True})
    m.add_stub({'name': 'CString::CString(LPCTSTR)', 'kind': 'code',
                'addr': a('ctol'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
        # exe inlines rep movsd/movsb; ours calls the CRT memcpy import
        # (c43b1a0/c4297c0 rule)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


W = dict(open=1, hosting=1, resend=0, local=2, res=b'AR1000',
         pid=[0, 7, 2, 3, 0, 4], gtc=[0x1000])
SETS = {
    'closed':     dict(W, open=0),        # first gate -> FALSE
    'hosting':    dict(W, hosting=0),     # second gate -> FALSE
    'resend':     dict(W, resend=1),      # loop skipped, send still runs
    'poll':       dict(W),                # EMPTY/PENDING mix
    'poll-local': dict(W, pid=[2] * 6),   # all ids == local -> all EMPTY
    'poll-zero':  dict(W, pid=[0] * 6),   # all ids zero -> all EMPTY
    'poll-255':   dict(W, res=b'A' * 255),  # mask boundary, wire 256
    'poll-256':   dict(W, res=b'B' * 256),  # mask to 0, wire size 1
    'poll-long':  dict(W, res=b'C' * 300),  # mask to 44, wire size 45
}
