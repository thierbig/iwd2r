"""0x4FBC90 CMessageContainerStatus::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                  (never fires here, 0x4fbcad)
    cnt = *SPEC_MSG_HEADER_LENGTH (== 3)         ([0x85e670], 0x4fbcb5)
    playerId = *(int*)(pData + 3);               (0x4fbcbb)
    objectId = *(int*)(pData + 7);               (0x4fbcbe)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) == 1)
        m_targetId = local;                      (0x4fbcf1, this +4)
    else
        m_targetId = INVALID_INDEX (-1);         (0x4fbcf6-0x4fbcfc, [0x851878])
    m_dwFlags = *(int*)(pData + 0xB);            (0x4fbcff, this +0xC)
    m_trapActivated = *(word*)(pData + 0xF);     (0x4fbd08, this +0x12)
    m_trapDetected = *(word*)(pData + 0x11);     (0x4fbd13, this +0x10)
    UTIL_ASSERT(cnt + 16 == dwSize);             (0x4fbd27, tag 0x1FE7; the
                                                  fixture seeds dwSize 0x13)
    return TRUE;                                 (0x4fbd42, ret 8)

The Find receiver is the CInfGame-embedded array: [0x8cf6dc]+0x1c54 ->
lea ecx,[edx+0x375a] (0x4fbcd9).  Ours resolves m_pObjectGame /
m_cRemoteObjectArray live from the PDB (c4fb060 pattern) and the fixture
carves one game block per side at a fixed rarray address, so both receivers
land on the same bytes whatever the offset difference.

VC6 param-slot reuse: the Find out-param is &pData's own stack slot
(lea ebp,[esp+0x14] at 0x4fbcd2, read back at [esp+0x10] on the hit path).
The incoming frame is fixture-built and identical for both sides, and ours
reuses the slot the same way (c4fb060 precedent), so the pointer compares
equal -- no mask on Find arg 2.  The localObjectID value reaches state only
through the stub's write-through (writes [(2, [localId])]) and m_targetId.

INVALID_INDEX: exe global [0x851878] == 0xFFFFFFFF; ours
CGameObjectArray::INVALID_INDEX == -1 -- same bits, byte-compared.

Field write order quirk kept faithful: m_trapActivated (wire +0xF) is
written BEFORE m_trapDetected (wire +0x11), interleaved with register pops
-- same order in ours (src/CMessage.cpp).  The Find miss only reroutes
m_targetId; flags/activated/detected decode either way.  Always returns
TRUE, so 'returns': 'u32' and every set rets 1; the flip proof is the Find
stub's own ret (hit 1 vs miss 0).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54    # CInfGame* off CBaldurChitin (exe constant)
GAME_RARRAY_ORIG = 0x375A    # embedded remote object array (exe constant)
WIRE_LEN = 0x13              # SPEC header 3 + body 16 == seeded dwSize

CASE = {
    'name': 'CMessageContainerStatus::UnmarshalMessage',
    'short': 'ContainerStatus::Unmarshal',
    'exe': 0x4FBC90,
    'ours': 'CMessageContainerStatus::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageContainerStatus',
    'this_size': 0x14,          # vptr + m_targetId + m_sourceId + m_dwFlags
                                # + 2 WORD traps, align 4
    'members': ('m_targetId', 'm_sourceId', 'm_dwFlags',
                'm_trapDetected', 'm_trapActivated'),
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
    this = blk_alloc(0x20)
    pdata = blk_alloc(0x40)     # spec header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)    # one base, carved per side
    rarray = game + 0x3800      # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', WIRE_LEN))
    # m_targetId..m_trapActivated: poison so the compare shows what the
    # function itself wrote (m_sourceId is never touched -- poison vs poison).
    m.uc.mem_write(this + 4, b'\x99' * 0x10)
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<I', inp['flags'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xF, struct.pack('<H', inp['activated'] & 0xFFFF))
    m.uc.mem_write(pdata + 0x11, struct.pack('<H', inp['detected'] & 0xFFFF))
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
    # Find hit: full decode, plain id values
    'set1-hit-full': dict(playerId=0x11111111, objectId=0x22222222,
                          localId=0x4001, findRet=1, flags=0xA5A5A5A5,
                          activated=0x1234, detected=0x5678),
    # Find miss: m_targetId <- INVALID_INDEX, rest still decodes
    'set2-first-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                            localId=0x4001, findRet=0, flags=0xDEADBEEF,
                            activated=0x8000, detected=0x0001),
    # all-zero wire, hit with localId 0
    'set3-zero': dict(playerId=0, objectId=0, localId=0, findRet=1,
                      flags=0, activated=0, detected=0),
    # full-width / boundary values
    'set4-fullwidth': dict(playerId=-1, objectId=0x7F001, localId=-2,
                           findRet=1, flags=0x80000000, activated=0xFFFF,
                           detected=0x7FFF),
    # negative local id on the hit path, small positive wire values
    'set5-negative-local': dict(playerId=0x99, objectId=0x12345678,
                                localId=-1, findRet=1, flags=0x1,
                                activated=0x2, detected=0x3),
}
