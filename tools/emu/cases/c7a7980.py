"""Case 0x7A7980 -- CNetwork::HandleSystemMessage(BYTE* pData, DWORD dwSize).

SP-reachable contract only: the switch dispatch skeleton.  The exe
reads *(DWORD*)pData and returns a constant for every message type
that has no session work: unknown types -> 0, 0x101 (DPSYS_HOST),
0x103 (DPSYS_SETPLAYERORGROUPNAME) and 0x104 (DPSYS_SETSESSIONDESC)
-> 1 (0x7A7980 decompile: the 0x101 fall-through, the 0x103/0x104
else-if, and the `return 0` default).  Ours (src/CNetwork.cpp 2207)
is the same switch with the same polarities (0x101/0x103/0x104 ->
TRUE, default -> FALSE).  The sets pin all four dispatch arms.

SKIP-MP carve-out (arms that need the removed transport, NOT driven,
ours differs by design per docs/adr/0002-single-player-only.md): the
3 (DPSYS_CREATEPLAYERORGROUP) and 5 (DPSYS_DESTROYPLAYERORGROUP)
arms build CStrings (CString_Format/SetAt of m_sJoinedGame/m_sDroppedGame)
and call AddPlayerToList/RemovePlayerFromList + CreateCopyMessage +
CNetworkWindow::AddToIncomingQueue; the 0x31 (DPSYS_SESSIONLOST) arm
calls the g_pChitin vtable +0x74 slot, SleepEx(1000, FALSE) and
conditionally OnCloseSession.  All arrive only from the DirectPlay
transport layer (exe caller CNetwork::ThreadLoop 0x7A75B0), which
iwd2r removed; the notes in docs/evidence/7A7980.md record the same
carve-out for the read-only evidence.

Stub contract: none -- the driven arms read the message-type dword
through a ref block and return.

Plants: the message type rides a ref block; dwSize rides a val block.
No member plants (the driven arms touch no CNetwork state).

Expected verdict: EQUAL per set, returns 'u8' (BOOLEAN; ours' MSVC
leaves upper eax dirty -- the spec masks to al).
"""
import struct

CASE = {
    'name': 'CNetwork::HandleSystemMessage',
    'short': 'switch dispatch arms (SP-reachable; session arms SKIP-MP)',
    'exe': 0x7A7980,
    'ours': ('map', '?HandleSystemMessage@CNetwork@@QAEEPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'image': [],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    msg = blk_alloc(4)
    sizeblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', msg, 4, 'ref'), ('dwSize', sizeblk, 4, 'val')])
    m.uc.mem_write(msg, struct.pack('<I', inp['type']))
    m.set_arg('dwSize', 0, struct.pack('<I', 4))
    return m


SETS = {
    'unknown7': dict(type=7),
    'host0x101': dict(type=0x101),
    'setname0x103': dict(type=0x103),
    'setdesc0x104': dict(type=0x104),
}
