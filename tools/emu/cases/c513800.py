"""0x513800 CMessage92::MarshalMessage(pData, dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);     (never fires here)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc != SUCCESS) { *dwSize = 0; return; }       (no ReleaseShare)
    playerId = pObject->m_remotePlayerID;             (+0x62 both layouts)
    objectId = pObject->m_remoteObjectID;             (+0x66 both layouts)
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    *dwSize = 12;                                     (exe `*param_2 = 0xc`)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);         (never fires: 12 < 16384)
    (*pData)[0..3] = playerId; [4..7] = objectId;
    (*pData)[8..11] = field_C;                        (this +0xC both sides)
    UTIL_ASSERT(*dwSize == 12);                       (never fires)

c514240 shape (CMessageChapterDone::MarshalMessage) plus the third wire
dword: the subtype-92 payload is exactly 12 bytes (playerId, objectId,
field_C), no advance of *pData, and the miss path early-outs with
*dwSize = 0 and no ReleaseShare.  Every game-graph consumer is stubbed:
the exe body walks g_pBaldurChitin -> GetObjectGame() -> GetObjectArray()
in real code before the stubbed GetShare, so the chitin/game blocks and
the game_shift live offset resolution are the c505c00/c514240 pattern
verbatim (CHITIN_GAME_ORIG / GAME_ARRAY_ORIG pins rot-proofed there via
layout.our_offsets).

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = 0x62
POBJ_OBJECT = 0x66

CASE = {
    'name': 'CMessage92::MarshalMessage',
    'short': 'Message92::Marshal',
    'exe': 0x513800,
    'ours': 'CMessage92::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage92',
    'this_size': 0x10,                      # vptr + base ids + field_C
    'members': ('m_targetId', 'm_sourceId', 'field_C'),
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
    ppdata = blk_alloc(0x40)                 # [0] -> wire buffer at +8
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # m_remote*ID on both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['field_C'], struct.pack('<i', inp['fieldC']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['retry']:
        gs['rets'] = [5]                  # DENIED once, then SUCCESS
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
    # hit: player id, object id and field_C all land on the wire
    'set1-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     fieldC=0x51, hit=True, retry=False),
    # miss: early-out, no ReleaseShare, *dwSize = 0, wire untouched
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      fieldC=-1, hit=False, retry=False),
    # DENIED once then SUCCESS (loop back to GetShare), negative field_C
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, fieldC=-0x80000000,
                              hit=True, retry=True),
}
