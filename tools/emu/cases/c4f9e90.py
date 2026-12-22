"""CMessageClearDialogActions::UnmarshalMessage (0x4F9E90) -- ours vs exe.

exe (annotated listing /tmp/t183/4F9E90.txt): pData NULL assert
(UtilAssert 0x182b, CMessage.cpp:6187); payload starts at
pData + CNetwork::SPEC_MSG_HEADER_LENGTH -- the exe loads [0x85E670]
(== 3, image value on both sides, asserted not planted per c42aba0)
and reads remotePlayerID at +3, remoteObjectID at +7.  The Find
receiver is built inline: [0x8CF6DC] -> +0x1C54 -> +0x375A, i.e. game
+ m_cRemoteObjectArray.  Find(playerID, objectID, &localObjectID)
(callee 0x59B300) == TRUE -> [this+4] = localObjectID, return TRUE;
miss -> return FALSE with m_targetId untouched.  Tail assert 0x1841
(cnt == dwSize, CMessage.cpp:6209) fires only when dwSize != 11; the
fixture always passes dwSize = 11 so both asserts stay non-firing --
UtilAssert is stubbed noreturn to fail loudly if that ever changes.
ret 8 (thiscall, two stack args).

Fixture: 11-byte wire (3 header bytes + playerID + objectID), dwSize
11, this 0xC with m_targetId preseeded 0x11111111 so the miss sets
prove the copy is gated.  Find is stubbed (writes the out slot, rets
scripted for miss).  ours reaches the array via its real accessors:
GetObjectGame is stubbed (ours-only, inline_ok) to return
game + (0x375A - live m_cRemoteObjectArray) so ours' lea lands on the
exe's Find receiver (c4f8fa0 precedent).
"""
import struct
from pathlib import Path

VAN_GAME_MEMBER = 0x1C54     # exe CBaldurChitin::m_pObjectGame
VAN_FIND_TARGET = 0x375A     # exe CInfGame::m_cRemoteObjectArray
WIRE = 11                    # SPEC_MSG_HEADER_LENGTH(3) + DWORD + LONG

CASE = {
    'name': 'CMessageClearDialogActions::UnmarshalMessage',
    'short': 'wire 11B -> Find seam -> m_targetId or FALSE',
    'exe': 0x4F9E90,
    'ours': 'CMessageClearDialogActions::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageClearDialogActions',
    'this_size': 0xC,
    'members': ('m_targetId',),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              # ours-only inline_ok: the accessor replaces vanilla's inline
              # chitin read; ret scripted in build()
              'gog_ours': ('map',
                           '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ')},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    wire = blk_alloc(WIRE)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(VAN_GAME_MEMBER + 4)
    game = blk_alloc(0x3900)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC,
                [('pData', wire, WIRE, 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0x11111111))
    b = bytearray(WIRE)
    b[0:3] = b'\x5A\xA5\x00'                        # sub-header (skipped)
    struct.pack_into('<I', b, 0x03, inp['pid'] & 0xFFFFFFFF)
    struct.pack_into('<I', b, 0x07, inp['oid'] & 0xFFFFFFFF)
    m.uc.mem_write(wire, bytes(b))
    m.uc.mem_write(dwsize, struct.pack('<I', WIRE))
    m.uc.mem_write(chitin + VAN_GAME_MEMBER, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    find = {'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
            'addr': addrs['find_' + side], 'conv': 'thiscall',
            'nargs': 3, 'pop': 12,
            'default': {'writes': [(2, [inp['localId']])], 'ret': 1}}
    if inp['find_rets']:
        find['rets'] = inp['find_rets']
    m.add_stub(find)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side != 'orig':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        roa = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    # exe's Find this = G+0x375A; ours then leas
                    # [eax + m_cRemoteObjectArray] (live-resolved)
                    'default': {'ret': game + (VAN_FIND_TARGET - roa)},
                    'inline_ok': True})
    return m


W = dict(pid=0x51, oid=0x1002, localId=0x6C1F, find_rets=None)

SETS = {
    # Find hit: localObjectID lands in m_targetId (was 0x11111111)
    'set1-hit': dict(W),
    # full-width wire ids, negative localId into m_targetId
    'set2-ids-extreme': dict(W, pid=0xFFFFFFFF, oid=0x7F7F7F7F,
                             localId=-1),
    # Find miss (ret 0): early FALSE, m_targetId keeps the sentinel
    'set3-miss': dict(W, find_rets=[0]),
    # miss under a different payload: still no m_targetId write
    'set4-miss-alt-payload': dict(W, pid=0xDEADBEEF, oid=0x0BADF00D,
                                  find_rets=[0]),
}
