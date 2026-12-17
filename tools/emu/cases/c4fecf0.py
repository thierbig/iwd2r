"""0x4FECF0 CMessageEnterStoreMode::MarshalMessage emu case.

Drives the two-CAIObjectType store-mode wire build: target GetShare dance
(retry while SHARED/DENIED; on failure the marshal does NOT zero *dwSize
and continues with the (0, INVALID_INDEX) pair), CResRef::CopyToString of
m_cResStore into a CString, the dwSize pass over the store resref and the
proprietor/customer names, then the wire writes: target remote pair,
length-prefixed store resref, and two blocks (name length + bytes, nine
selector bytes, class mask, instance remote pair with its own GetShare
dance/fallback, five special-case bytes), closed by UTIL_ASSERT(cnt ==
*dwSize).

Fixture mirrors the sibling message codecs.  The exe size pass calls
GetName directly on m_cAIProprietor/m_cAICustomer and calls Set only in
the wire loop; our source calls Set in the size pass too and gets
m_sName into a local CString.  The stubs absorb those compiler-shape
differences: CAIObjectType::Set and GetName are inline_ok with per-side
GetName rets_writes (exe 6 calls: size P,C + per-block length/write;
ours 4 calls: size P,C + one per block).  Set/ctor are no-ops on both
sides so the zeroed temp supplies all-zero selectors/class mask/special
case.  CopyToString writes a planted CStringData pointer into `name`;
GetBuffer is recorded (3 calls, same order, lengths compared) and returns
the planted data pointer; GetName lengths come from the planted headers.
ours-only CResRef default/copy-assign and CString default ctor are
inline_ok no-ops (the exe inlines the copy: `m_cResStore.CopyToString`
directly); ours' imported memcpy and the GetObjectGame/GetObjectArray
getters are inline_ok with the same game base.  ReleaseShare/GetShare
share the c4fe3d0 fixture; GetShare rets/rets_writes script the target
dance then one instance dance per block.

Returns 'void'.  Sets: 'success', 'retry-shared', 'target-fail' (rc=6 ->
(0,-1) target pair, size still written), 'instance-fallback' (target
DENIED twice; block 0 instance rc=6 -> (0,-1); block 1 hit),
'lengths-edge' (8-byte resref, 8-byte + empty names), 'all-zero'.
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC   # exe g_pBaldurChitin (.data)
CHITIN_GAME = 0x1C54       # exe CChitin+0x1C54 -> CInfGame
GAME_ARRAY = 0x372C        # exe CInfGame embedded CGameObjectArray
GETSHARE = 0x599A50        # exe CGameObjectArray::GetShare
RELEASESHARE = 0x599E70    # exe CGameObjectArray::ReleaseShare
CAICTOR = 0x40AE80         # exe CAIObjectType 11-arg ctor
CAISET = 0x40B6E0          # exe CAIObjectType::Set(const CAIObjectType&)
GETNAME = 0x40CAC0         # exe CAIObjectType::GetName (sret CString)
COPYTOSTRING = 0x78A9F0    # exe CResRef::CopyToString(CString&)
GETBUFFER = 0x7FCFFE       # exe CString::GetBuffer
CSTRINGDTOR = 0x7FCC1A     # exe CString::~CString
UTILASSERT = 0x780C00      # exe CUtil::UtilAssert

CASE = {
    'name': 'CMessageEnterStoreMode::MarshalMessage',
    'short': 'EnterStoreMode::Marshal',
    'exe': 0x4FECF0,
    'ours': 'CMessageEnterStoreMode::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageEnterStoreMode',
    'this_size': 0x100,
    'members': ('m_targetId', 'm_cAIProprietor', 'm_cAICustomer',
                'm_cResStore'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'getshare_orig': GETSHARE,
        'release_orig': RELEASESHARE,
        'caictor_orig': CAICTOR,
        'caiset_orig': CAISET,
        'getname_orig': GETNAME,
        'copytostring_orig': COPYTOSTRING,
        'getbuffer_orig': GETBUFFER,
        'cstringdtor_orig': CSTRINGDTOR,
        'assert_orig': UTILASSERT,
        'gbc_orig': CHITIN_GLOBAL,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'caidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'caiset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'getname_ours': ('map', '?GetName@CAIObjectType@@QBE?AVCString@@XZ'),
        'copytostring_ours': ('map',
                              '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctor0_ours': ('map', '??0CString@@QAE@XZ'),
        'cresctor_ours': ('map', '??0CResRef@@QAE@XZ'),
        'cresop_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getoarray_ours': ('map',
                           '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}

# plan entries are (GetShare rc, object written through the &pObject slot):
# None = no write (retry/fail), 0 = target object, 1 = instance object.
SETS = {
    'success': dict(
        targetId=0x1234, resref=b'STORE01', names=(b'PROP', b'CUST'),
        plan=[(0, 0), (0, 1), (0, 1)],
        player=0x11223344, remoteId=-0x55667788,
        instPlayer=0x76543210, instRemote=0x0F1E2D3C),
    'retry-shared': dict(
        targetId=11, resref=b'AB', names=(b'a', b'bb'),
        plan=[(4, None), (0, 0), (0, 1), (0, 1)],
        player=7, remoteId=-9, instPlayer=-1, instRemote=1),
    'target-fail': dict(
        targetId=-1, resref=b'ZZ', names=(b'Q', b'W'),
        plan=[(6, None), (0, 1), (0, 1)],
        player=0xDEADBEEF, remoteId=0xBAADF00D,
        instPlayer=0x55AA55AA, instRemote=0x10001),
    'instance-fallback': dict(
        targetId=0x99, resref=b'ODD', names=(b'N1', b'LONGISH'),
        plan=[(5, None), (5, None), (0, 0), (6, None), (0, 1)],
        player=-0x80000000, remoteId=0x7FFFFFFF,
        instPlayer=0x2468ACE0, instRemote=-0x13579BDF),
    'lengths-edge': dict(
        targetId=0x77, resref=b'AX1X2X3X', names=(b'12345678', b''),
        plan=[(0, 0), (0, 1), (0, 1)],
        player=0x0F0F0F0F, remoteId=-0x02020202,
        instPlayer=0x7F001, instRemote=-2),
    'all-zero': dict(
        targetId=0, resref=b'', names=(b'', b''),
        plan=[(0, 0), (0, 1), (0, 1)],
        player=0, remoteId=0, instPlayer=0, instRemote=0),
}


def _cstring_data(uc, val):
    """Plant a VC6 CStringData block for val; return the data pointer."""
    from machine import blk_alloc
    hdr = blk_alloc(12 + len(val) + 1)
    uc.mem_write(hdr, struct.pack('<iii', 1, len(val), len(val)) + val + b'\0')
    return hdr + 12


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    pp = blk_alloc(4)                       # BYTE** pData: points at buf
    buf = blk_alloc(0x200)
    pdw = blk_alloc(4)                      # DWORD* dwSize: sentinel
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x80)                   # shared target object
    inst = blk_alloc(0x80)                  # shared per-instance object
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))

    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))

    if side == 'orig':
        a_game = CHITIN_GAME
        o_player, o_object = 0x62, 0x66
        game_ptr = game
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, struct.pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_object,
                   struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))
    m.uc.mem_write(inst + o_player,
                   struct.pack('<I', inp['instPlayer'] & 0xFFFFFFFF))
    m.uc.mem_write(inst + o_object,
                   struct.pack('<I', inp['instRemote'] & 0xFFFFFFFF))

    # Planted CStringData blocks: store resref + two CAIObjectType names.
    rd_store = _cstring_data(m.uc, inp['resref'])
    dn = [_cstring_data(m.uc, v) for v in inp['names']]

    # GetShare: target dance, then one instance dance per block.  reuses the
    # c4fe3d0 scripts; distinct planted objects per call.
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': [rc for rc, _w in inp['plan']],
                'rets_writes': [[(2, [inst if w == 1 else obj])]
                                if w is not None else []
                                for _rc, w in inp['plan']]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # CAIObjectType ctor + Set: no-ops on both sides; Set is inline_ok
    # because our size pass also calls it (exe inlines that normalization).
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['caiset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'inline_ok': True, 'default': {'ret': 0}})
    # GetName: sret CString on a stack slot.  exe 6 calls (size P,C then
    # block0 twice, block1 twice); ours 4 (size P,C then once per block).
    exe_wr = [[(0, [d])] for d in (dn[0], dn[1], dn[0], dn[0],
                                   dn[1], dn[1])]
    ours_wr = [[(0, [d])] for d in (dn[0], dn[1], dn[0], dn[1])]
    m.add_stub({'name': 'CAIObjectType::GetName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True, 'ret': 'arg0',
                'rets_writes': exe_wr if side == 'orig' else ours_wr})
    # CopyToString(name): writes the planted store-resref data pointer into
    # the CString& name argument.  this differs (exe this+0x84, ours local
    # res), hence inline_ok; the argument still receives the same pointer.
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'writes': [(0, [rd_store])], 'ret': 0}})
    # GetBuffer: recorded on both sides (name then block0/block1), same
    # length args; returns each planted CStringData pointer.
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'rets': [rd_store, dn[0], dn[1]]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    if side == 'ours':
        # ours' local CResRef/CString default ctors and the CResRef copy
        # assignment (exe folded res = m_cResStore into a direct call) are
        # compiler/layout traffic absent from the exe.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                    'addr': addrs['cresctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CResRef::operator=(CResRef)',
                    'kind': 'code', 'addr': addrs['cresop_ours'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['caidtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_ptr}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getoarray_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY}})
    return m
