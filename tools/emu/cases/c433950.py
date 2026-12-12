"""CASE 0x433950 CBaldurMessage::WaitForSignal(BYTE, BYTE) -> BOOLEAN
(blocking poll sibling of NonBlockingWaitForSignal, G5-NET group).

Fixture: chitin blob (0x2000, deterministic address both sides) planted as
g_pChitin (exe literal 0x8CF6D8; ours ('map','?g_pChitin@@3PAVCChitin@@A')).
Touched chitin fields: +0x1032 (session-open byte -- exe inlines the gate
0x433977..0x43398c; ours CALLS CNetwork::GetSessionOpen at the entry gate
(ours 0x6a8397) and the loop tail (0x6a8535), whose real 6-byte body is
mov al,[ecx+0x6e0]/ret over &cNetwork=g_pChitin+0x952 -> the SAME byte,
so the getter runs real both sides, no stub), +0x10e0 (host dword -- exe reads its low BYTE, waiver 2), and
+0x193a (m_bDisplayStale dword, written by the no-message arm -- exe
0x433b73, ours 0x6a8518; compared through the blob).
The signal ring lives in `this` (exe literals 0x28/0x29/0x2a size/start/
end and the three BYTE[24] arrays 0x2b/0x43/0x5b, byte-indexed stride 1;
ours asserted through the live PDB so drift fails loudly).
The Fetch payload is a planted block whose pMsg[3]/pMsg[4] both sides read
through SPEC_MSG_HEADER_LENGTH (exe dword [0x85e670]=3 at 0x433b21; ours
really loads ?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB -- ds:0xc5e1b8 at
0x6a84d9/0x6a84e9, two loads).

The loop is a do-while poll: every set terminates either through the
closed gate or by reaching bComplete (marks accumulate across passes --
the loop tail re-enters the SCAN at 0x433a05 via je 0x433b96 WITHOUT
re-running the marked[] init).  Termination is guaranteed by design:
Peek default ret 0, SleepEx default ret 0, and the GetPlayerID sentinel
default 0x7FFFFFFF mean any miscounted rets list turns into a connected
unmarked player -> endless Sleep passes -> the 2M-instruction cap ->
ERROR (loud), never a silent pass.  The 'sleep-*' sets script real
Peek-FALSE -> SleepEx(60,FALSE) passes interleaved with Peek-TRUE ->
Fetch -> FindPlayerLocationByName -> ring enqueue passes.

Waivers (each verified against the listings, exe 0x433950..0x433bd4 vs
ours 0x6a8350..0x6a86xx):
 1. Closed arm returns 0, not the sibling's 0xFF: exe xor al,al at
    0x43399f (shared exit for gate-fail and mid-loop session close,
    0x433b90 je 0x43398e); ours returns FALSE through its scope-dtor
    path (mov al,0).  Pinned by the 'closed' set.
 2. Host read (FINDING, fixed): exe reads BYTE [chitin+0x10e0] into a
    stack local (0x4339a6..0x4339ac) and its `== -1` remap is DEAD --
    the byte is masked `and edx,0xff` (0x4339b6) BEFORE `cmp edx,-1`
    (0x4339bc), so edx <= 0xFF never equals 0xFFFFFFFF and the remap
    (0x4339c1 mov byte [esp+0x18],0) is unreachable.  Ours used to read
    the whole DWORD and map -1 -> 0 (live cmp/cmovne at 0x6a83b1..b4) --
    that map WAS the divergence: the old 'host-neg1' DIFF showed the exe
    polling (GetPlayerName of unmarked p0, m_bDisplayStale write) where
    ours completed.  Fixed to the same BYTE read with no map.
    'host-high-byte' (host=0x100) pins the byte-width read: both sides
    take the low byte 0x00, pre-mark player 0, complete on pass 1; an
    ours-side int read (or any live map) diverges.
    Kept divergence, UNDRIVEN: host byte 6..255 writes the exe's pre-mark
    out of bounds past its six-byte marked construct (0x4339e6 /
    0x433a00 -- stack corruption, UB; with byte 0xff p0 also stays
    unmarked so the exe would poll forever) while ours keeps the store
    in bounds (bytes 6..7 land in our 8-byte local, >= 8 trips the
    /sdl range check) -- no EQUAL is reachable by design, so no set
    drives it
    (same stance as c43a210's undriven host-OOB arm).  Real hosts are
    0..5 whenever a session is open.
 3. CString temp: BOTH sides construct before the gates (exe copies
    m_pchData from the empty-string static [0x8c1758] -> [esp+0x14] at
    0x433968..0x433973; ours calls the real default ctor
    ??0CString@@QAE@XZ at entry) and dtor it on every exit (exe closed
    arm 0x43398e..0x43399a and success 0x433bbb; ours same).  Ours-only
    ctor stub + both-side dtor stub, inline_ok=True (c43b1a0 waiver-3
    mechanism).
 4. Marked array: exe builds the 6-byte bSignalled construct with
    dword+word stores ('S' arm: dword zero + marked[host]=1 at
    0x4339d6..0x4339eb; non-'S' arm: 0x1010101 fill + marked[host]=0 at
    0x4339ed..0x433a00) and byte-indexed marks 0x4339e6/0x433a00/
    0x433a43; ours uses an 8-byte local (CNETWORK_MAX_PLAYERS + 2) and
    adds a bounds guard before the indexed store -- dormant under every
    driven value; a host byte >= 6 is waiver 2's undriven kept
    divergence (exe OOB write = UB).
 5. Message constants: exe reads image bytes [0x84cfbc]='S' (0x4339ce)
    and [0x84cfb8]/[0x84cfb9]=0x53 (Peek 0x433aaf..0x433ab6, Fetch
    0x433add..0x433ae5) and dword [0x85e670]=3 (0x433b21), all asserted
    orig-side; ours folds the 0x53/'S' literals (cmp BYTE PTR
    [ebp+0x8],0x53 at ours 0x6a83b7; push 0x53 at 0x6a8482..0x6a84a2)
    and really loads its ?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB static
    (asserted == 3 both sides).
 6. Callee stubs compared: GetPlayerID (exe 0x7a7220 / ours map) returns
    the per-set FLAT rets list (6 per pass; the sentinel default
    0x7FFFFFFF makes any undercount visible -- see termination note);
    GetPlayerName (0x7a7240) masks the &CString arg; Peek (0x7a81c0) and
    FindPlayerLocationByName (0x7a7360) script per-set rets lists (the
    sleep set drives multiple fetches, so fpl rets is a list).  this =
    g_pChitin+0x952 on both sides compared.
 7. FetchSpecificMessage (exe 0x7a8060 / ours map): exe passes &dwSize
    as a caller stack slot (lea ecx,[esp+0x1c] at 0x433aea) -- the
    callee's size write lands on stack and is dropped by keep(); ours
    passes a local dwSize.  Slot 4 masked (c4297c0 rule); the stub
    returns the planted payload block (rets [pay, pay] -- the sleep set
    fetches twice; same address both sides via BLK_LO discipline) and
    the read-out pMsg[3]/pMsg[4] ride the compared ring-enqueue writes.
 8. RemoveSignalsFromQueue stubbed COMPARED both sides (exe 0x433310 /
    ours map).  Arg order verified: exe pushes [esp+0x3c] then [esp+0x38]
    (0x433b9e..0x433ba7 -> arg1=signalType arg2=signalToWaitFor), ours
    pushes [ebp+0xc] then [ebp+0x8] -- same order; the complete sets pin
    the args per set (including 0x54/0x41 in 'nons-fetch').
 9. operator delete: exe 1-arg cdecl 0x7fc984 (push edi at 0x433b33
    still outstanding: the bl re-read mov bl,[esp+0x17] at 0x433b60 is
    at esp0-0x38, the add esp,4 comes AFTER at 0x433b64) vs ours 2-arg
    sized ??3@YAXPAXI@Z -- one stub name, per-side nargs, action 'free',
    inline_ok=True (c4297c0 rule).
10. Ring offsets: exe literals 0x28/0x29/0x2a/0x2b/0x43/0x5b (scan
    0x433a05..0x433a53, enqueue 0x433b21..0x433b58); ours asserted via
    layout.our_offsets(pdb,'CBaldurMessage') so layout drift fails
    loudly instead of silently missing the plants.
11. Modulo: exe signed idiv after inc (scan 0x433a48..0x433a4d, enqueue
    0x433b54..0x433b58); ours C % -- identical for driven non-negative
    values; 'fetch-wrap' (enqueue at end=23 -> 0, rescanned at the seam)
    and 'scan-wrap' (start 22 -> 23 -> 0 -> 1, stop at end 2) pin both
    wraps.
12. SleepEx: exe calls through IAT slot 0x84733C (call [0x84733c] at
    0x433b7d; stdcall callee-pops -- NO add esp,8 after) -> 'iat' stub,
    conv cdecl pop 8 (pop drives the esp correction, machine.py
    esp+4+pop).  Ours has NO SleepEx import: the call lands on the
    compat wrapper ?SleepEx@@YAIIH@Z (platform/clock.cpp, cdecl
    caller-pops, ours add esp,0x8 at 0x6a8527; internally kernel32
    Sleep, always returns 0) -> 'code' stub at the compat entry, pop 0.
    Args (60, FALSE) compared both sides.  The m_bDisplayStale write
    rides the compared chitin blob (waiver intro).
13. Ours' GetSessionOpen is a real call, exe inlines the byte test
    (waiver intro +0x1032): identical planted byte both sides -> same
    gate result; the getter body is 6 bytes mov al,[ecx+0x6e0]/ret,
    executed not stubbed.
14. Termination design (sets section): Peek default ret 0 + SleepEx
    default ret 0 + pid sentinel default -> any miscounted script
    loops to the 2M-instruction cap as ERROR, never a silent pass; the
    loop tail re-enters the scan without re-initializing marked[]
    (0x433b96 je 0x433a05), which the multi-pass sets rely on.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::WaitForSignal',
    'short': 'WaitForSignal',
    'exe': 0x433950,
    'ours': ('map', '?WaitForSignal@CBaldurMessage@@QAEEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x80,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',             # BOOLEAN: FALSE=0 (xor al,al), TRUE=1
    'image': [],                 # no image writes; blob stores -> state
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
        # SleepEx: exe IAT slot (stdcall callee-pops), ours compat wrapper
        'sleep': 0x84733C,
        'sleep_ours': ('map', '?SleepEx@@YAIIH@Z'),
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
                # sentinel: an undercounted rets list makes a player
                # connected-unmarked -> endless Sleep passes -> ERROR
                'default': {'ret': 0x7FFFFFFF},
                'rets': list(inp['pid'])})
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
                'default': {'ret': 0}, 'rets': [pay, pay]})
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByName',
                'kind': 'code', 'addr': a('fpl'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'rets': list(inp['locs'])})
    m.add_stub({'name': 'CBaldurMessage::RemoveSignalsFromQueue',
                'kind': 'code', 'addr': a('rsq'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'SleepEx', 'kind': 'iat' if side == 'orig'
                else 'code', 'addr': a('sleep'), 'conv': 'cdecl',
                # exe: stdcall callee-pops (no add esp,8 after the call);
                # ours: compat wrapper, caller-pops (add esp,0x8 in code)
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 0}})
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


# Every set terminates: closed gate, or bComplete within scripted passes
# (marks accumulate across passes; see waiver 14).  rets lists are sized
# to the exact call counts -- an undercount loops to ERROR by design.
W = dict(open=1, host=0, typ=0x53, dat=0x41, qsize=24, start=0, end=0,
         ring=[], pid=[1] * 6, peekrets=[0], locs=[], ptype=0x5a,
         pdata=0x5b)
SETS = {
    # gate -> FALSE, ret 0 (xor al,al -- NOT the sibling's 0xFF)
    'closed': dict(W, open=0),
    # non-'S' fill arm, all six disconnected -> complete, ret 1
    'complete-nosignal': dict(W, pid=[0] * 6, typ=0x54),
    # 'S' arm, host pre-marked at 2 and connected -> complete, ret 1
    # (a missing host pre-mark loops to ERROR by design)
    'host-marked-complete': dict(W, host=2, pid=[0, 0, 1, 0, 0, 0]),
    # host 0x100: exe reads the LOW byte 0x00 (dead -1 remap), ours the
    # same BYTE cast -> marked[0], p0 connected -> complete, ret 1
    # (an ours-side int read or live -1->0 map would diverge / trap)
    'host-high-byte': dict(W, host=0x100, pid=[1, 0, 0, 0, 0, 0]),
    # 6 passes: peek FALSE -> SleepEx x3 (passes 1,2,4), fetch/enqueue
    # x2 (passes 3,5: fpl 0 then 1, end 0->1->2), pass 6 scan marks
    # player 1 -> complete.  Pins sleep arm + accumulating marks + the
    # m_bDisplayStale write.
    'sleep-two-fetch': dict(W, host=2, pid=[1, 1, 0, 0, 0, 0] * 6,
                            peekrets=[0, 0, 1, 0, 1], locs=[0, 1],
                            ptype=0x53, pdata=0x41),
    # fetch/enqueue at end=23 wraps to 0; pass-2 scan marks the seam
    # entry -> complete.  Pins enqueue modulo wrap + rescanned marks.
    'fetch-wrap': dict(W, host=2, pid=[1, 0, 0, 0, 0, 0] * 2,
                       start=23, end=23, peekrets=[1], locs=[0],
                       ptype=0x53, pdata=0x41),
    # planted ring, scan walks 22,23,0,1 and stops at end=2; idx23 match
    # marks player 4 -> complete, no peek.  Pins scan modulo + stop-at-end.
    'scan-wrap': dict(W, host=2, pid=[0, 0, 0, 0, 1, 0], start=22, end=2,
                      ring=[(22, 1, 0x54, 0x41), (23, 4, 0x53, 0x41),
                            (0, 2, 0x53, 0x42), (1, 3, 0x54, 0x42)]),
    # non-'S' init (all marked except host 3), p3 connected-unmarked ->
    # peek TRUE -> fetch (payload type 0x54) -> enqueue from=3 -> pass-2
    # scan marks -> RemoveSignals(0x54,0x41), ret 1.
    'nons-fetch': dict(W, typ=0x54, host=3, pid=[0, 0, 0, 1, 0, 0] * 2,
                       peekrets=[1], locs=[3], ptype=0x54, pdata=0x41),
}
