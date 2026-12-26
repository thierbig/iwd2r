"""Case 0x7A5D00 -- CNetwork::CheckSessionStatus(BOOLEAN bInThreadLoop).

SP-reachable contract only.  The exe reads [this+0x6DC] into a local
(in_ECX[0x1b7], the session-desc-size slot) and gates the entire body
on m_bConnectionEstablished: `if ((char)in_ECX[0x1b8] != 1) return 1`
(0x7A5D00 entry).  Ours (src/CNetwork.cpp 1580) is the reduced SP
shape: `if (m_bConnectionEstablished != TRUE) return TRUE; return
TRUE;` -- the DirectPlay GetSessionDesc polling behind the gate is
gone by design.  Under ADR 0002 (docs/adr/0002-single-player-only.md)
the connection is never established, so the sets here plant
m_bConnectionEstablished = 0 and pin the return-1 on both
bInThreadLoop polarities.

SKIP-MP carve-out (body behind the gate, NOT driven, ours differs by
design): the exe polls the session description through the DirectPlay
interface ((*(code**)(*piVar5 + 0x58))(piVar5, 0, &local_4) behind the
this+0xF6A critical section, comparing -0x7788ffe2), grows the
this+0x6DC buffer with operator_new/operator_delete, and asserts via
CUtil::UtilAssert(0x164d, ...) when the buffer is empty.  All of that
requires a live network session ours intentionally never opens.

Stub contract: none -- the driven arm touches nothing but the TIB-based
SEH prologue (dropped stack/TIB lane, default --strict off) and
returns.

Plants: m_bConnectionEstablished via class_layout member offsets on
both sides (exe 0x6E0 per docs/evidence/7A5D00.md; never a pinned ours
offset).  bInThreadLoop rides a val block, both polarities.

Expected verdict: EQUAL per set, returns 'u8' (BOOLEAN; ours' MSVC
leaves upper eax dirty -- the spec masks to al).
"""
import struct

CASE = {
    'name': 'CNetwork::CheckSessionStatus',
    'short': 'connection-gated return-1 (SP-reachable arm; body SKIP-MP)',
    'exe': 0x7A5D00,
    'ours': ('map', '?CheckSessionStatus@CNetwork@@QAEEE@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionEstablished',),
    'field_mapped': False,
    'extra': {},
    'image': [],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    argblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bInThreadLoop', argblk, 4, 'val')])
    off = ctx['off'][side]['m_bConnectionEstablished']
    m.set_this(off, struct.pack('<B', 0))  # connection never established
    m.set_arg('bInThreadLoop', 0, struct.pack('<I', inp['loop']))
    return m


SETS = {
    'sp-loop0': dict(loop=0),
    'sp-loop1': dict(loop=1),
}
