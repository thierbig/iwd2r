"""Case 0x7A6F80 -- CNetwork::EnumeratePlayers(BOOLEAN bProtectList).

SP-reachable contract only.  The exe gates the entire body on
m_bConnectionEstablished: 0x7a6f9c `mov al,[esi+0x6e0]`, 0x7a6fa2
`test al,al`, 0x7a6fa4 `je 0x7a7145` (epilogue, ret 4) -- no write, no
call.  Under ADR 0002 (the game ships single-player only; the null
service provider is the only provider ever created) the connection is
never established, so every set here plants m_bConnectionEstablished = 0
and pins the early-out on both bProtectList arms.

SKIP-MP carve-out (body behind the gate, NOT driven, ours differs by
design -- src/CNetwork.cpp "DirectPlay is gone"): the exe locks the
player-list CRITICAL_SECTION (call [0x8472cc] EnterCriticalSection /
[0x8472c8] LeaveCriticalSection on this+0xF6A), invokes the DirectPlay
EnumPlayers virtual (0x7a702f `call [edx+0x30]`, callback 0x7a7510,
m_lpDirectPlay-based), and announces dropped players when bProtectList==1
(0x7a7044-0x7a713f: CString_Format 0x7faee8 " %s: %s", CString_SetAt
0x7fd114, RemovePlayerFromList 0x7a6ea0, CreateCopyMessage 0x7a7df0,
CNetworkWindow::AddToIncomingQueue 0x7a1f50 for each m_pPlayerID[i] != 0
whose m_pbPlayerEnumerateFlag[i] stayed clear).  All of that requires a
live network session (IDs nonzero is impossible in play) and a DirectPlay
object ours intentionally has no equivalent of.

Stub contract: none -- the driven arm touches nothing but the TIB-based
SEH prologue (dropped stack/TIB lane, default --strict off) and returns.

Plants: m_bConnectionEstablished via class_layout member offsets on both
sides (exe 0x6E0 per src/CNetwork.h /* 06E0 */; never a pinned ours
offset).  bProtectList rides a val block, both polarities.

Expected verdict: EQUAL per set, returns 'void'.
"""
import struct

CASE = {
    'name': 'CNetwork::EnumeratePlayers',
    'short': 'connection-gated early-out (SP-reachable arm; body SKIP-MP)',
    'exe': 0x7A6F80,
    'ours': ('map', '?EnumeratePlayers@CNetwork@@QAEXE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionEstablished',),
    'field_mapped': False,
    'extra': {},
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    prtblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bProtectList', prtblk, 4, 'val')])
    off = ctx['off'][side]['m_bConnectionEstablished']
    m.set_this(off, struct.pack('<B', 0))  # connection never established
    m.set_arg('bProtectList', 0, struct.pack('<B', inp['protect']))
    return m


SETS = {
    'sp-protect0': dict(protect=0),
    'sp-protect1': dict(protect=1),
}
