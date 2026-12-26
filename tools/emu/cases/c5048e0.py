"""0x5048E0 CMessageRemoveReplies::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    UTIL_ASSERT(pData != NULL);                     (never fires here)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH;         (3 -- static load both
                                                     sides, no stub needed)
    playerId = *(DWORD*)(pData + 3);                (PLAYER_ID == DWORD,
                                                     BalDataTypes.h:9)
    objectId = *(DWORD*)(pData + 7);
    if (game->remoteObjectArray.Find(playerId, objectId, &localId) == 1)
        m_targetId = localId;                       (this +4)
    else
        m_targetId = INVALID_INDEX;                 (exe 0x851878 == -1;
                                                     NO early FALSE -- decode
                                                     continues, TRUE)
    len = *(SHORT*)(pData + 0xB);                   (sign-extended!)
    m_name = CString((char*)(pData + 0xD), len);    (temp ctor 0x7FA7F5 +
                                                     operator= 0x7FCD07 +
                                                     temp dtor 0x7FCC1A)
    m_entryIndex = *(int*)(pData + 0xD + len);      (this +0x10)
    m_marker     = *(int*)(pData + 0xD + len + 4);  (this +0x14)
    m_nameColor  = *(COLORREF*)(pData + 0xD + len + 8); (this +0x18)
    UTIL_ASSERT(cnt == dwSize);                     (cnt = 0x19 + len; never
                                                     fires: dwSize set equal)
    return TRUE;                                    (mov eax,1 always)

The Find miss is not fatal (INVALID_INDEX, body still decoded) -- same
shape as c503cb0, minus the dead CAIObjectType local, plus the CString
m_name lane (member offsets identical to c504740's same-class Marshal).

The CString temp is stubbed at the real ctor/operator=/dtor pair on both
sides, so the wire layout is pinned by the compared CALL args: the ctor's
(pData + 0xD STACK*/arg token, len immediate) and operator='s receiver
(&m_name = this+0xC, identical blk address each side).  m_name keeps its
planted bytes (no real copy runs on either side); m_targetId /
m_entryIndex / m_marker / m_nameColor stores land in the state
comparison.  Find's out-param is a plain stack local on both sides.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`
(src/CMessage.h): TRUE on every path, both sides.
"""

import struct
from pathlib import Path

# exe side: the frozen binary's own offsets (c503cb0/c504740 pins, still
# current).  ours side: resolved live from the build's PDB in build().
CHITIN_GAME_ORIG = 0x1C54   # CBaldurChitin::m_pObjectGame -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # CInfGame embedded remote array

CASE = {
    'name': 'CMessageRemoveReplies::UnmarshalMessage',
    'short': 'MsgRemoveReplies::Unmarshal',
    'exe': 0x5048E0,
    'ours': ('map', '?UnmarshalMessage@CMessageRemoveReplies@@UAEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessageRemoveReplies',
    'this_size': 0x1C,        # 0xC head + CString + 3 LONGs (c504740)
    'members': ('m_targetId', 'm_name', 'm_entryIndex', 'm_marker',
                'm_nameColor'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'find_orig': 0x59B300,
              'find_ours': ('map',
                            '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
              'ctorptrlen_orig': 0x7FA7F5,
              'ctorptrlen_ours': ('map', '??0CString@@QAE@PBDH@Z'),
              'cstringassign_orig': 0x7FCD07,
              'cstringassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_rarray = layout.our_offsets(
            pdb, 'CInfGame')['m_cRemoteObjectArray'][0]
        msg = layout.our_offsets(pdb, 'CMessageRemoveReplies')
        assert msg['m_name'][0] == 0xC, 'm_name moved'
        assert msg['m_entryIndex'][0] == 0x10, 'm_entryIndex moved'
        assert msg['m_marker'][0] == 0x14, 'm_marker moved'
        assert msg['m_nameColor'][0] == 0x18, 'm_nameColor moved'
        assert layout.our_offsets(
            pdb, 'CMessage')['m_targetId'][0] == 4, 'm_targetId moved'
    else:
        chitin_game, game_rarray = CHITIN_GAME_ORIG, GAME_RARRAY_ORIG
    BLK_PTR[0] = BLK_LO
    rl = len(inp['name'])
    wire_len = 0x19 + rl                  # closing assert: cnt == dwSize
    this = blk_alloc(0x1C)
    pdata = blk_alloc(0x40)               # header at +0..2, wire at +3..
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # one base, carved per side
    rarray = game + 0x3800                # fixed both sides
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pData', pdata, 0x40, 'ref'), ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', wire_len))
    # poison every member UnmarshalMessage writes (c503cb0 pattern)
    m.set_this(4, struct.pack('<I', 0xDEADBEEF))          # m_targetId
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0xDEADC0DE))  # m_name
    m.uc.mem_write(this + 0x10, struct.pack('<I', 0x11111111))
    m.uc.mem_write(this + 0x14, struct.pack('<I', 0x22222222))
    m.uc.mem_write(this + 0x18, struct.pack('<I', 0x33333333))
    m.uc.mem_write(pdata + 0, b'\xC7\xC6\xC5')            # spec header, skipped
    m.uc.mem_write(pdata + 3, struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 7, struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(pdata + 0xB, struct.pack('<h', rl))
    m.uc.mem_write(pdata + 0xD, inp['name'])
    m.uc.mem_write(pdata + 0xD + rl, struct.pack('<i', inp['entry']))
    m.uc.mem_write(pdata + 0x11 + rl, struct.pack('<i', inp['marker']))
    m.uc.mem_write(pdata + 0x15 + rl, struct.pack('<I', inp['color']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'writes': [(2, [inp['localId']])],
                            'ret': inp['findRet']}})
    # a real CString ctor returns `this` (the temp's address); top-level
    # ret 'ecx' (machine.py:438) hands back the this-pointer ECX already
    # holds, exactly what the real ctor does (c503cb0 pattern).
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorptrlen_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstringassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    # temp CString dtor: one call site on the exe; ours may fold -- inline_ok
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    return m


SETS = {
    # Find hit: m_targetId = localId; plain 5-byte name, positive trailers
    'set1-hit': dict(playerId=0xAAAA, objectId=0x3333, localId=0x777,
                     findRet=1, name=b'HELLO', entry=2, marker=3, color=0x40),
    # Find miss: m_targetId = -1 (INVALID_INDEX), body still decoded, TRUE
    'set2-miss': dict(playerId=0x7FFFFFFF, objectId=-0x80000000, localId=-1,
                      findRet=0, name=b'BYE', entry=-5, marker=-7,
                      color=0xFF),
    # empty name: length word 0, trailer starts right at +0xD, zero trailer
    'set3-empty-name': dict(playerId=0, objectId=-1, localId=0x777,
                            findRet=1, name=b'', entry=0, marker=0, color=0),
    # odd length exercises nothing special but pins the SHORT read sign,
    # full-width trailers
    'set4-odd-name': dict(playerId=0x99, objectId=0x7F001, localId=0x777,
                          findRet=1, name=b'ODD', entry=0x7FFFFFFF,
                          marker=-0x80000000, color=0xFFFFFF),
    # boundary length 8 with full-width ids, miss, full-width trailers
    'set5-fullwidth': dict(playerId=-5, objectId=0x7F001, localId=-2,
                           findRet=0, name=b'12345678', entry=-1,
                           marker=0x12345678, color=0x89ABCDEF),
}
