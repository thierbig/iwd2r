"""Case 0x7A7BF0 -- CNetwork::AddMessageToWindow(PLAYER_ID, DWORD, BYTE*, DWORD).

SP-reachable contract only: the invalid-recipient arm.  The exe inlines
the recipient lookup as a scan of the six connected-flag ints at
this+0x74E for idTo (0x7A7BF0 decompile: `if (*piVar5 == param_1)
iVar6 = iVar2`, last match wins, no break); no match -> -1 ->
CUtil::UtilAssert(0x2093, __FILE__, "FALSE", func) -> return.  Ours
(src/CNetwork.cpp 2291) calls FindPlayerLocationByID(idTo, TRUE),
which for a nonzero id scans m_pPlayerID and returns -1 on no match ->
UTIL_ASSERT_MSG(FALSE, ...) -> return.  The set plants idTo = 0xDEAD
over a zeroed CNetwork, so BOTH sides take the miss arm and stop at
their UtilAssert (stubbed noreturn on both sides, c6b5910 precedent,
arg contents unchecked).

Known deliberate divergence, NOT driven (carve-out note): ours guards
`if (playerID == 0) return -1` in FindPlayerLocationByID, but the
exe's inline scan has no such guard -- for idTo == 0 the exe MATCHES
every zeroed connected-flag slot (last match wins -> index 5) and
would walk into the packet path while ours asserts.  The driven set
uses 0xDEAD precisely so both sides take the miss arm; idTo == 0
stays undriven.

SKIP-MP carve-out (packet path behind the found arm, NOT driven, ours
differs by design per docs/adr/0002-single-player-only.md): the exe
splits dwSize into 0x400-sized packets, calls
CNetwork::CreateCopyMessage per packet, Enter/LeaveCriticalSection on
the critical section at g_pChitin+0x18A4, operator_new(0x10) a
CNETWORKWINDOW_QUEUEENTRY, and CPtrList_AddTail into
m_pSlidingWindow[nPlayer].m_lQueueOutgoingMessages (VC6 CPtrList vs
ours std::list -- the BLOCKED-LAYOUT family from task 162).  Requires
a live session player list ours intentionally never has.

Stub contract: CUtil::UtilAssert plain noreturn stub on both sides
(exe 0x780C00, ours ?UtilAssert@CUtil@@SAXHPBD00@Z per c6b5910);
nothing else -- the driven arm touches no memory.

Plants: idTo rides a val block (0xDEAD); pData rides a ref block
(unread in the miss arm); dwFlags/dwSize ride val blocks.

Expected verdict: EQUAL, returns 'void' (the exe stops inside the
noreturn assert stub; ours does the same on its own UtilAssert).
"""
import struct

CASE = {
    'name': 'CNetwork::AddMessageToWindow',
    'short': 'invalid-recipient assert arm (SP-reachable; packet path SKIP-MP)',
    'exe': 0x7A7BF0,
    'ours': ('map', '?AddMessageToWindow@CNetwork@@QAEXIIPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'image': [],
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    datablk = blk_alloc(4)
    idblk = blk_alloc(4)
    flagsblk = blk_alloc(4)
    sizeblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('idTo', idblk, 4, 'val'), ('dwFlags', flagsblk, 4, 'val'),
                 ('pData', datablk, 4, 'ref'), ('dwSize', sizeblk, 4, 'val')])
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})
    m.set_arg('idTo', 0, struct.pack('<I', 0xDEAD))
    m.set_arg('dwFlags', 0, struct.pack('<I', 0))
    m.set_arg('dwSize', 0, struct.pack('<I', 0x10))
    return m


SETS = {
    'bad-id': {},
}
