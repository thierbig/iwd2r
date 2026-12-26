"""0x4FBB50 CMessageContainerStatus::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));        (exe 0x4fbbb3/0x4fbbc3 je
                                                        back to 0x4fbb7d)
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (0x4fbbd0 je 0x4fbbe1;
                                                        miss 0x4fbbd2-0x4fbbde:
                                                        *dwSize = 0, NO
                                                        ReleaseShare)
    wire[0x0:0x4] = pObject->m_remotePlayerID;         (+0x62 both sides,
                                                        read pre-release)
    wire[0x4:0x8] = pObject->m_remoteObjectID;         (+0x66 both sides)
    ReleaseShare(m_targetId, THREAD_ASYNCH, -1);       (0x4fbc0d call 0x599e70)
    *dwSize = 0x10;                                    (0x4fbc12-0x4fbc16)
    assert STATICBUFFERSIZE                            (exe cmp [0x8abe0c],0x10
                                                        jae; ours constant;
                                                        never fires)
    *ppData -> buffer: [8]=m_dwFlags (this+0xC), [0xC]=m_trapActivated
        (word this+0x12), [0xE]=m_trapDetected (word this+0x10)
        (exe 0x4fbc3e-0x4fbc63; ours identical order/values)
    assert cnt == *dwSize                              (never fires)

Evidence 4FBB50.md.  this is 0x14 on BOTH sides (fields end at +0x13);
no allocation slack needed.  GetShare delivers pObject through the
ppObj stack slot (slot 2, arg_masks index 3 masked 0 -- the slot
address itself is per-image); the exe then OVERWRITES the pData param
slot with the object pointer and keeps the caller's pData in edi --
pure register allocation, invisible to the verdict (wire writes are
identical).  The miss path writes *dwSize = 0 and NOTHING else (no
ReleaseShare, no wire touch) -- same shape as 4FAE00's miss.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant; ours resolved live)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}   # m_remotePlayerID (c4fae00)
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}   # m_remoteObjectID

CASE = {
    'name': 'CMessageContainerStatus::MarshalMessage',
    'short': 'CMessageContainerStatus::Marshal',
    'exe': 0x4FBB50,
    'ours': 'CMessageContainerStatus::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerStatus',
    'this_size': 0x14,                      # fields end at +0x13 both sides
    'members': ('m_targetId', 'm_sourceId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated'),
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
    this = blk_alloc(0x20)
    ppdata = blk_alloc(0x40)     # *ppData = buffer at ppdata+8 (16 bytes)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)       # m_remote*ID at +0x62/+0x66 both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags']))
    m.set_this(off['m_trapDetected'], struct.pack('<H', inp['detected']))
    m.set_this(off['m_trapActivated'], struct.pack('<H', inp['activated']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(ppdata + 8, b'\xEE' * 0x10)   # wire garbage: hits register
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, 0, None]}   # BYTE flag; ppObj slot
                                                      # address is per-image
    if inp.get('retry'):
        gs['rets'] = inp['retry']           # e.g. [5, 0]: DENIED then SUCCESS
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
    # hit: both object ids + all three this fields on the wire
    'set1-hit': dict(targetId=0x4001, playerId=0x11111111,
                     objectId=0x22222222, flags=0xA5A5A5A5,
                     detected=0x1234, activated=0x5678,
                     hit=True, retry=()),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(targetId=0x4002, playerId=0xBEEF, objectId=-700,
                      flags=0xFFFFFFFF, detected=0xFFFF, activated=0xFFFF,
                      hit=False, retry=()),
    # DENIED once then SUCCESS (loop back to GetShare)
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, flags=0x80000000,
                              detected=0x8000, activated=0x7FFF,
                              hit=True, retry=(5, 0)),
    # SHARED once then SUCCESS (the other retry code, 0x4fbbb3 branch)
    'set4-retry-shared': dict(targetId=-3, playerId=-1, objectId=0x40000000,
                              flags=0x01020304, detected=0x0102,
                              activated=0x0304, hit=True, retry=(4, 0)),
    # all-zero fields: lanes identical, *dwSize = 0x10 write still observes
    'set5-zero': dict(targetId=0, playerId=0, objectId=0, flags=0,
                      detected=0, activated=0, hit=True, retry=()),
}
