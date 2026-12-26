"""0x4FBF30 CMessageCutSceneModeStatus::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                  (never fires, 0x4fbf3d)
    cnt = *SPEC_MSG_HEADER_LENGTH (== 3)         ([0x85e670], 0x4fbf55)
    playerId = *(int*)(pData + 3);               (0x4fbf5b)
    objectId = *(int*)(pData + 7);               (0x4fbf5e)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) == 1)
        m_targetId = local;                      (0x4fbf8d-0x4fbf91, this +4)
    else
        m_targetId = INVALID_INDEX (-1);         (0x4fbf96)
    m_cutSceneMode = *(BYTE*)(pData + 0xB);      (0x4fbf9d, this +0xC)
    UTIL_ASSERT(cnt + 9 == dwSize);              (0x4fbfa6 cmp / 0x4fbfad je,
                                                  tag 0x209F @0x4fbfaf; the
                                                  fixture seeds dwSize 0xC)
    return TRUE;                                 (0x4fbfc8-0x4fbfcd, ret 8)

Evidence 4FBF30.md.  Same Find machinery as 4FBC90/4FB060: receiver is the
CInfGame-embedded remote array, [0x8cf6dc]+0x1c54 -> lea ecx,[edx+0x375a]
(0x4fbf79); ours resolves m_pObjectGame / m_cRemoteObjectArray live from
the PDB and the fixture carves one game block per side at a fixed rarray
address (game + 0x3800), so both receivers land on the same bytes.

VC6 param-slot reuse: the Find out-param is &pData's own stack slot
(lea ebp,[esp+0x14] at 0x4fbf72, read back at [esp+0x10] on the hit path
0x4fbf8d).  The incoming frame is fixture-built and identical for both
sides, and ours reuses the slot the same way (c4fb060 precedent), so the
pointer compares equal -- no mask on Find arg 2.  The localObjectID value
reaches state only through the stub's write-through (writes [(2,[localId])])
and m_targetId.

INVALID_INDEX: exe global [0x851878] == 0xFFFFFFFF; ours
CGameObjectArray::INVALID_INDEX == -1 -- same bits, byte-compared.

Field write order quirk kept faithful: m_cutSceneMode ([esi+edi] with esi
walked 3 -> 7 -> 0xB via the two add esi,4) is stored at this +0xC AFTER
the cnt == dwSize compare loads (0x4fbf9d vs 0x4fbfa6/0x4fbfa9), interleaved
with the register pops -- same order in ours (src/CMessage.cpp 13431-13433).
m_sourceId is never touched (poison vs poison).  Always returns TRUE, so
'returns': 'u32' and every set rets 1; the flip proof is the Find stub's
own ret (hit 1 vs miss 0).  Body is 9 bytes (4+4+1) vs ContainerStatus's 16.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54    # CInfGame* off CBaldurChitin (exe constant)
GAME_RARRAY_ORIG = 0x375A    # embedded remote object array (exe constant)
WIRE_LEN = 0xC               # SPEC header 3 + body 9 == seeded dwSize

CASE = {
    'name': 'CMessageCutSceneModeStatus::UnmarshalMessage',
    'short': 'CutSceneModeStatus::Unmarshal',
    'exe': 0x4FBF30,
    'ours': 'CMessageCutSceneModeStatus::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageCutSceneModeStatus',
    'this_size': 0x10,          # vptr + m_targetId + m_sourceId + BOOLEAN,
                                # align 4
    'members': ('m_targetId', 'm_cutSceneMode'),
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
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    pdata = blk_alloc(0x40)     # spec header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)    # one base, carved per side
    rarray = game + 0x3800      # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', WIRE_LEN))
    # m_targetId..m_cutSceneMode: poison so the compare shows what the
    # function itself wrote (m_sourceId is never touched -- poison vs poison;
    # +0xD..+0xF padding likewise).
    m.uc.mem_write(this + 4, b'\x99' * 0xC)
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<B', inp['mode'] & 0xFF))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    return m


SETS = {
    # Find hit: full decode, plain id values, mode 1
    'set1-hit-full': dict(playerId=0x11111111, objectId=0x22222222,
                          localId=0x4001, findRet=1, mode=1),
    # Find miss: m_targetId <- INVALID_INDEX, mode byte still decodes
    'set2-first-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                            localId=0x4001, findRet=0, mode=0),
    # all-zero wire, hit with localId 0
    'set3-zero': dict(playerId=0, objectId=0, localId=0, findRet=1, mode=0),
    # full-width / boundary values, high bit set in the BOOLEAN byte
    'set4-fullwidth': dict(playerId=-1, objectId=0x7F001, localId=-2,
                           findRet=1, mode=0x80),
    # negative local id on the hit path, small positive wire values
    'set5-negative-local': dict(playerId=0x99, objectId=0x12345678,
                                localId=-1, findRet=1, mode=1),
}
