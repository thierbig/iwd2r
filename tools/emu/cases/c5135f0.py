"""0x5135F0 CMessageFloatText::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);            (never fires here; 0x7260)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;(a .data constant: 3, 0x85E670)
    playerId = *(PLAYER_ID*)(pData + cnt);         (+3)
    objectId = *(LONG*)(pData + cnt + 4);          (+7)
    if (game->GetRemoteObjectArray()->Find(playerId, objectId, &localId)) {
        m_targetId = localId;                      (this +4, dword)
        m_strRef   = *(STRREF*)(pData + cnt + 8);  (+0xB, FULL DWORD ->
                                                          this +0xC)
        m_bSpell   = *(BOOLEAN*)(pData + cnt + 12);(+0xF, ONE BYTE ->
                                                          this +0x10)
        return TRUE;
    }
    return FALSE;                          (no stores, no size assert)

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`; hit
EAX=1, miss EAX=0.  The exe reads dwSize NOWHERE (the localObjectID
out-param reuses the dwSize arg home, decompiled as `&param_1`) and
there is NO trailing cnt==dwSize assert.  Ours carries the same shape
and a matching source NOTE ("Missing trailing guard" -- accurate, not
a deviation to fix); both sides never touch dwSize, which rides as a
'val' arg anyway.

Shape-clone of c5133A0 (CMessage90::UnmarshalMessage, EQUAL there).
Delta: the trailing wire pair is m_strRef (dword @ this+0xC) then
m_bSpell (BYTE @ this+0x10 -- exe decompile `*(undefined1 *)(in_ECX +
0x10) = *(undefined1 *)(iVar1 + 0xf)`, a 1-byte store whose width the
kept-write record pins).  Decompile verified: Find 0x59B300 callees
row, hit stores this+4 / this+0xC dword / this+0x10 byte, miss returns
0 with no stores; NULL-pData assert 0x7260 never fires with valid
input.

The chitin->game and game->remote-array steps: exe inlines
[chitin+0x1C54] then the embedded remote array; ours' offsets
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
state is the three this-region stores (the two dwords preset to
0xDEADBEEF so hit overwrites are visible, the miss set's no-store is
proven, and the byte at +0x10 preset to 0xAA so its 1-byte overwrite is
visible in the kept-write record).  Nothing is inline_ok; pData is only
read (+3/+7/+0xB/+0xF), never written.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (decompile + Find callees row).
# ours side: resolved live from the build's PDB in build() (c512950 rule).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # embedded remote array (exe constant)

CASE = {
    'name': 'CMessageFloatText::UnmarshalMessage',
    'short': 'MessageFloatText::Unmarshal',
    'exe': 0x5135F0, 'ours': 'CMessageFloatText::UnmarshalMessage',
    'convention': 'thiscall', 'this_class': 'CMessageFloatText',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_strRef', 'm_bSpell'),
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
    this = blk_alloc(0x14)
    pdata = blk_alloc(0x20)               # payload at +3/+7/+0xB/+0xF (SPEC=3)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides, above both offsets
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'val')])
    # overwrite must show: preseed the dword stores the hit path makes
    # (the whole sentinels at +4 and +0xC are consumed -- the
    # negative-m_strRef set pins the 4-byte width) and the 1-byte store
    # at +0x10 (preset 0xAA so the kept-write record pins BYTE width)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<I', 0xDEADBEEF))
    m.set_this(ctx['off'][side]['m_strRef'],
               struct.pack('<I', 0xDEADBEEF))
    m.set_this(ctx['off'][side]['m_bSpell'], struct.pack('<B', 0xAA))
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['strref']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<B', inp['bspell']))
    m.uc.mem_write(dwsize, struct.pack('<I', 13))  # wire size; read by neither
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


W = dict(playerId=0xAAAA, objectId=0x3333, strref=1200, bspell=1,
         hit=True, localId=0x777)

SETS = {
    # hit: dword stores at +4 and +0xC, byte store at +0x10 (whole +0xC
    # sentinel consumed; the 0xAA byte at +0x10 overwritten)
    'set1-hit': dict(W),
    # miss: Find returns 0, no stores, all preseeds survive, ret 0
    'set2-miss': dict(W, hit=False),
    # hit with a negative objectId in, a negative localId out, negative
    # strref, and a high bspell byte
    'set3-hit-negative': dict(W, objectId=-700, localId=-2, strref=-45,
                              bspell=0xA5),
    # hit with the extreme m_strRef dword: -0x80000000 (width pin)
    'set4-hit-extreme-strref': dict(W, strref=-0x80000000),
}
