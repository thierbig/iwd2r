"""Case 0x7A2590 -- CNetworkWindow::FrameSend(BYTE uKind, WORD nFrame).

exe: this+0x88, `ret 8`, kind in [esp+8] -> bl.  Arms (CNetworkWindow
member offsets per class_layout; queue-entry pData/dwSize at
m_pOutgoingBuffers+8/+0xC per the src/CNetwork.h:93-94 static_asserts,
entry base +0xE):

  kind != 0   operator new[](dword_85E698 == 10) 0x7a25ac, pData = result,
              dwSize = edi = 10, `mov byte [esi+5],0`.
  kind == 0   borrow m_pOutgoingBuffers[0]; pData NULL ->
              UTIL_ASSERT_MSG 0x7a2745 "FrameSend:: Null Message!\\n"
              ("FALSE" 0x8a636c, ChNetwork.cpp 0x8ba6a8, line 0x391).
  header      0x7a25d9-0x7a2606: [0]=kind, [1]=nFrame>>8, [2]=nFrame&0xFF,
              [3]=((WORD)(m_nFrameExpected-1))>>8, [4]=low byte (the exe
              decrement-wraps via add 0xffff/and 0x8000ffff/jns/dec/or/inc).
  CRC         gate `cmp edi,0xa` 0x7a2603; dwSize >= 10: zero [6..9] then
              big-endian CRC32 over dwSize bytes through the shared table
              CChitin::cNetwork.m_dwCRC32 (loop 0x7a2632-0x7a2654, table
              reads `mov edx,[ebx+edx*4+0xb52]` with ebx = g_pChitin+0x952;
              byte stores [esi+6..9] 0x7a265e-0x7a2672).
  kind == 2   m_bNoNak = FALSE 0x7a267f.
  idTo        0x7a2688-0x7a26a2 (exe inlines CNetwork::GetPlayerID):
              m_pbPlayerVisible[pnum] (cNetwork+0x766) -> m_pPlayerID[pnum]
              (cNetwork+0x74E) when visible, else 0.
  send        0x7a26d6 `call dword ptr [ecx+0x68]` on the interface pointer
              stored at cNetwork+0 -- a COM stdcall Send(this=idTo? no:
              push eax = DP interface last, args idFrom=m_idLocalPlayer
              (cNetwork+0x6FA), idTo, 0, pData, dwSize), inside the
              player-list CRITICAL_SECTION pair 0x7a26b8/0x7a26e4 (the CS
              object at cNetwork+0xF6A).
  kind == 0   m_pbTimeOutSet[0] = TRUE, m_pnTimeOut[0] = GetTickCount() +
              m_nPacketTimeout, clamped against MAX_TIMEOUT_TICK_COUNT
              (dword_85E644 == 0xFFFFFBFF, src/CNetwork.cpp:47) -> 0
              0x7a26f8-0x7a2719; else arm delete[] 0x7a271a.
  tail        m_bAckTimerSet = FALSE 0x7a2722, then the exe inlines
              SetNoMessageTimeout 0x7a2726-0x7a2735: two GetTickCount
              calls, +0xC8 addend == DEFAULT_SENDPACKET_TIMEOUT 200
              (src/CNetwork.cpp:11), store m_nNoMessageTimeout (+0x84,
              static_assert cites 0x7A1EE1).

ADR 0002 carve-out: FrameSend's callers (CNetworkWindow::ThreadLoop /
SlidingWindowTimeouts) are multiplayer-only and unreachable in play, and
the DirectPlay COM Send it makes has no counterpart in ours by design
(src/CNetwork.cpp:412-413 keeps the CS pair but drops the Send between
the calls).  The body itself is fully deterministic, so it is driven here and
the exe-side Send is stubbed exe-only with inline_ok (excluded from the
call-stream comparison, ours-side c534c10 rule) rather than skipped --
every set still proves the header, CRC, timeout and teardown writes.

Stub contract (both sides unless noted): GetTickCount rets 0x1234
(kind 0 sets call it 3x -- timeout arm + two in the SetNoMessageTimeout
tail, kind 1/2 2x; 0x1234+0xC8 == 0x12FC keeps the tail's DWORD_MAX clamp
dead, matching the exe's equal-tick behaviour); Enter/LeaveCriticalSection
plain (arg is the planted cNetwork+0xF6A, identical both sides) --
exe-side kind iat (exe calls the IAT slots directly), ours-side kind
code on the iwd2r_platform wrapper entries (see build()); operator
new[]/delete bump_new/free (c428ad0 rule; ours' new[] resolves to
??_U@YAPAXI@Z, ours' delete to the sized ??3@YAXPAXI@Z with the second
slot masked, exe's to 0x7FC984); CUtil::UtilAssert 0x780C00
noreturn on both sides (c4022e0 rule) with all four args masked (exe line
913 vs ours' __LINE__, string VAs per image).  exe-only: IDirectPlay4A::Send
stdcall 6 args pop 24, inline_ok.

Plants (identical bytes both sides, c405e00/c470f10 style): g_pChitin ->
blk_alloc'd chitin; cNetwork at chitin+0x952 (static_assert
src/CChitin.h:295); DirectPlay chain cn+0 -> dpobj -> dpvt, dpvt+0x68 ->
Send thunk; CRC32 table (poly 0xEDB88320) at cn+0xB52; m_pPlayerID[pnum]
= 0x517 at cn+0x74E, m_pbPlayerVisible[pnum] at cn+0x766,
m_idLocalPlayer = 0x11 at cn+0x6FA.  Set inputs drive kind/nFrame args,
m_nPlayerNumber, m_nFrameExpected, m_bNoNak, m_nPacketTimeout and the
borrowed entry's pData (0 for the assert arm, else a 24-byte pattern
block) / dwSize (24, 10 -- CRC boundary -- or 6, below it).

Expected verdict: EQUAL per set; the null-pData set terminates at
UtilAssert on both sides.  returns 'void'.
"""
import struct

CASE = {
    'name': 'CNetworkWindow::FrameSend',
    'short': 'frame header+CRC+timeout arms; DirectPlay Send exe-only (ADR 0002)',
    'exe': 0x7A2590,
    'ours': ('map', '?FrameSend@CNetworkWindow@@QAEXEG@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetworkWindow',
    'this_size': 0x88,
    'members': ('m_nPlayerNumber', 'm_nFrameExpected', 'm_pOutgoingBuffers',
                'm_pbTimeOutSet', 'm_pnTimeOut', 'm_bNoNak',
                'm_nPacketTimeout', 'm_bAckTimerSet', 'm_nNoMessageTimeout'),
    'field_mapped': False,
    'extra': {
        'gtc_orig': 0x847300, 'gtc_ours': ('map', '?GetTickCount@@YAIXZ'),
        'ecs_orig': 0x8472CC,
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'nw_orig': 0x7FC95B, 'nw_ours': ('map', '??_U@YAPAXI@Z'),
        'dl_orig': 0x7FC984, 'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'ua_orig': 0x780C00, 'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'gch_orig': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    kindblk = blk_alloc(4)
    nfrblk = blk_alloc(4)
    datablk = blk_alloc(32)
    chitin = blk_alloc(0x1900)  # 0x952 + CRC table 0xB52+0x400 = 0x18A4 end
    dpobj = blk_alloc(8)
    dpvt = blk_alloc(0x80)

    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'],
                [('kind', kindblk, 4, 'val'), ('nFrame', nfrblk, 4, 'val')])
    m.set_arg('kind', 0, struct.pack('<B', inp['kind']))
    m.set_arg('nFrame', 0, struct.pack('<H', inp['nframe']))

    off = ctx['off'][side]
    m.set_this(off['m_nPlayerNumber'], struct.pack('<B', inp['pnum']))
    m.set_this(off['m_nFrameExpected'], struct.pack('<H', inp['nfe']))
    m.set_this(off['m_bNoNak'], struct.pack('<B', inp.get('nak', 0)))
    m.set_this(off['m_nPacketTimeout'], struct.pack('<I', inp['timeout']))
    pob = off['m_pOutgoingBuffers']
    if inp['kind'] == 0 and not inp.get('nulldata'):
        m.uc.mem_write(datablk, bytes((i * 7 + 3) & 0xFF for i in range(32)))
        m.set_this(pob + 8, struct.pack('<I', datablk))
        m.set_this(pob + 0xC, struct.pack('<I', inp['dwsize']))
    else:
        m.set_this(pob + 8, struct.pack('<I', 0))
        m.set_this(pob + 0xC, struct.pack('<I', 0))

    # chitin side-plant; cNetwork members cited in the docstring
    cn = chitin + 0x952
    m.uc.mem_write(addrs['gch_ours' if side == 'ours' else 'gch_orig'],
                   struct.pack('<I', chitin))
    send_t = STUB_PAGE + 0x40
    m.uc.mem_write(dpvt + 0x68, struct.pack('<I', send_t))
    m.uc.mem_write(dpobj, struct.pack('<I', dpvt))
    m.uc.mem_write(cn, struct.pack('<I', dpobj))
    tbl = []
    for n in range(256):
        c = n
        for _ in range(8):
            c = ((c >> 1) ^ 0xEDB88320) if c & 1 else (c >> 1)
        tbl.append(c)
    m.uc.mem_write(cn + 0xB52, struct.pack('<256I', *tbl))
    m.uc.mem_write(cn + 0x74E + 4 * inp['pnum'], struct.pack('<I', 0x517))
    m.uc.mem_write(cn + 0x766 + inp['pnum'], struct.pack('<B', inp['visible']))
    m.uc.mem_write(cn + 0x6FA, struct.pack('<I', 0x11))

    def a(key):
        return addrs[key + '_ours'] if side == 'ours' else addrs[key + '_orig']

    # ours resolves the Win32 sync/time imports through iwd2r_platform
    # wrappers (threads.obj ?EnterCriticalSection@@YAX..., clock.obj
    # ?GetTickCount@@YAIXZ): patch the wrapper ENTRIES (kind code).  An
    # ('import', ...) IAT patch never fires here -- the frame calls the
    # wrapper first and the wrapper's inner jmp [slot] reads an
    # unbound slot (jumped into image garbage at 0xc37a60).  The exe
    # calls the IAT slots directly (0x7a26b8/0x7a26e4/0x7a26fc), so it
    # keeps kind iat.
    sync_kind = 'code' if side == 'ours' else 'iat'
    # ours' teardown is the sized scalar delete ??3@YAXPAXI@Z (src/
    # CNetwork.cpp:422 `delete pData`), the exe's VC6 call passes one
    # arg; nargs 2 + mask on BOTH sides makes both records (ptr, 0).
    for spec in (
        {'name': 'GetTickCount', 'kind': sync_kind, 'addr': a('gtc'),
         'conv': 'stdcall', 'nargs': 0, 'pop': 0, 'rets': [0x1234] * 8},
        {'name': 'EnterCriticalSection', 'kind': sync_kind, 'addr': a('ecs'),
         'conv': 'stdcall', 'nargs': 1, 'pop': 4},
        {'name': 'LeaveCriticalSection', 'kind': sync_kind, 'addr': a('lcs'),
         'conv': 'stdcall', 'nargs': 1, 'pop': 4},
        {'name': 'operator_new[]', 'kind': 'code', 'addr': a('nw'),
         'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'bump_new'},
        {'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
         'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': 'free',
         'arg_masks': [None, 0]},
        {'name': 'CUtil::UtilAssert', 'kind': 'code', 'addr': a('ua'),
         'conv': 'cdecl', 'nargs': 4, 'pop': 16,
         'arg_masks': [0, 0, 0, 0], 'noreturn': True},
    ):
        m.add_stub(spec)
    if side != 'ours':
        m.add_stub({'name': 'IDirectPlay4A::Send', 'kind': 'code',
                    'addr': send_t, 'conv': 'stdcall', 'nargs': 6,
                    'pop': 24, 'rets': [0], 'inline_ok': True})
    return m


SETS = {
    'k0-crc24': dict(kind=0, nframe=0x1234, nfe=0x0801, pnum=0, visible=1,
                     dwsize=24, timeout=0x64),
    'k0-small6': dict(kind=0, nframe=0x0007, nfe=0x0100, pnum=1, visible=1,
                      dwsize=6, timeout=0x64),
    'k0-crc10-clamp': dict(kind=0, nframe=0xFFFF, nfe=0xFFFF, pnum=2,
                           visible=1, dwsize=10, timeout=0xFFFFE9CC),
    'k0-nullassert': dict(kind=0, nframe=0x0001, nfe=0x0002, pnum=0,
                          visible=1, dwsize=24, timeout=0x64, nulldata=1),
    'k1-alloc-crc10': dict(kind=1, nframe=0x0100, nfe=0x0201, pnum=0,
                           visible=1, timeout=0x64),
    'k1-invisible': dict(kind=1, nframe=0x0101, nfe=0x0202, pnum=1,
                         visible=0, timeout=0x64),
    'k1-wrap-ffff': dict(kind=1, nframe=0x8000, nfe=0x0000, pnum=2,
                         visible=1, timeout=0x64),
    'k2-nak-clear': dict(kind=2, nframe=0x0400, nfe=0x0400, pnum=3,
                         visible=1, timeout=0x64, nak=1),
    'k2-invisible': dict(kind=2, nframe=0x0401, nfe=0x0000, pnum=5,
                         visible=0, timeout=0x64),
}
