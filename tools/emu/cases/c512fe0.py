"""0x512FE0 CMessageRemoveSummonLink::MarshalMessage(BYTE** pData, DWORD* dwSize).

    do { rc = game->GetObjectArray()->GetShare(m_summonedId, THREAD_ASYNCH,
                                               &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc == SUCCESS) {
        id  = pObject->m_remotePlayerID  (+0x62)
        oid = pObject->m_remoteObjectID  (+0x66)
        ReleaseShare(m_summonedId, THREAD_ASYNCH, INFINITE);
        *dwSize = 8;  *pData[0] = id;  *pData[4] = oid;   (asserts inline)
    } else { *dwSize = 0; }

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h:531), so EAX is not part of the contract.  The body is
byte-for-byte the same shape as CMessageUnsummon::MarshalMessage
(0x512830, case c512830): the marshal key is m_summonedId (+0xC on both
sides) and the wire payload is the same 8-byte (playerId, objectId) pair.

Setup (block addresses identical both sides, so every compared pointer
normalizes equal).  g_pBaldurChitin is a setup write: vanilla's 0x8CF6DC
is in the zero tail of .data (probed), ours is the map symbol
?g_pBaldurChitin.  The chitin->game and game->array steps differ per
side: vanilla inlines [chitin+0x1C54] and game+0x372C, while ours
calls CBaldurChitin::GetObjectGame ([ecx+0x1C54] since main's CChitin
pack(2) fix) and CInfGame::GetObjectArray (lea ecx+0x36DC) -- both
offsets resolved live from the build's PDB in build() -- the helpers
run for real, unstubbed, on the fixture blocks.  So one game block is
carved per side
at the offsets that put the embedded CGameObjectArray at ONE fixed
address (gamebase+0x372C both sides: ours' stored game pointer is
gamebase+0x50 -- game_shift = 0x372C-0x36DC -- so +0x36DC lands there
too), and pObject's m_remotePlayerID /
m_remoteObjectID are preseeded at +0x62/+0x66 on vanilla but +0x6C/+0x70
on ours (same drift; each side reads its own member).  Wire payload and
every compared value are unaffected by the drift; it is a parity-gate
matter, recorded in the Task 74 report.

Stubs (same spec both sides; vanilla literal bodies vs ours' map names):
  GetShare    thiscall nargs=4 (index, flag, CGameObject**, timeout);
              the pObject out-param is stack slot 2, so a hit set writes
              the preseeded pObject block's address there and returns
              SUCCESS; the miss set returns 2 (an rc outside
              {0,4,5}) with no write; the retry set scripts rets [5]
              (DENIED once, then SUCCESS) -- both images run the same
              do-while, so both make the same two calls.  The flag is a
              BYTE parameter and arg_masks compares it at that width:
              ours' codegen loads it with `mov cl, [flag]` into an ECX
              that still holds the game pointer (0x6505E2) and pushes
              full ECX, so the pushed dword's upper bits are garbage the
              x86 ABI leaves unspecified; vanilla here zeroes them
              (`xor edx,edx; mov dl,byte[0x851873]`, 0x512FE0 head --
              unlike 0x512830, where vanilla pushed a plain literal 0).
  ReleaseShare thiscall nargs=3, plain ret 0 (BYTE); flag masked to BYTE
              for the same reason (ours zeroes it there -- movzx -- so the
              mask changes nothing on either side).
  UtilAssert  cdecl nargs=4, noreturn: only an assert trip reaches it;
              a valid set never does, and if one side tripped while the
              other returned, the terminated-vs-returned comparison
              flags the DIFF.

No filters beyond the runner's default (stack/TIB writes dropped, so the
stub's write to the caller's pObject local is setup, not state); nothing
is inline_ok.  pData points into its own arg block (+8), so the payload
writes land in the compared 'arg:ppData' region.

Members m_targetId/m_sourceId/m_summonedId at identical offsets both
sides (identity field map, like c4f6bc0); the marshal key is
m_summonedId (+0xC).
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets.  ours side: resolved live from
# the build's PDB in build() (c467a80 pattern).  The hand pins this case
# carried before (m_pObjectGame 0x17EC, m_cObjectArray 0x36C4) were right
# for the 2026-12-03 build but rotted when main landed the CChitin pack(2)
# (532e51c32) and MFC-order CList (ae989a6df) fixes: ours' real offsets
# moved (m_pObjectGame to 0x1C54 -- now IDENTICAL to the exe's --
# m_cObjectArray to 0x36DC) and the stale seeds zeroed ours' game pointer.
# layout.our_offsets with the max-index-wins PDB pick (c552f532a) returns
# exactly the linked codegen's immediates and self-heals future layout
# work.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x6C}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x70}

CASE = {
    'name': 'CMessageRemoveSummonLink::MarshalMessage',
    'short': 'RemoveSummonLink::Marshal',
    'exe': 0x512FE0, 'ours': 'CMessageRemoveSummonLink::MarshalMessage',
    'convention': 'thiscall', 'this_class': 'CMessageRemoveSummonLink',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_summonedId'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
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
    this = blk_alloc(0x10)
    ppdata = blk_alloc(0x20)             # [0] -> buffer at +8; payload lands here
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)             # one base, carved per side (docstring)
    pobj = blk_alloc(0x78)               # covers m_remote*ID on both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 0x20, 'ref'), ('dwSize', dwsize, 4, 'ref')])
    m.set_this(ctx['off'][side]['m_summonedId'],
               struct.pack('<i', inp['summonedId']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<I', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = [5]                 # DENIED once, then SUCCESS
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    'set1-hit': dict(summonedId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     hit=True, retry=False),
    'set2-miss': dict(summonedId=0x1234, playerId=0xAAAA, objectId=0x3333,
                      hit=False, retry=False),
    'set3-retry-denied': dict(summonedId=0x5678, playerId=0xBEEF,
                              objectId=-700, hit=True, retry=True),
}
