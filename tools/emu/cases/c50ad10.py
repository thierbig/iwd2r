"""0x50AD10 CMessageSpawnPtActivate::MarshalMessage(BYTE**, DWORD*) -> void.

Shape clone of c508da0 (MoveGlobal::Marshal) minus the CString/point
wire.  Exe (docs/evidence/50AD10.md):

    UTIL_ASSERT(pData && dwSize)                     (never fires)
    GetShare(m_targetId, 0, &obj, -1)                retry loop on 4/5
    if (rc) { *dwSize = 0; return; }                 early out, NO ReleaseShare
    locals = obj+0x62 (m_remotePlayerID), obj+0x66 (m_remoteObjectID)
    ReleaseShare(m_targetId, 0, -1)
    *dwSize = 9                                      (4+4+1; UTIL_ASSERT
                                                      fires only if the
                                                      constant < 9)
    [wire] +0 = pid, +4 = oid, +8 = BYTE m_bActivate (this+0xC)

DELIBERATE DEVIATION (ours CMessage.cpp:24527 "NOTE: Missing trailing
guard."): sibling marshalers end with UTIL_ASSERT(cnt == dwSize); this
one does not, and the exe decompile shows none either -- ours matches
the exe here, so there is nothing to shape around; the note only
records the absence.  The case still proves the whole wire: *dwSize
sentinel 0xEEEEEEEE proves the overwrite, the wire lands inside the
'ref'-arg ppData block so every byte (including the trailing m_bActivate
BYTE) is compared, and the miss arm is proven by dwSize going 0 with no
ReleaseShare call.

Sets flip: GetShare result codes (SUCCESS/SHARED/DENIED/miss), the
shared-object remote IDs, and the m_bActivate byte.

Expected verdicts: all sets EQUAL.
"""

import struct
from pathlib import Path

# exe side: frozen.  ours side: resolved live from the build's PDB.
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}

CASE = {
    'name': 'CMessageSpawnPtActivate::MarshalMessage',
    'short': 'SpawnPtActivate::Marshal',
    'exe': 0x50AD10,
    'ours': 'CMessageSpawnPtActivate::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSpawnPtActivate',
    'this_size': 0x10,          # CMessage 0xC + BOOLEAN (BYTE) 1 -> 0x10
    'members': ('m_targetId', 'm_bActivate'),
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
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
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
    ppdata = blk_alloc(0x40)                 # *pData -> ppdata+8: the wire
    dwsize = blk_alloc(4)                    # lands inside the 'ref' block
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    pobj = blk_alloc(0x78)                   # m_remote*ID at +0x62/+0x66
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 0x40, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 0x4
        assert off['m_bActivate'] == 0xC
    m.uc.mem_write(this + 4, b'\x99' * (0x10 - 4))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_bActivate'], struct.pack('<B', inp['act']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(ppdata + 8, b'\x77' * 9)          # sentinel wire bytes
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side], struct.pack('<i', inp['pid']))
    m.uc.mem_write(pobj + POBJ_OBJECT[side], struct.pack('<i', inp['oid']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    hit = [(2, [pobj])] if inp['hit'] else []
    if inp['retry']:
        # DENIED/SHARED once (no out-param write), then scripted SUCCESS.
        gs['rets'] = [inp['retry'], 0]
        gs['rets_writes'] = [[], hit]
    else:
        gs['rets'] = [0 if inp['hit'] else 2]
        gs['rets_writes'] = [hit]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})  # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # full success: wire = pid, oid, act BYTE (1)
    'set1-full-wire': dict(targetId=0x1234, hit=True, retry=0,
                           pid=0xAAAA, oid=0x3333, act=1),
    # GetShare misses: *dwSize = 0, no ReleaseShare, wire stays sentinel
    'set2-share-miss': dict(targetId=0x1234, hit=False, retry=0,
                            pid=0xAAAA, oid=0x3333, act=1),
    # DENIED once, then SUCCESS: the inner loop condition
    'set3-retry-denied': dict(targetId=-2, hit=True, retry=5,
                              pid=0xBBBB, oid=0x4444, act=1),
    # SHARED once, then SUCCESS: the outer loop condition
    'set4-retry-shared': dict(targetId=-2, hit=True, retry=4,
                              pid=0xBBBB, oid=0x4444, act=1),
    # act BYTE 0 and negative ids: the trailing byte flips on the wire
    'set5-act-zero': dict(targetId=0x99, hit=True, retry=0,
                          pid=-1, oid=0x7FFFFFFF, act=0),
}
