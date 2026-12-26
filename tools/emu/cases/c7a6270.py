"""Case 0x7A6270 -- CNetwork::HostNewSession(void).

SP-reachable contract only.  The exe gates the entire body on three
BYTE tests (0x7A6270 entry, verified in the exe disassembly):
`cmp byte [this+0x9C],1 jne ret` / `test byte [this+0x6E0] jne ret` /
`test byte [this+0x67A] je ret` -- m_bConnectionInitialized /
m_bConnectionEstablished / m_bSessionNameToMake; a gate fires only
when its condition FAILS (initialized != 1, established != 0,
nameToMake == 0).  Ours (src/CNetwork.cpp 1636) gates identically in
the same order: initialized != TRUE / established / !sessionNameToMake
-> FALSE.  Under ADR 0002 (docs/adr/0002-single-player-only.md) the
connection is never established, so the sets here pin the early-outs:

  gate1  this left zeroed: initialized reads 0 != 1, both sides
         return at their FIRST condition -- the arm SP actually
         exits on (no DirectPlay state anywhere).
  gate2  initialized = 1, established = 0, nameToMake = 0: both
         sides fall past the first two gates and return at the
         THIRD condition (no pending session name).  The path
         still touches nothing but the three byte tests -- no
         DirectPlay call, no session-desc work; initialized = 1 is
         planted purely to reach the third arm on both sides.

SKIP-MP carve-out (body behind the gates, NOT driven, ours differs by
design -- src/CNetwork.cpp "DirectPlay is gone"): the exe fills the
0x50-byte session-desc block at this+0x688 (guid, dwMax/dwCurrent
players, session name from m_sSessionName), calls the DirectPlay Open
virtual through DAT_008cf6d8, and on success flips
m_bConnectionEstablished/m_bIsHost and announces via
OnMultiplayerSessionOpen.  Requires a live network session ours
intentionally never opens.

Stub contract: none -- the driven arms touch nothing but the TIB-based
SEH prologue (dropped stack/TIB lane, default --strict off) and return.

Plants: member bytes via class_layout member offsets on both sides
(exe 0x9C / 0x6E0 / 0x67A per docs/evidence/7A6270.md; never a pinned
ours offset).

Expected verdict: EQUAL per set, returns 'u8' (BOOLEAN; ours' MSVC
leaves upper eax dirty -- the spec masks to al).
"""
import struct

CASE = {
    'name': 'CNetwork::HostNewSession',
    'short': 'triple-gated early-out (SP-reachable arms; body SKIP-MP)',
    'exe': 0x7A6270,
    'ours': ('map', '?HostNewSession@CNetwork@@QAEEXZ'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionInitialized', 'm_bConnectionEstablished',
                'm_bSessionNameToMake'),
    'field_mapped': False,
    'extra': {},
    'image': [],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    if inp.get('gate2'):
        off_i = ctx['off'][side]['m_bConnectionInitialized']
        off_e = ctx['off'][side]['m_bConnectionEstablished']
        off_n = ctx['off'][side]['m_bSessionNameToMake']
        m.set_this(off_i, struct.pack('<B', 1))
        m.set_this(off_e, struct.pack('<B', 0))
        m.set_this(off_n, struct.pack('<B', 0))
    else:
        pass                       # gate1: this stays zeroed (0 != 1 -> first gate)
    return m


SETS = {
    'gate1': {},
    'gate2': dict(gate2=1),
}
