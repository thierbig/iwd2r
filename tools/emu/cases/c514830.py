"""0x514830 CMessageWeaponImmumityUpdate::MarshalMessage(pData, dwSize).

    UTIL_ASSERT(pData != NULL && dwSize != NULL);     (never fires here)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED || rc == DENIED);
    if (rc != SUCCESS) { *dwSize = 0; return; }       (no ReleaseShare)
    playerId = pObject->m_remotePlayerID;             (+0x62 both layouts)
    objectId = pObject->m_remoteObjectID;             (+0x66 both layouts)
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    immunitySize = m_weaponImmunities.Marshal(&immunities);
    *dwSize = 12 + immunitySize;                      (exe `lea ebx,[esi+0xc]`
                                                       at 0x514910)
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);         (never fires: <= 40
                                                       < 16384 = [0x8abe0c])
    (*pData)[0..3] = playerId;  (0x514936/0x51493c)
    (*pData)[4..7] = objectId;  (0x514940)
    (*pData)[8..11] = immunitySize; (0x514945)
    memcpy(*pData + 12, immunities, immunitySize);    (inline rep movsd/
                                                       movsb 0x514958-0x51495f,
                                                       dst `add edi,0xc`
                                                       0x514955)
    if (immunities != NULL) delete immunities;        (0x514965 test,
                                                       0x51496a call
                                                       0x7fc984 cdecl
                                                       ??3@YAXPAX@Z)
    UTIL_ASSERT(*dwSize == cnt);                      (never fires)

c514500 shape (CMessage101::MarshalMessage) verbatim -- identical
GetShare retry / early-out skeleton: the exe compares GetShare's return
with [0x851870] / [0x851871] (retry) and [0x85186C] (proceed) and takes
the THREAD_ASYNCH type byte from [0x851873] (0x51486d); all four planted
per side from the one source of truth: exe 0x85186C/0x851870/0x851871/
0x851873 = ours ?SUCCESS/SHARED/DENIED/THREAD_ASYNCH@CGameObjectArray@
@2EB = 0/4/5/0 (src/CGameObjectArray.cpp).  Every game-graph consumer is
stubbed: the exe body walks g_pBaldurChitin -> GetObjectGame() ->
GetObjectArray() in real code before the stubbed GetShare, so the
chitin/game blocks and the game_shift live offset resolution are the
c505c00/c514500 pattern.  GetShare hands back pObject with
m_remotePlayerID (+0x62) / m_remoteObjectID (+0x66) planted (both
layouts agree).

New seam vs c514500: m_weaponImmunities (receiver +0xC -- exe
`lea ecx,[esi+0xc]` 0x514902) -> CImmunitiesWeapon::Marshal (exe
0x4E7220).  Ours' Marshal carries a deliberate deviation (src/
CImmunities.cpp "// NOTE: Original code is slightly different." -- ours
allocates new BYTE[length] and walks the list field-by-field), so the
case stubs Marshal at the boundary on BOTH sides: it writes the output
pointer into stack_args[0] (the BYTE** ptrPtr -- exe passes &pData's
param slot 0x5148fd `lea edx,[esp+0x1c]`, ours passes &immunities) and
returns the length.  The boundary arg_masks [None, None] compare the
receiver (proves ours passes this+0xC like the exe) and the ptrPtr
slot; the written pointer value and the returned length are identical
per side, so everything downstream of the seam is compared for real:
the three header stores, the size arithmetic, the assert bound, and the
inline memcpy -- ours links the CRT memcpy for the runtime-size copy
(exe inlines rep movs), both reading the same planted buffer bytes.
The delete is stubbed no-op per side (arity differs: exe 1-arg cdecl
0x7fc984, ours 2-arg ??3@YAXPAXI@Z -- Task 183) with inline_ok, so the
non-heap planted buffer is never freed for real.

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame* (exe constant)
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = 0x62
POBJ_OBJECT = 0x66
ELEM = 0xE                  # sizeof(CWeaponIdentification)

CASE = {
    'name': 'CMessageWeaponImmumityUpdate::MarshalMessage',
    'short': 'MessageWImmum::Marshal',
    'exe': 0x514830,
    'ours': 'CMessageWeaponImmumityUpdate::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageWeaponImmumityUpdate',
    'this_size': 0x28,                      # 0xC header + 0x1C immunities
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'marshal_orig': 0x4E7220,
              'marshal_ours': ('map',
                               '?Marshal@CImmunitiesWeapon@@QAEIPAPAE@Z'),
              'del_orig': 0x7FC984,
              'del_ours': ('map', '??3@YAXPAXI@Z'),
              'mcpyiat_ours': ('import', 'memcpy'),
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
    this = blk_alloc(0x28)
    ppdata = blk_alloc(0x40)                 # [0] -> wire buffer at +8
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)                   # m_remote*ID on both layouts
    buf = blk_alloc(0x20)                    # planted immunity blob
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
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
    # immunity blob: per-element 0xE-byte pattern, identical per side --
    # the inline/CRT memcpy downstream must carry these bytes over.
    blob = b''.join(struct.pack('<HIIH', 0xA0 + i, 0xB0000000 + i,
                                0xC0000000 + i, 0xD000 + i)
                    for i in range(2))
    m.uc.mem_write(buf, blob[:inp['isize']])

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
    # CImmunitiesWeapon::Marshal boundary stub (deliberate deviation in
    # ours' body -- see docstring): *ptrPtr = blob (NULL when empty);
    # return immunitySize.
    marshal = {'name': 'CImmunitiesWeapon::Marshal', 'kind': 'code',
               'addr': addrs['marshal_' + side], 'conv': 'thiscall',
               'nargs': 1, 'pop': 4,
               'arg_masks': [None, None],
               'default': {'ret': inp['isize'],
                           'writes': [(0, [buf if inp['isize'] else 0])]}}
    m.add_stub(marshal)
    # operator delete: no-op stub, arity differs per side (exe 1-arg,
    # ours 2-arg) -> inline_ok drops it from the compared call sequence
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 2 if side == 'ours' else 1, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 0}})
    if side == 'ours':
        # ours links the CRT memcpy for the runtime-size copy (VCRUNTIME
        # import thunk -- exe inlines rep movs, so call shapes differ:
        # inline_ok).  'copy' takes dst, src, n from stack_args[0..2].
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['mcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # empty immunities: immunitySize=0, *dwSize=12, no memcpy bytes,
    # delete skipped (NULL)
    'set1-mt-hit': dict(targetId=0x1234, playerId=0xAAAA, objectId=0x3333,
                        hit=True, retry=False, isize=0),
    # one element: 14 bytes memcpy'd to *pData+12, delete fires
    'set2-one-hit': dict(targetId=-2, playerId=0x11223344,
                         objectId=-700, hit=True, retry=False, isize=0xE),
    # two elements, DENIED once then SUCCESS (loop back to GetShare)
    'set3-two-retry': dict(targetId=0x7FFF, playerId=0x7FFFFFFF,
                           objectId=-0x80000000, hit=True, retry=True,
                           isize=0x1C),
    # miss: early-out, no ReleaseShare, *dwSize = 0, wire untouched
    'set4-miss': dict(targetId=0x1234, playerId=0xBEEF, objectId=0x4444,
                      hit=False, retry=False, isize=0xE),
}
