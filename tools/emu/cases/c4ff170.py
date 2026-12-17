"""0x4FF170 CMessageEnterStoreMode::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    CAIObjectType type;                                (11-arg ctor stub no-op)
    UTIL_ASSERT(pData != NULL);                        (noreturn stub; null set)
    cursor = SPEC_MSG_HEADER_LENGTH (3);               (bytes [0:3] skipped)
    Find(player, remote, &local) == TRUE               (target miss is NOT
        ? m_targetId = local : m_targetId = -1          fatal: continues)
    length = pData[cursor++];                          (one-byte resref length)
    copy length bytes into zeroed 9-byte stack buffer; (ours imports memcpy,
        m_cResStore = CString(buf, min(length,8))        exe inlines rep movs;
        (exe calls CResRef::operator=(const CString&))   stubbed store_this
                                                         writes the uppercased
                                                         8-byte resref to
                                                         m_cResStore at +0x84)
    for block in 0..1:
        nameLen = *(SHORT*)(pData+cursor); cursor += 2; (ours bounds copy 32)
        CString name(pData+cursor, nameLen);             (ctor this/ptr/len
        type.m_sName = name;                              compared: pData+cursor
        cursor += nameLen;                                pins each name offset)
        9 selector bytes; DWORD class mask;              (read into type temp)
        instance player/remote dwords; cursor += 8;
        Find(...) == TRUE -> type.m_nInstance = local;
        else if pair == (0, INVALID_INDEX(-1)) -> m_nInstance = -1;
        else return FALSE;                               (reject: partial writes
                                                          to m_targetId and
                                                          m_cResStore survive)
        SetSpecialCase(pData+cursor); cursor += 5;       (arg pins cursor)
        m_cAIProprietor/Set(type) or m_cAICustomer/Set(type);
    UTIL_ASSERT(cursor == dwSize);
    return TRUE;

The fixture mirrors c501420/c5073c0: g_pBaldurChitin -> fake CInfGame whose
embedded remote array sits at a common absolute address on both sides (exe
computes [chitin+0x1C54]+0x375A inline; ours calls GetObjectGame, whose
inline_ok stub returns rarray - live_PDB_remote_array_offset, and the
compiler-added lea lands on the same array).  Find's out-param is a plain
stack local; rets/rets_writes script target + two instance finds.  The
exe's CString_ConstructWithLength/operator=/destructor map to ours'
CString ctor/operator=/dtor; ctor calls are recorded (buffer token =
pData+offset for block names, length compared), operator= is recorded,
dtors are inline_ok (the exe folds CAIObjectType's dtor into CString
dtors, ours calls ??1CAIObjectType).  CResRef::operator= is a store_this
stub: both sides' `m_cResStore = CString(...)` calls it with ECX at
this+0x84, so the stub writes the uppercased zero-padded 8-byte resref and
the final this-state comparison sees it.  Set is a no-op with its this
masked; SetSpecialCase stays recorded to pin the wire cursor.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`: TRUE on
decode, FALSE when an instance pair is neither found nor (0, -1).  Sets:
'set1-full-decode', 'set2-target-miss' (target Find miss -> m_targetId -1,
TRUE), 'set3-instance-sentinel' (miss with (0,-1) -> continues),
'set4-instance-reject-player' (block 0 miss non-sentinel -> FALSE),
'set5-instance-reject-remote' (block 1 reject after block 0 Set),
'set6-empty-edge', 'set7-pdata-null' (assert terminates both),
'set8-dwsize-mismatch' (final assert terminates both).
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54   # exe CChitin+0x1C54 -> CInfGame*
GAME_RARRAY_ORIG = 0x375A   # exe embedded CGameRemoteObjectArray
THIS_SIZE = 0x100

CASE = {
    'name': 'CMessageEnterStoreMode::UnmarshalMessage',
    'short': 'EnterStoreMode::Unmarshal',
    'exe': 0x4FF170,
    'ours': 'CMessageEnterStoreMode::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterStoreMode',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_cAIProprietor', 'm_cAICustomer', 'm_cResStore'),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'find_orig': 0x59B300,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'ctorstr_orig': 0x7FA7F5,
        'ctorstr_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'cresop_orig': 0x78ACC0,
        'cresop_ours': ('map', '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
        'cstrassign_orig': 0x7FCD07,
        'cstrassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstringdtor_orig': 0x7FCC1A,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'caictor_orig': 0x40AE80,
        'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'caidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'spcase_orig': 0x40D430,
        'spcase_ours': ('map', '?SetSpecialCase@CAIObjectType@@QAEXPBE@Z'),
        'set_orig': 0x40B6E0,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'memcpyiat_ours': ('import', 'memcpy'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def _blk(name=b'', sel=(0, 0, 0, 0, 0, 0, 0, 0, 0), mask=0, player=0, obj=0,
         special=b'\0\0\0\0\0'):
    return dict(name=name, sel=sel, mask=mask, player=player, obj=obj,
                special=special)


def _wire(inp):
    w = bytearray(b'\xC7\xC6\xC5')          # spec header, skipped
    w += struct.pack('<ii', inp['player'], inp['target'])
    rr = inp['resref']
    w += bytes([len(rr)]) + rr
    for blk in inp['blocks']:
        nm = blk['name']
        w += struct.pack('<h', len(nm)) + nm
        w += bytes(blk['sel'])
        w += struct.pack('<I', blk['mask'] & 0xFFFFFFFF)
        w += struct.pack('<ii', blk['player'], blk['obj'])
        w += bytes(blk['special'])
    return bytes(w)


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
    wire = _wire(inp)
    wire_len = len(wire)
    null = inp.get('null', False)
    this = blk_alloc(THIS_SIZE)
    if null:
        pdata = blk_alloc(4)                 # zeroed -> 'val' pushes NULL
        pdata_size = 4
    else:
        pdata = blk_alloc(max(0x100, wire_len))
        pdata_size = max(0x100, wire_len)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(CHITIN_GAME_ORIG + 4)
    game = blk_alloc(0x3900)
    rarray = game + 0x3800
    game_side = rarray - game_rarray
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pData', pdata, pdata_size,
                  'val' if null else 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I', inp.get('dwOverride', wire_len)))
    if not null:
        m.uc.mem_write(pdata, wire)
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEADBEEF))
    # poison the CAIObjectType members / resref; Set is stubbed no-op and
    # operator= overwrites m_cResStore via store_this
    m.uc.mem_write(this + off['m_cAIProprietor'], b'\x99' * 0x3C)
    m.uc.mem_write(this + off['m_cAICustomer'], b'\x88' * 0x3C)
    m.uc.mem_write(this + off['m_cResStore'], b'\x77' * 8)
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    rets = inp['findRets']
    locs = inp['findLocals']
    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': rets,
                'rets_writes': [[(2, [loc])] if ret == 1 else []
                                for ret, loc in zip(rets, locs)]})
    # CString_ConstructWithLength / ??0CString(PBDH): recorded; ECX this
    # stack slot, stack args (buffer pointer, length).
    m.add_stub({'name': 'CString::CString(char*,int)', 'kind': 'code',
                'addr': addrs['ctorstr_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    # m_cResStore = CString(...): store the uppercased, zero-padded 8-byte
    # resref through ECX (m_cResStore at this+0x84 both sides).  The two
    # stack args are the hidden CResRef sret slot and the temp CString&.
    rr = (inp['resref'] + b'\0' * 8)[:8]
    rr = bytes((c - 0x20) if 0x61 <= c <= 0x7a else c for c in rr)
    v0 = struct.unpack('<I', rr[:4])[0]
    v1 = struct.unpack('<I', rr[4:])[0]
    m.add_stub({'name': 'CResRef::operator=(const CString&)', 'kind': 'code',
                'addr': addrs['cresop_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'action': 'store_this', 'stores': [(0, 4, v0), (4, 4, v1)],
                'ret': 0})
    # CString operator= (type.m_sName = temp): recorded; both args stack.
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['cstrassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::SetSpecialCase', 'kind': 'code',
                'addr': addrs['spcase_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    if side == 'ours':
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['caidtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game_side},
                    'inline_ok': True})
    return m


SETS = {
    # full decode: target + both instance Finds hit; lower-case resref gets
    # uppercased into m_cResStore; distinct blocks and long special bytes
    'set1-full-decode': dict(
        player=0xAAAA, target=0x3333, resref=b'store01',
        blocks=[_blk(b'NPC001', (1, 2, 3, 4, 5, 6, 7, 8, 9), 0x0F,
                     0x11, 0x22, b'\x01\x02\x03\x04\x05'),
                _blk(b'', (0xFF,) * 9, 0x80000000, -1, -2, b'\xAA' * 5)],
        findRets=[1, 1, 1], findLocals=[0x777, 0x888, 0x999]),
    # target Find miss: m_targetId = -1, decode still completes TRUE
    'set2-target-miss': dict(
        player=0x7FFFFFFF, target=-0x80000000, resref=b'AB',
        blocks=[_blk(b'X', (1,) * 9, 0xFFFFFFFF, 0x7FFFFFFF, -0x80000000,
                     b'\x55\x66\x77\x88\x99'),
                _blk(b'12345678', (0x7F,) * 9, 1, 0, -1, b'\x00\xFF\x80\x7F\x40')],
        findRets=[0, 1, 1], findLocals=[0x777, 0x2468, 0x1357]),
    # block 0 instance Find misses with the (0, -1) sentinel -> m_nInstance
    # = -1 and decoding continues; block 1 hits
    'set3-instance-sentinel': dict(
        player=0x1234, target=0x5678, resref=b'oddx',
        blocks=[_blk(b'B2', (2,) * 9, 0x10, 0, -1, b'\x11\x22\x33\x44\x55'),
                _blk(b'C3D4E5F6', (3,) * 9, 0x20, 0x99, 0xAA,
                     b'\x7F\x80\xFF\x00\x55')],
        findRets=[1, 0, 1], findLocals=[0x777, 0, 0xAAA]),
    # block 0 instance pair misses and is not the sentinel (player nonzero):
    # FALSE after target/m_resStore writes and the block-0 reads
    'set4-instance-reject-player': dict(
        player=0x55, target=0x66, resref=b'RR',
        blocks=[_blk(b'A', (4,) * 9, 0x1234, 5, -1, b'\x01\x02\x03\x04\x05'),
                _blk(b'B', (5,) * 9, 0x2345, 0x77, 0x88, b'\x06\x07\x08\x09\x0A')],
        findRets=[1, 0], findLocals=[0x777, 0]),
    # block 1 rejects (remote not -1) after block 0 succeeded and Set ran
    'set5-instance-reject-remote': dict(
        player=0x99, target=0x7F001, resref=b'REJ',
        blocks=[_blk(b'OK0', (6,) * 9, 0x1010, 0x12, 0x34,
                     b'\x10\x20\x30\x40\x50'),
                _blk(b'NO1', (7,) * 9, 0x2020, 0, 0x1234,
                     b'\x60\x70\x80\x90\xA0')],
        findRets=[1, 1, 0], findLocals=[-2, 0x55, 0]),
    # all-zero boundary: empty resref, empty names, zero fields; Find hits
    # with zero locals
    'set6-empty-edge': dict(
        player=0, target=0, resref=b'',
        blocks=[_blk(), _blk()],
        findRets=[1, 1, 1], findLocals=[0, 0, 0]),
    # pData == NULL: both sides terminate at the first UtilAssert (noreturn
    # stub; the exe's real assert returns and would deref NULL -- documented
    # c501420 convention)
    'set7-pdata-null': dict(
        player=0xAAAA, target=0x3333, resref=b'NULL',
        blocks=[_blk(), _blk()],
        findRets=[0], findLocals=[0], null=True),
    # dwSize longer than the walked cursor: full decode then the closing
    # cnt == dwSize assert terminates both sides
    'set8-dwsize-mismatch': dict(
        player=0xAAAA, target=0x3333, resref=b'AB',
        blocks=[_blk(b'NPC001', (1, 2, 3, 4, 5, 6, 7, 8, 9), 0xF, 0x11, 0x22),
                _blk()],
        findRets=[1, 1, 1], findLocals=[0x777, 0x888, 0x999],
        dwOverride=0x200),
}
