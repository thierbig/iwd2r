"""Case 0x7A6960 -- CNetwork::CreatePlayer(INT& nErrorCode).

SP-reachable contract only.  The exe gates the body on two byte tests
(0x7A6960 entry): `(char)[this+0x6E0] != 1 || (char)[this+0x6F8] == 0
-> { [this+0x6F9] = 0; return 0 }` -- m_bConnectionEstablished /
m_bPlayerNameToMake, writing m_bPlayerCreated and LEAVING nErrorCode
untouched.  Ours (src/CNetwork.cpp 1760) gates identically:
`m_bConnectionEstablished != TRUE -> { m_bPlayerCreated = FALSE;
return FALSE; }` then `!m_bPlayerNameToMake ->` the same pair.  Under
ADR 0002 (docs/adr/0002-single-player-only.md) the connection is never
established, so the sets here pin the gate arms:

  sp         established = 0: both sides return at the FIRST gate --
             the arm SP actually exits on.
  name-gate  established = 1, nameToMake = 0: both sides fall past
             the first gate and return at the SECOND.  The path
             still touches nothing but the two byte tests -- no
             name scan, no slot work; established = 1 is planted
             purely to reach the second arm on both sides.

Both sets seed the nErrorCode cell with a marker: neither gate arm
may write it (the exe's own quirk of leaving nErrorCode untouched on
early-out, which ours reproduces), and the emu compares the cell.

SKIP-MP carve-out (body behind the gates, NOT driven, ours differs by
design -- src/CNetwork.cpp "DirectPlay is gone"): the exe's body does
the duplicate-name strcmp over the six name slots at this+0x736 /
connected flags at this+0x74E, copies m_sLocalPlayerName (this+0x6FE)
through CString_GetBuffer into a 0x100-byte stack buffer, scans the
first-free-slot flags at this+0x71A, and calls AddPlayerToList; its
OTHER arm, behind m_nServiceProvider != SERV_PROV_NULL (in_ECX[7]),
is the DirectPlay CreatePlayer call through the +0x18 vtable slot
with DPNAME/DPPLAYER_SERVERPLAYER and error codes 3/2.  Requires a
live network session ours intentionally never opens.

Stub contract: none -- the driven arms touch nothing but the TIB-based
SEH prologue (dropped stack/TIB lane, default --strict off) and
return.

Plants: member bytes via class_layout member offsets on both sides
(exe 0x6E0 / 0x6F8 / 0x6F9 per docs/evidence/7A6960.md; never a
pinned ours offset).  nErrorCode rides a ref block.

Expected verdict: EQUAL per set, returns 'u8' (BOOLEAN; ours' MSVC
leaves upper eax dirty -- the spec masks to al).
"""
import struct

CASE = {
    'name': 'CNetwork::CreatePlayer',
    'short': 'gate-arm early-outs (SP-reachable; body SKIP-MP)',
    'exe': 0x7A6960,
    'ours': ('map', '?CreatePlayer@CNetwork@@QAEEAAH@Z'),
    'convention': 'thiscall',
    'this_class': 'CNetwork',
    'this_size': 0xF82,
    'members': ('m_bConnectionEstablished', 'm_bPlayerCreated',
                'm_bPlayerNameToMake'),
    'field_mapped': False,
    'extra': {},
    'image': [],
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    errcell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nErrorCode', errcell, 4, 'ref')])
    if inp.get('namegate'):
        off_e = ctx['off'][side]['m_bConnectionEstablished']
        off_n = ctx['off'][side]['m_bPlayerNameToMake']
        m.set_this(off_e, struct.pack('<B', 1))
        m.set_this(off_n, struct.pack('<B', 0))
    # else sp: established stays 0 -> first gate fires on both sides
    m.set_arg('nErrorCode', 0, struct.pack('<I', 0xA1A2A3A4))
    return m


SETS = {
    'sp': {},
    'name-gate': dict(namegate=1),
}
