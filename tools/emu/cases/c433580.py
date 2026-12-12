"""CASE 0x433580 CBaldurMessage::NonBlockingWaitForSignal(BYTE, BYTE) -> BOOLEAN
(non-blocking single-pass sibling of the WaitForSignal poll, G5-NET group).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')).
The function only touches chitin+0x1032 (session-open byte, inlined gate)
and chitin+0x10e0 (host); all CNetwork callees are stubbed, so no CNetwork
offset asserts are needed -- the stubs' this pointers are g_pChitin+0x952
computed by real code on both sides over the same planted blob address.
The signal ring lives in `this` (exe literals 0x28/0x29/0x2a for size/
start/end and the three BYTE[24] arrays 0x2b/0x43/0x5b, byte-indexed stride
1; ours asserted through the live PDB so drift fails loudly).  Ring plants
(Empty/full, matching/non-matching type+data) and the scan/enqueue modulo
walks are exercised per set; the Fetch payload is a planted block whose
pMsg[3]/pMsg[4] the exe reads through [0x85e670]=3.

Waivers (each verified against the listings, exe 0x433580..0x4337c1 vs
ours 0x685aa0..0x685d60):
 1. Session gate: exe inlines the [g_pChitin]+0x1032 byte test
    (0x43359b..0x4335a9; NO +0x1033 hosting test in this function) and the
    closed arm returns 0xFF via or al,0xff (0x4335ab..0x4335bc) with no
    calls; ours inlines the same byte test over the planted blob (verified
    cmp BYTE PTR [edi+0x1032],0x0) and returns -1 (BOOLEAN) through its
    scope-dtor path.  No stub events either side (c43ba50/c436d40
    mechanism); the closed set pins the 0xFF return.
 2. Host read: exe reads BYTE [chitin+0x10e0] into a local, re-reads the
    local as DWORD and maps (byte & 0xff) == 0xff -> 0
    (0x4335bf..0x4335e3); ours reads the whole DWORD m_nHostPlayer and
    maps -1 -> 0 (source NOTE: Deviation).  Observable host agrees for
    every driven value (0..5 low byte, -1 maps to 0 on both sides);
    'host-neg1' pins the mapping (a wrong ours-side map would shift which
    player gets the GetPlayerName call).
 3. CString temp: exe inlines construction from the empty-string static
    [0x8c1758] -> m_pchData at E-0x18 AFTER the gates (0x433622..0x433629);
    ours calls the real default ctor ??0CString@@QAE@XZ BEFORE the gate
    (C++ scoping) and dtors the temp on the closed arm too.  Ours-only
    ctor stub + both-side dtor stub, inline_ok=True (c43b1a0 waiver-3
    mechanism).
 4. Marked array: exe builds the 6-byte bSignalled construct with
    dword+word stores (0x4335f3..0x43361d) and byte-indexed marks
    (0x433603/0x433664); ours uses an 8-byte local and adds a bounds guard
    (cmp ecx,0x8 / jae, ours 0x685b43) before the indexed store -- dormant
    under every driven value (host and ring from[] are 0..5; for >= 6 the
    exe would write past its 6-byte construct = UB, not driven).
 5. Message constants: exe reads image bytes [0x84cfbc]='S' (0x4335e3) and
    [0x84cfb8]/[0x84cfb9]=0x53 (0x4336e2..0x4336e9 Peek, 0x433710..0x433718
    Fetch) and dword [0x85e670]=3 (0x433754), all asserted orig-side;
    ours folds 0x53/'S' literals and really loads its
    ?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB static (asserted == 3 both
    sides).  Same push sequence, compared through the stub events.
 6. Callee stubs compared: GetPlayerID (exe 0x7a7220 / ours map) returns
    the per-set per-player ids sequentially (c4337d0 rets-list mechanism);
    GetPlayerName (0x7a7240) masks the &CString arg (stack pointers); Peek
    (0x7a81c0) scripts its ret per set; FindPlayerLocationByName (0x7a7360)
    scripts its location.  this = g_pChitin+0x952 on both sides compared.
 7. FetchSpecificMessage (exe 0x7a8060 / ours map): the exe passes
    &dwSize as the CALLER's param_2 stack slot (lea ecx,[esp+0x30],
    0x43371d) -- the callee's size write lands on stack and is dropped by
    keep(); ours passes a local dwSize.  Slot 4 masked (c4297c0 rule); the
    stub returns the planted payload block (same address both sides via
    BLK_LO discipline) and the read-out pMsg[3]/pMsg[4] ride the compared
    ring-enqueue writes below.
 8. RemoveSignalsFromQueue stubbed COMPARED both sides (exe 0x433310 /
    ours map; itself only read-only-evidenced, out of scope here).  Arg
    order verified: exe pushes param_2 then param_1 (0x4336d2..0x4336d3),
    ours pushes [ebp+0xc] then [ebp+0x8] -- arg1=param_1 arg2=param_2 on
    both sides; the complete sets pin args (signalType, signalToWaitFor).
 9. operator delete: exe 1-arg cdecl 0x7fc984 (callee doesn't pop,
    add esp,4 at 0x433797) vs ours 2-arg sized ??3@YAXPAXI@Z -- one stub
    name, per-side nargs, action 'free', inline_ok=True (c4297c0 rule).
10. Ring offsets: exe literals 0x28/0x29/0x2a/0x2b/0x43/0x5b (scan
    0x43362f..0x433664, enqueue 0x433763..0x43378b); ours asserted via
    layout.our_offsets(pdb,'CBaldurMessage') so layout drift fails loudly
    instead of silently missing the plants.
11. Modulo: exe signed idiv after inc (scan 0x433669..0x43366d, enqueue
    0x433787..0x43378b); ours C % -- identical for driven non-negative
    values; 'fetch-wrap' (end 23 -> 0) and 'scan-wrap' (start 22 -> 23 ->
    0 -> 1, stop at end 2) pin both wraps.

Sets: session closed; complete via ring marks (RemoveSignals path);
complete with no 'S' fill arm and a disconnected unmarked host; incomplete
with Peek FALSE; incomplete with Peek TRUE -> Fetch -> FindPlayerLocation
-> real ring enqueue + modulo advance; enqueue wrap; scan wrap; host -1;
non-'S' incomplete.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::NonBlockingWaitForSignal',
    'short': 'NonBlockingWaitForSignal',
    'exe': 0x433580,
    'ours': ('map',
             '?NonBlockingWaitForSignal@CBaldurMessage@@QAEEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: setne al on bComplete both sides
    'image': [],                 # no image writes; g_pChitin store -> state
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'pid': 0x7A7220,
        'pid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'gpn': 0x7A7240,
        'gpn_ours': ('map',
                     '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'peek': 0x7A81C0,
        'peek_ours': ('map',
                      '?PeekSpecificMessage@CNetwork@@QAEEABVCString@@EE@Z'),
        'fetch': 0x7A8060,
        'fetch_ours': ('map',
                       '?FetchSpecificMessage@CNetwork@@QAEPAEABVCString'
                       '@@EEAAI@Z'),
        'fpl': 0x7A7360,
        'fpl_ours': ('map',
                     '?FindPlayerLocationByName@CNetwork@@QAEHABVCString'
                     '@@E@Z'),
        'rsq': 0x433310,
        'rsq_ours': ('map',
                     '?RemoveSignalsFromQueue@CBaldurMessage@@QAEEEE@Z'),
        'del': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'cto_ours': ('map', '??0CString@@QAE@XZ'),
        'ctd': 0x7FCC1A,
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        # image constants: exe-only asserts (ours folds the literals),
        # except spec which ours really loads
        'sconst': 0x84CFBC,      # 'S'
        'mt': 0x84CFB8,          # MSG_TYPE_SIGNAL 0x53
        'ms': 0x84CFB9,          # MSG_SUBTYPE_SIGNAL 0x53
        'spec': 0x85E670,        # SPEC_MSG_HEADER_LENGTH 3
        'spec_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x2000)
    pay = blk_alloc(8)                     # Fetch payload: 3 hdr + type+data
    tsig = blk_alloc(4)
    tdat = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'],
                [('signalType', tsig, 4, 'val'),
                 ('signalToWaitFor', tdat, 4, 'val')])
    m.set_arg('signalType', 0, pack('<I', inp['typ']))
    m.set_arg('signalToWaitFor', 0, pack('<I', inp['dat']))
    m.uc.mem_write(pay, bytes([0x10, 0x20, 0x30, inp['ptype'],
                               inp['pdata'], 0, 0, 0]))

    # -- image constants (asserted, never planted) -------------------------
    if side == 'orig':
        assert struct.unpack('<B', m.uc.mem_read(a('sconst'), 1))[0] == 0x53
        assert struct.unpack('<B', m.uc.mem_read(a('mt'), 1))[0] == 0x53
        assert struct.unpack('<B', m.uc.mem_read(a('ms'), 1))[0] == 0x53
    assert struct.unpack('<I', m.uc.mem_read(a('spec'), 4))[0] == 3

    # g_pChitin -> planted blob; session-open byte + host dword
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1032, bytes([inp['open']]))
    m.uc.mem_write(chitin + 0x10e0, pack('<I', inp['host'] & 0xFFFFFFFF))

    # ring plants into `this` (same offsets both sides; ours asserted)
    qsize, start, end = inp['qsize'], inp['start'], inp['end']
    m.uc.mem_write(this + 0x28, bytes([qsize]))
    m.uc.mem_write(this + 0x29, bytes([start]))
    m.uc.mem_write(this + 0x2a, bytes([end]))
    for idx, frm, typ, dat in inp['ring']:
        m.uc.mem_write(this + 0x2b + idx, bytes([frm]))
        m.uc.mem_write(this + 0x43 + idx, bytes([typ]))
        m.uc.mem_write(this + 0x5b + idx, bytes([dat]))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CBaldurMessage')
        assert off['m_nSignalQueueSize'][0] == 0x28
        assert off['m_nSignalQueueStart'][0] == 0x29
        assert off['m_nSignalQueueEnd'][0] == 0x2a
        assert off['m_pnSignalFrom'][0] == 0x2b
        assert off['m_pnSignalType'][0] == 0x43
        assert off['m_pnSignalData'][0] == 0x5b

    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': a('pid'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}, 'rets': list(inp['pid'])})
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': a('gpn'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::PeekSpecificMessage', 'kind': 'code',
                'addr': a('peek'), 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'default': {'ret': 0},
                'rets': list(inp['peekrets'])})
    m.add_stub({'name': 'CNetwork::FetchSpecificMessage', 'kind': 'code',
                'addr': a('fetch'), 'conv': 'thiscall', 'nargs': 4,
                'pop': 16, 'arg_masks': [None, None, None, None, 0],
                'default': {'ret': 0}, 'rets': [pay]})
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByName',
                'kind': 'code', 'addr': a('fpl'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'rets': [inp['loc']]})
    m.add_stub({'name': 'CBaldurMessage::RemoveSignalsFromQueue',
                'kind': 'code', 'addr': a('rsq'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': a('cto'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    return m


W = dict(open=1, host=0, pid=[1] * 6, typ=0x53, dat=0x41, qsize=24,
         start=0, end=0, ring=[], peekrets=[0], loc=3, ptype=0x5a,
         pdata=0x5b)
SETS = {
    'closed': dict(W, open=0),           # gate -> FALSE, ret 0xFF
    # 'S' arm + ring marks all six connected players -> RemoveSignals, ret 1
    'complete-ring': dict(W, host=2, start=0, end=5,
                          ring=[(0, 0, 0x53, 0x41), (1, 1, 0x53, 0x41),
                                (2, 3, 0x53, 0x41), (3, 4, 0x53, 0x41),
                                (4, 5, 0x53, 0x41)]),
    # non-'S' fill arm (all marked, host unmarked but disconnected)
    'complete-nosignal': dict(W, pid=[0] * 6, typ=0x54),
    # ring entry present but non-matching type -> no mark; peek FALSE
    'peek-false': dict(W, start=0, end=1,
                       ring=[(0, 0, 0x54, 0x41)]),
    # peek TRUE -> fetch -> real ring enqueue at end=10, end 10 -> 11
    'fetch-enqueue': dict(W, start=10, end=10, peekrets=[1]),
    # enqueue at end=23 wraps to 0
    'fetch-wrap': dict(W, start=23, end=23, peekrets=[1], loc=5),
    # scan walks 22,23,0,1 and stops at end=2; idx23 match marks player 4
    'scan-wrap': dict(W, start=22, end=2,
                      ring=[(22, 1, 0x54, 0x41), (23, 4, 0x53, 0x41),
                            (0, 2, 0x53, 0x42), (1, 3, 0x54, 0x42)]),
    # host -1 maps to 0 on both sides (marked[0] via host AND ring entry)
    'host-neg1': dict(W, host=-1, start=0, end=1,
                      ring=[(0, 0, 0x53, 0x41)]),
    # non-'S' with a connected unmarked host at index 3
    'nonsignal-incomplete': dict(W, typ=0x54, host=3,
                                 pid=[1, 1, 1, 1, 0, 0]),
}
