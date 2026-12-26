"""0x4FBE00 CMessageCutSceneModeStatus::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires; tag 0x2037
                                                        @0x4fbe14-0x4fbe25,
                                                        dwSize tested 0x4fbe0c)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));        (0x4fbe52 call 0x599a50,
                                                        receiver lea [eax+0x372c]
                                                        @0x4fbe4c; retry je
                                                        0x4fbe2d @0x4fbe66 SHARED
                                                        [0x851870]=4 and @0x4fbe73
                                                        DENIED [0x851871]=5;
                                                        SUCCESS [0x85186c]=0
                                                        @0x4fbe75-0x4fbe80)
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (miss 0x4fbe82-0x4fbe8e:
                                                        *dwSize = 0, NO
                                                        ReleaseShare)
    remotePlayerID = pObject->[0x62]                   (ebx @0x4fbea1, read
                                                        PRE-release)
    remoteObjectID = pObject->[0x66]                   (edi @0x4fbea5)
    ReleaseShare(m_targetId, THREAD_ASYNCH, -1);       (0x4fbebd call 0x599e70)
    *dwSize = 9;                                       (0x4fbec2-0x4fbec6)
    assert STATICBUFFERSIZE >= 9                       (cmp [0x8abe0c],9 jae
                                                        @0x4fbecc, tag 0x204C;
                                                        never fires)
    wire[0x0:0x4] = remotePlayerID                     ([buf] = ebx @0x4fbef1)
    wire[0x4:0x8] = remoteObjectID                     ([buf+4] = edi @0x4fbef6)
    wire[0x8]     = m_cutSceneMode                     (byte [esi+0xc]
                                                        @0x4fbeff-0x4fbf03)
    assert *dwSize == 9                                (tag 0x2063 @0x4fbf06-
                                                        0x4fbf1e; never fires)

Evidence 4FBE00.md.  Same GetShare machinery as 4FBB50/4FAE00: pObject is
delivered through the ppObj stack slot (slot 2, arg_masks index 3 masked 0
-- the slot address itself is per-image).  Here VC6 goes further and
REUSES the dead pData param slot as &pObject (`lea ecx,[esp+0x10]`
@0x4fbe42 = &pData home; the caller's pData lives in ebp; the object is
reloaded from that overwritten slot @0x4fbe91 `mov eax,[esp+0xc]`) -- pure
slot allocation, invisible to the verdict (wire bytes identical).  Body is
9 bytes (4+4+1) vs ContainerStatus's 16; the only this field on the wire
is the BOOLEAN at +0xC.  this is 0x10 on BOTH sides (fields end at +0xC;
+0xD..+0xF padding is fixture-zero both sides, ctor never runs, Marshal
never writes it).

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
    'name': 'CMessageCutSceneModeStatus::MarshalMessage',
    'short': 'CMessageCutSceneModeStatus::Marshal',
    'exe': 0x4FBE00,
    'ours': 'CMessageCutSceneModeStatus::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageCutSceneModeStatus',
    'this_size': 0x10,                      # fields end at +0xC both sides
    'members': ('m_targetId', 'm_sourceId', 'm_cutSceneMode'),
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
    ppdata = blk_alloc(0x40)     # *ppData = buffer at ppdata+8 (9 bytes wire)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)       # m_remote*ID at +0x62/+0x66 both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_cutSceneMode'], struct.pack('<B', inp['cutSceneMode']))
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
    # hit: both object ids on the wire + cutSceneMode = 1
    'set1-hit': dict(targetId=0x4001, playerId=0x11111111,
                     objectId=0x22222222, cutSceneMode=1,
                     hit=True, retry=()),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(targetId=0x4002, playerId=0xBEEF, objectId=-700,
                      cutSceneMode=0xAB,
                      hit=False, retry=()),
    # DENIED once then SUCCESS (loop back to GetShare)
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, cutSceneMode=1,
                              hit=True, retry=(5, 0)),
    # SHARED once then SUCCESS (the other retry code, 0x4fbe66 branch)
    'set4-retry-shared': dict(targetId=-3, playerId=-1, objectId=0x40000000,
                              cutSceneMode=0x80,
                              hit=True, retry=(4, 0)),
    # all-zero fields: lanes identical, *dwSize = 9 write still observes
    'set5-zero': dict(targetId=0, playerId=0, objectId=0, cutSceneMode=0,
                      hit=True, retry=()),
}
