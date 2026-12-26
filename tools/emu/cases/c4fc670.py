"""0x4FC670 CMessageDisplayTextRef::UnmarshalMessage(BYTE*, DWORD).

    UTIL_ASSERT(pData != NULL);                  (never fires, 0x4fc68d)
    cnt = *SPEC_MSG_HEADER_LENGTH (== 3)         ([0x85e670], 0x4fc695)
    playerId = *(int*)(pData + 3);               (0x4fc69b)
    objectId = *(int*)(pData + 7);               (0x4fc69e)
    if (game->remoteObjectArray.Find(playerId, objectId, &local) == 1)
        m_targetId = local;                      (0x4fc6cd-0x4fc6d1, this +4)
    else
        m_targetId = INVALID_INDEX (-1);         (0x4fc6d6, [0x851878])
    m_name      = *(int*)(pData + 0xB);          (0x4fc6df, this +0xC)
    m_text      = *(int*)(pData + 0xF);          (0x4fc6e8, this +0x10)
    m_nameColor = *(DWORD*)(pData + 0x13);       (0x4fc6f1, this +0x14)
    m_textColor = *(DWORD*)(pData + 0x17);       (0x4fc6fa, this +0x18)
    m_marker    = *(int*)(pData + 0x1B);         (0x4fc703, this +0x1C)
    m_moveToTop = *(BYTE*)(pData + 0x1F);        (0x4fc70c, this +0x20)
    UTIL_ASSERT(cnt == dwSize);                  (0x4fc715 cmp / 0x4fc71c je,
                                                  tag 0x2273 @0x4fc72f; the
                                                  fixture seeds dwSize 0x20)
    return TRUE;                                 (0x4fc737-0x4fc73c, ret 8)

Evidence 4FC520.md lane (Marshal is its sibling case c4fc520).  Same Find
machinery as 4FBF30/4FBC90: receiver is the CInfGame-embedded remote array,
[0x8cf6dc]+0x1c54 -> lea ecx,[edx+0x375a] (0x4fc6b9); ours resolves
m_pObjectGame / m_cRemoteObjectArray live from the PDB and the fixture
carves one game block per side at a fixed rarray address (game + 0x3800),
so both receivers land on the same bytes.

Unlike CMessageDisplayText::UnmarshalMessage (CString assigns via helper
0x7fcd07), this class stores m_name / m_text as raw STRREF dwords -- the
exe reads [esi+edi] straight into this +0xC / +0x10 with no call, and ours
(src/CMessage.cpp 13719-13723) does the same reinterpret_cast reads.
Wire is 29 bytes (4+4+4+4+4+4+4+1) at pData+3; dwSize is the FULL message
0x20 = SPEC header 3 + body 29 (the walk ends cnt=0x20 == dwSize).

VC6 param-slot reuse: the Find out-param is &pData's own stack slot
(lea ebp,[esp+0x14] at 0x4fc6b2, read back at [esp+0x10] on the hit path
0x4fc6cd).  The incoming frame is fixture-built and identical for both
sides, and ours reuses the slot the same way (c4fbf30 precedent), so the
pointer compares equal.  The localObjectID value reaches state only
through the stub's write-through (writes [(2, [localId])], 0-based stack
slots) and m_targetId.

m_sourceId (+8) and the 3 padding bytes after m_moveToTop are never
touched -- poison vs poison both sides.  Always returns TRUE, so
'returns': 'u32'; the flip proof is the Find stub's own ret (hit 1 vs
miss 0), visible in the compared call records.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54    # CInfGame* off CBaldurChitin (exe constant)
GAME_RARRAY_ORIG = 0x375A    # embedded remote object array (exe constant)
WIRE_LEN = 0x20              # SPEC header 3 + body 29 == seeded dwSize

CASE = {
    'name': 'CMessageDisplayTextRef::UnmarshalMessage',
    'short': 'DisplayTextRef::Unmarshal',
    'exe': 0x4FC670,
    'ours': 'CMessageDisplayTextRef::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageDisplayTextRef',
    'this_size': 0x24,          # vptr + target/source ids + name/text refs
                                # + colors + marker + BOOLEAN, align 4
    'members': ('m_targetId', 'm_name', 'm_text', 'm_nameColor',
                'm_textColor', 'm_marker', 'm_moveToTop'),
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
    this = blk_alloc(0x24)
    pdata = blk_alloc(0x40)     # spec header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)    # one base, carved per side
    rarray = game + 0x3800      # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', WIRE_LEN))
    # m_targetId..m_moveToTop: poison so the compare shows what the
    # function itself wrote (m_sourceId and tail padding never touched).
    m.uc.mem_write(this + 4, b'\x99' * 0x20)
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pdata + 7, struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pdata + 0xB, struct.pack('<i', inp['name']))
    m.uc.mem_write(pdata + 0xF, struct.pack('<i', inp['text']))
    m.uc.mem_write(pdata + 0x13, struct.pack('<I', inp['nameColor']))
    m.uc.mem_write(pdata + 0x17, struct.pack('<I', inp['textColor']))
    m.uc.mem_write(pdata + 0x1B, struct.pack('<i', inp['marker']))
    m.uc.mem_write(pdata + 0x1F, struct.pack('<B', inp['moveToTop'] & 0xFF))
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
    # Find hit: full decode, plain id values, moveToTop set
    'set1-hit-full': dict(playerId=0x11111111, objectId=0x22222222,
                          localId=0x4001, findRet=1,
                          name=0x2A0100, text=0x2A0200,
                          nameColor=0x11, textColor=0x22,
                          marker=5, moveToTop=1),
    # Find miss: m_targetId <- INVALID_INDEX (localId written but unused),
    # rest of the wire still decodes
    'set2-find-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000,
                           localId=0x4001, findRet=0,
                           name=0x2A0300, text=0x2A0400,
                           nameColor=0x33, textColor=0x44,
                           marker=-1, moveToTop=0),
    # all-zero wire, hit with localId 0
    'set3-zero': dict(playerId=0, objectId=0, localId=0, findRet=1,
                      name=0, text=0, nameColor=0, textColor=0,
                      marker=0, moveToTop=0),
    # full-width / boundary values, high bit set in the BOOLEAN byte
    'set4-fullwidth': dict(playerId=-1, objectId=0x7F001, localId=-2,
                           findRet=1,
                           name=-1, text=0x7FFFFFFF,
                           nameColor=0xFF000001, textColor=0xFF000002,
                           marker=0x7FFFFFFF, moveToTop=0xFF),
    # negative marker and local id on the hit path
    'set5-negative': dict(playerId=0x99, objectId=0x12345678, localId=-1,
                          findRet=1,
                          name=0x2A0500, text=0x2A0600,
                          nameColor=0x55, textColor=0x66,
                          marker=-5, moveToTop=0x80),
}
