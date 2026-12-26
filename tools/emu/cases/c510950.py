"""0x510950 CMessageUnlock::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                    (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;        (a .data constant: 3)
    playerId = *(PLAYER_ID*)(pData + cnt);         (+3)
    objectId = *(LONG*)(pData + cnt + 4);          (+7)
    if (game->GetRemoteObjectArray()->Find(playerId, objectId, &localId)) {
        m_targetId = localId;                      (this +4)
        m_dwFlags  = *(DWORD*)(pData + cnt + 8);   (+0xB)
        return TRUE;
    }
    return FALSE;                                  (no stores, no size assert)

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`; hit loads
EAX=1 (0x5109C4), miss EAX=0 (0x5109CF).  The exe reads dwSize NOWHERE:
[esp+0x10] is pData, and the localObjectID out-param reuses the dwSize
arg home (`lea ebp,[esp+0x14]` at 0x51099B) -- there is NO trailing
cnt==dwSize assert (miss path 0x5109CD jumps straight to `xor eax,eax`).
Ours carried that assert until the task-192 fix removed it (listing
cited in the fix commit); both sides now never touch dwSize, which
rides as a 'val' arg anyway because the signature has it.

SPEC_MSG_HEADER_LENGTH is a file-initialized .data constant on BOTH
sides (exe 0x85E670=3, ours probed from its image), so no preseed.

The chitin->game and game->remote-array steps: exe inlines
[chitin+0x1C54] then `lea ecx,[game+0x375A]` (0x51099E); ours' offsets
(m_pObjectGame / m_cRemoteObjectArray) resolve live from the build's
PDB in build().  One game block is carved per side so the embedded
CGameRemoteObjectArray sits at ONE fixed address (gamebase+0x3800 both
sides); the Find stub's this-pointer then normalizes equal.
g_pBaldurChitin is a setup write (exe 0x8CF6DC, ours the map symbol).

Stubs (same spec both sides):
  Find       thiscall nargs=3 (playerId, objectId, LONG* pOut); the out
             param is stack slot 2, so a hit set writes the scripted
             localId there and returns TRUE(1); a miss set returns 0
             with no write and the caller stores nothing.
  UtilAssert cdecl nargs=4, noreturn: only the pData==NULL assert trip
             reaches it; a valid set never does.

No filters beyond the runner's default: the stub's write to the caller's
localId stack slot is dropped with all stack writes, and the compared
state is the two this-region stores (both preset to 0xDEADBEEF so hit
overwrites are visible and the miss set's no-store is proven).  Nothing
is inline_ok; pData is only read (+3/+7/+0xB), never written.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (listing 0x510975-0x51099E).
# ours side: resolved live from the build's PDB in build() (c512950 rule).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageUnlock::UnmarshalMessage',
    'short': 'Unlock::Unmarshal',
    'exe': 0x510950, 'ours': 'CMessageUnlock::UnmarshalMessage',
    'convention': 'thiscall', 'this_class': 'CMessageUnlock',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_dwFlags'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
        assert (CHITIN_GAME_ORIG, GAME_RARRAY_ORIG) == (0x1C54, 0x375A)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x20)               # payload at +3/+7/+0xB (SPEC = 3)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides, above both offsets
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    # overwrite must show: preseed both stores the hit path makes
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<I', 0xDEADBEEF))
    m.set_this(ctx['off'][side]['m_dwFlags'],
               struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<I', inp['flags']))
    m.uc.mem_write(dwsize, struct.pack('<I', 15))  # 3+4+4+4; read by neither
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': ({'writes': [(2, [inp['localId']])], 'ret': 1}
                            if inp['hit'] else {'ret': 0})})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


W = dict(playerId=0xAAAA, objectId=0x3333, flags=0x2, hit=True,
         localId=0x777)

SETS = {
    # hit: both member stores, flags word copied from +0xB
    'set1-hit': dict(W),
    # miss: Find returns 0, no stores, both preseeds survive, ret 0
    'set2-miss': dict(W, hit=False),
    # hit with a negative objectId in and a negative localId out
    'set3-hit-negative': dict(W, objectId=-700, localId=-2),
    # hit with a wide flags word (bit1 clear/set edge is Run's business)
    'set4-hit-wideflags': dict(W, flags=0xFFFF8002),
}
