"""0x514CB0 CMessage103::Run(void) -- virtual void, __thiscall.

Evidence docs/evidence/514CB0.md; read from the vanilla disassembly
(0x514CB0-0x514D40).

Shape: the whole body is gated on the host flag --
    if (BYTE [chitin+0x1033] == 1) {         (CChitin::cNetwork.m_bIsHost)
        pGame = [chitin+0x1C54];              (GetObjectGame, exe-inlined)
        if (pGame == 0) UtilAssert(0x7769, "pGame != NULL");
        if ((int)[this+0x12] < -1 || (int)[this+0x12] > 5)
            UtilAssert(0x776c, portrait slot range);   (MAX_CHARACTERS = 6)
        CMultiplayerSettings::sub_518580([this+0xE], [this+0x12]);
    }
otherwise a no-op.

ours matches statement for statement.  The seam differences are the
accessors: ours calls CNetwork::GetSessionHosting, CChitin::GetObjectGame
and CInfGame::GetMultiplayerSettings for real on the planted blobs,
while the exe inlines [chitin]+0x1033 / [chitin]+0x1C54 and the
CMultiplayerSettings receiver (game+0x1BB2 -- pinned by static_assert on
both sides).  The host flag is read through a SECOND chitin-holding
global on each side (exe DAT_008cf6d8 = g_pChitin, ours' extern
g_pChitin), planted alongside g_pBaldurChitin (0x8CF6DC).

Stubs: CMultiplayerSettings::sub_518580 thiscall nargs 2 pop 8 with the
receiver masked (each side's own game+0x1BB2); the two stack args are
compared in full (PLAYER_ID is DWORD @+0xE, slot INT @+0x12 -- no
sub-dword push garbage).  UtilAssert cdecl noreturn (never fires in
these sets -- an assert-firing set aborts the machine, so the two
assert sites stay covered by the parity asm column instead).  The this
object is seeded 0x66s so a wrong field offset reads 0x66666666 and
lands RED on the arg compare.

MEASURED (build 484d2c3c9 +1, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe; ours identical, pack(2) fix)
HOSTING_ORIG = 0x1033       # BYTE CChitin::cNetwork.m_bIsHost (exe)

CASE = {
    'name': 'CMessage103::Run',
    'short': 'CMessage103::Run',
    'exe': 0x514CB0,
    'ours': 'CMessage103::Run',
    'convention': 'thiscall',
    'this_class': 'CMessage103',
    'this_size': 0x16,
    'members': ('m_idPlayer', 'm_nCharacterPortraitSlotNumber'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin2_orig': 0x8CF6D8,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'chitin2_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'sub_orig': 0x518580,
              'sub_ours': ('map', '?sub_518580@CMultiplayerSettings@@QAEXIH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        net = layout.our_offsets(pdb, 'CNetwork')
        chitin_game = ch['m_pObjectGame'][0]
        # ours' Run reads the host flag through g_pChitin (CChitin*, same
        # blob at runtime): cNetwork member + CNetwork::m_bIsHost
        chitin_host = ch['cNetwork'][0] + net['m_bIsHost'][0]
    else:
        chitin_game, chitin_host = CHITIN_GAME_ORIG, HOSTING_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x16)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x2200)     # covers m_multiplayerSettings at 0x1BB2
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x16, [])
    m.set_this(0, b'\x66' * 0x16)
    m.set_this(ctx['off'][side]['m_idPlayer'],
               struct.pack('<I', inp['playerId']))
    m.set_this(ctx['off'][side]['m_nCharacterPortraitSlotNumber'],
               struct.pack('<i', inp['portrait']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(chitin + chitin_host, struct.pack('<B', inp['hosting']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(addrs['chitin2_' + side], struct.pack('<I', chitin))
    m.add_stub({'name': 'CMultiplayerSettings::sub_518580', 'kind': 'code',
                'addr': addrs['sub_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'arg_masks': [0, None, None]})   # receiver game+0x1BB2 per side
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # hosting off: body is a no-op, sub_518580 never called on either side
    's1-host-off': dict(hosting=0, playerId=0x1234, portrait=2),
    # hosting on, slot -1 (range floor): assert passes, sub called, args compare
    's2-host-on-min': dict(hosting=1, playerId=0x89ABCDEF, portrait=-1),
    # hosting on, slot 5 (range ceiling)
    's3-host-on-max': dict(hosting=1, playerId=0xFFFFFFFE, portrait=5),
}
