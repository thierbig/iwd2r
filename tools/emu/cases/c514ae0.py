"""0x514AE0 CMessage103::MarshalMessage(pData, dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);     (never fires here: 0x7708)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc != SUCCESS) { *dwSize = 0; return; }       (no ReleaseShare)
    remotePlayerID = pObject->m_remotePlayerID;       (+0x62 both layouts)
    remoteObjectID = pObject->m_remoteObjectID;       (+0x66 both layouts)
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    *dwSize = 0x11;                                   (5+4+1+4+4: PLAYER_ID=4)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);         (0x514bac cmp
                                                       [0x8abe0c],0x11 -- never
                                                       fires: 17 < real static)
    (*pData)[0..3]  = remotePlayerID;   [4..7]  = remoteObjectID;
    (*pData)[8]     = field_C (byte);   [9..12] = m_idPlayer;
    (*pData)[13..16]= m_nCharacterPortraitSlotNumber;
    UTIL_ASSERT(cnt == *dwSize);                      (0x772D -- never fires)

c514500 shape (CMessage101::MarshalMessage) verbatim -- identical
GetShare retry / early-out skeleton, Marshal-overload callees 0x599A50 /
0x599E70, and the same status-static comparisons ([0x851870] /
[0x851871] retry, [0x85186C] proceed, THREAD_ASYNCH from [0x851873];
planted per side from the one source of truth: ours ?SUCCESS/SHARED/
DENIED/THREAD_ASYNCH@CGameObjectArray@@2EB = 0/4/5/0).  Wire grows from
10 to 17 bytes: the exe stores 0x514bd0 [edx]=ebp (remotePlayerID),
0x514bd4 [eax+4]=ebx (remoteObjectID), 0x514bdc [ecx+8]=dl
(this+0xC field_C), 0x514be4 [eax+9]=ecx (this+0xE m_idPlayer),
0x514bf0 [edx+0xd]=eax (this+0x12 portrait) -- ours writes the same
five fields in the same order (src/CMessage.cpp:28244-28262).

Exe-only stack shape (invisible to the compare): GetShare's &pObject
out-param is the CALLER's pData argument slot (0x514b22 `lea
ecx,[esp+0x10]` with the `push -1` active = entry E+4), so the stub
write clobbers the harness-pushed pData value and the success path's
0x514b71 `mov eax,[esp+0xc]` reloads it as pObject; the real pData
pointer survives in edi (loaded at entry, used at 0x514bce `mov
edx,[edi]`).  Ours keeps a normal pObject local.  Same dead-slot reuse
artifact as row 17's dwSize slot; the write lands in stack-arg space,
which the state compare does not cover.  The pushed &pObject pointer
value itself differs per side for the same reason, so arg slot 3 is
masked 0 (c431140/row-18 precedent: caller slot differs by shape).

pobj field offsets +0x62/+0x66 were proven equal across layouts by the
row-13 case (single planted block, both sides read them in-image).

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
    'name': 'CMessage103::MarshalMessage',
    'short': 'Message103::Marshal',
    'exe': 0x514AE0,
    'ours': 'CMessage103::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage103',
    'this_size': 0x16,                      # vptr + base ids + field_C
    'members': ('m_targetId', 'm_sourceId', 'field_C', 'm_idPlayer',
                'm_nCharacterPortraitSlotNumber'),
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
    this = blk_alloc(0x16)
    ppdata = blk_alloc(0x40)                 # [0] -> wire buffer at +8
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # m_remote*ID on both layouts
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x16,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['field_C'], bytes([inp['fieldC'] & 0xFF]))
    m.set_this(off['m_idPlayer'], struct.pack('<I', inp['idPlayer']))
    m.set_this(off['m_nCharacterPortraitSlotNumber'],
               struct.pack('<i', inp['portrait']))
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
          'arg_masks': [None, None, 0xFF, 0, None]}   # BYTE flag (arg 1);
          # arg 3 (&pObject) masked: exe pushes the caller's pData slot,
          # ours pushes a callee local -- shape-only, see docstring
    if inp['retry']:
        gs['rets'] = [4, 5]               # SHARED, DENIED, then SUCCESS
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
    # hit: remote pair, field_C, m_idPlayer and portrait land on the wire
    'set1-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                     fieldC=1, idPlayer=0x51, portrait=0x6040,
                     hit=True, retry=False),
    # miss: early-out, no ReleaseShare, *dwSize = 0, wire untouched
    'set2-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=-700,
                      fieldC=0, idPlayer=0, portrait=0,
                      hit=False, retry=False),
    # SHARED, DENIED, then SUCCESS (two loop passes), extreme fields
    'set3-retry-denied': dict(targetId=-2, playerId=0x7FFFFFFF,
                              objectId=-0x80000000, fieldC=0xFF,
                              idPlayer=0x80000000, portrait=-0x80000000,
                              hit=True, retry=True),
    # second hit with disjoint values (wire overwrite coverage)
    'set4-hit-alt': dict(targetId=0x4321, playerId=-2, objectId=0xBEEF,
                         fieldC=0, idPlayer=0x12345678, portrait=-1,
                         hit=True, retry=False),
}
