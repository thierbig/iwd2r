"""Case 0x7A5A60 -- CNetwork::OnCloseSession(void).

SP-reachable contract only.  The exe gates the entire body on
m_bConnectionEstablished: (char)[this+0x6E0] != 0 (in_ECX[0x1b8]);
with the flag clear the function returns immediately -- no write, no
call.  Ours (src/CNetwork.cpp 1501) gates identically:
`if (!m_bConnectionEstablished) return;`.  Under ADR 0002
(docs/adr/0002-single-player-only.md) the connection is never
established, so the set here plants m_bConnectionEstablished = 0 and
pins the early-out.

SKIP-MP carve-out (body behind the gate, NOT driven, ours differs by
design -- src/CNetwork.cpp "DirectPlay is gone"): the exe destroys the
local player through the DirectPlay interface ((*(code**)(*g_pChitin
DAT_008cf6d8 + 0x78))(), DestroyPlayer via this+0xF6A critical
section), clears the 6 system-window CString slots and the 40
player-list slots, and nulls the session fields (this+0x121..0x732).
All of that requires a live network session ours intentionally never
opens.  The in-tree test pins the SP readout (tests/test_network.cpp).

Stub contract: none -- the driven arm touches nothing but the TIB-based
SEH prologue (dropped stack/TIB lane, default --strict off) and
returns.

Plants: m_bConnectionEstablished via class_layout member offsets on
both sides (exe 0x6E0 per docs/evidence/7A5A60.md; never a pinned ours
offset).

Expected verdict: EQUAL per set, returns 'void'.
"""
import struct

CASE = {
    'name': 'CNetwork::OnCloseSession',
    'short': 'connection-gated early-out (SP-reachable arm; body SKIP-MP)',
    'exe': 0x7A5A60,
    'ours': ('map', '?OnCloseSession@CNetwork@@QAEXXZ'),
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
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]['m_bConnectionEstablished']
    m.set_this(off, struct.pack('<B', 0))  # connection never established
    return m


SETS = {
    'sp': {},
}
