"""0x514500 CMessage101::MarshalMessage(pData, dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);     (never fires here)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc != SUCCESS) { *dwSize = 0; return; }       (no ReleaseShare)
    playerId = pObject->m_remotePlayerID;             (+0x62 both layouts)
    objectId = pObject->m_remoteObjectID;             (+0x66 both layouts)
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    *dwSize = 10;                                     (exe `*param_2 = 0xa`
                                                       at 0x5145c6)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);         (never fires: 10 < 16384)
    (*pData)[0..3] = playerId; [4..7] = objectId;
    (*pData)[8] = field_C; [9] = field_D;             (bytes at this +0xC/+0xD)
    UTIL_ASSERT(*dwSize == 10);                       (never fires)

c513cb0 shape (CMessageStartCombatMusic::MarshalMessage) verbatim --
identical GetShare retry / early-out skeleton; the two trailing wire
bytes replace the int m_slot, and the status comparisons run against
planted BYTE statics instead of an in-code constant: the exe compares
GetShare's return with [0x851870] / [0x851871] (retry) and [0x85186C]
(proceed), and takes the THREAD_ASYNCH type byte from [0x851873]
(0x51453a `mov dl, byte ptr [0x851873]`).  Ours reads the same values
through the class statics (out-of-class definitions -- no folding), so
all four are planted per side from the one source of truth: exe
0x85186C/0x851870/0x851871/0x851873 = ours ?SUCCESS/SHARED/DENIED/
THREAD_ASYNCH@CGameObjectArray@@2EB = 0/4/5/0 (src/CGameObjectArray.cpp).
Every game-graph consumer is stubbed: the exe body walks
g_pBaldurChitin -> GetObjectGame() -> GetObjectArray() in real code
before the stubbed GetShare, so the chitin/game blocks and the
game_shift live offset resolution are the c505c00/c513cb0 pattern.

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
    'name': 'CMessage101::MarshalMessage',
    'short': 'Message101::Marshal',
    'exe': 0x514500,
    'ours': 'CMessage101::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage101',
    'this_size': 0xE,                       # vptr + base ids + 2 BOOLEANs
    'members': ('m_targetId', 'm_sourceId', 'field_C', 'field_D'),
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
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'succ_orig': 0x85186C,
              'succ_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
              'shared_orig': 0x851870,
              'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
              'denied_orig': 0x851871,
              'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
              'thread_orig': 0x851873,
              'thread_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB')},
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
    this = blk_alloc(0xE)
    ppdata = blk_alloc(0x40)                 # [0] -> wire buffer at +8
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # m_remote*ID on both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xE,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['field_C'], bytes([inp['fieldC'] & 0xFF]))
    m.set_this(off['field_D'], bytes([inp['fieldD'] & 0xFF]))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # share status constants: one source of truth per side
    m.uc.mem_write(addrs['succ_' + side], bytes([0]))      # SUCCESS
    m.uc.mem_write(addrs['shared_' + side], bytes([4]))    # SHARED
    m.uc.mem_write(addrs['denied_' + side], bytes([5]))    # DENIED
    m.uc.mem_write(addrs['thread_' + side], bytes([0]))    # THREAD_ASYNCH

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
    # hit: player id, object id and both BOOLEANs land on the wire
    'set1-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     fieldC=1, fieldD=0x51, hit=True, retry=False),
    # miss: early-out, no ReleaseShare, *dwSize = 0, wire untouched
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      fieldC=0, fieldD=0, hit=False, retry=False),
    # DENIED once then SUCCESS (loop back to GetShare), extreme fields
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, fieldC=0xFF, fieldD=0x80,
                              hit=True, retry=True),
}
