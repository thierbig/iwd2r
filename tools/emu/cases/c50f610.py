"""0x50F610 CMessageStaticStart::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, 0, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (no ReleaseShare;
      exe 0x50F68D cmp ax,0 / 0x50F697 mov [dwSize],0 / 0x50F69E ret 8)
    wire[0:4]   = pObject->m_remotePlayerID;           (pobj+0x62 both sides)
    wire[4:8]   = pObject->m_remoteObjectID;           (pobj+0x66 both)
    ReleaseShare(m_targetId, 0, -1);
    *dwSize = 9;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (never fires)
    wire[8] = m_bStart;                                (BYTE this+0xC both)
    // NOTE: Missing trailing guard -- nothing writes past 9.

Evidence 50F610.md.  Marshal chassis is c50af60 (CMessageSpawnPtSpawn::
MarshalMessage, committed passing): same GetShare retry loop, same chitin->
game->array walk, same pobj remote-id pair, same wire/dwSize ref args, and
the same miss -> *dwSize = 0 early return.  Payload differs only: 9 bytes =
remote id pair + the BOOLEAN m_bStart.

FINDING (fixed in src): ours' recovered source had a miss path that
CONTINUED (remotePlayerID = 0, remoteObjectID = INVALID_INDEX, *dwSize = 9,
full wire write).  The exe early-returns with *dwSize = 0 and writes
nothing (0x50F690 jne 0x50f692 -> 0x50F697 store-0 -> 0x50F69E ret 8);
siblings StartFollow (0x50EEE0) / StartScroll (0x50F100) / SpawnPtSpawn
(0x50AF60) share that shape and ours matches them.  The case's miss sets
(set2/set5) pin the early return; no UB involved -- ours' INVALID_INDEX
fill was dead data the exe never emits.

this is 0x10 on both sides: CMessage head (vptr 0, m_targetId 4,
m_sourceId 8) + BOOLEAN m_bStart at 0xC (header comment; ours PDB agrees).
field_mapped resolves m_targetId / m_bStart per side live.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (c50af60 constants).  ours side:
# resolved live from the build's PDB in build() so future layout moves
# self-heal (c467a80 pattern).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}
THIS_SIZE = 0x10

CASE = {
    'name': 'CMessageStaticStart::MarshalMessage',
    'short': 'CMessageStaticStart::Marshal',
    'exe': 0x50F610,
    'ours': 'CMessageStaticStart::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageStaticStart',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_bStart'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getarr_ours': ('map',
                              '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = CHITIN_GAME_ORIG, GAME_ARRAY_ORIG
        game_shift = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    ppdata = blk_alloc(0x100)                # wire buffer, 9 bytes payload
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('ppData', ppdata, 0x100, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    m.set_this(off(ctx, side, 'm_targetId'), struct.pack('<i', inp['targetId']))
    m.set_this(off(ctx, side, 'm_bStart'), bytes([inp['bStart']]))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(ppdata + 8, b'\0' * 0x18)   # deterministic wire bytes
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + GAME_ARRAY_ORIG, struct.pack('<I', 0))  # count
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = list(inp['retry'])   # DENIED(5)/SHARED(4) once, then hit
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # vanilla inlines the chitin->game / game->array walks; our build
        # has done too (c50af60 runs bare), but keep inline_ok accessors so
        # a future non-inlined build still drives clean.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side + game_array}})
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # hit: full 9-byte wire = remote id pair + bStart=1
    'set1-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     bStart=1, hit=True, retry=[]),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      bStart=1, hit=False, retry=[]),
    # DENIED once then SUCCESS (do-while loops on rc==5)
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, bStart=0,
                              hit=True, retry=[5]),
    # SHARED once then SUCCESS (the second do-while arm, rc==4)
    'set4-retry-shared': dict(targetId=0x55, playerId=-5, objectId=0x7F001,
                              bStart=1, hit=True, retry=[4]),
    # second miss (rc==2 with a different target id): still *dwSize = 0
    'set5-miss-zero': dict(targetId=0, playerId=0, objectId=-1,
                           bStart=0, hit=False, retry=[]),
}
