"""0x4F7AE0 CMessageAddAction::MarshalMessage emu case.

CMessageAddAction wire codec, twin of c500e10 (same CAIAction body; see
docs/evidence/4F7AE0.md).  Drives the full wire build: target GetShare dance (remotePlayerID/
remoteObjectID copied from the shared object), the dwSize walk over the
three CAIObjectTypes and the two action strings, then the buffer fill --
per-object (length-prefixed name via GetName/GetBuffer/memcpy, nine
selector bytes, class mask, instance-id dance, five special-case bytes),
the three specific ids, the two length-prefixed strings and m_dest.
Closes on UTIL_ASSERT(cnt == *dwSize).

Stubs mirror the source callees.  GetName is the compiler-traffic
divergence: the exe's loop calls it twice per object (VC6 never
materialized the sName temp ours spells out), so it is inline_ok on both
sides with per-side rets_writes feeding each call the matching planted
CStringData pointer (exe 9 calls, ours 6); the caller-side GetLength is
inlined on the exe and stubbed inline_ok on ours.  CString operator=
reduces to the shared-pointer assign primitive on both sides (exe 2
calls -- the loop copy is inlined -- ours 5).  Set/ctor are stubbed
no-ops on both sides, so both sides read the zeroed objectType temp:
the nine selectors, class mask and instance id compare as all-zero
(the c501420 degenerate-but-equal rule).  ours reaches the array through
its getters (stubbed inline_ok, returning the game_ptr the same trick
as c4fe3d0), the exe through inline mov chains.

Returns 'void'.  Sets: 'success' (all four dances hit, full buffer),
'retry-shared'/'retry-denied' (target dance retries then SUCCESS),
'target-fail' (rc=6 -> *dwSize=0, buffer untouched), 'instance-miss'
(instance dances rc=1 -> 0/INVALID_INDEX arm), 'all-zero' (empty names
and strings, zero fields, everything still consistent).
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
GETSTRING1 = 0x41E1B0      # exe CAIAction::GetString1 (sret CString)
GETSTRING2 = 0x452B90      # exe CAIAction::GetString2 (sret CString)
GETBUFFER = 0x7FCFFE       # exe CString::GetBuffer
OPERATOREQ = 0x7FCD07      # exe CString::operator=(const CString&)
CSTRINGDTOR = 0x7FCC1A     # exe CString::~CString
UTILASSERT = 0x780C00      # exe CUtil::UtilAssert

# exe CMessageAddAction::m_action (CAIAction) member offsets, from the
# 0x4F7AE0 listing.
O_ACTIONID = 0xC
O_SPEC = (0xC2, 0xC6, 0xCA)
O_DEST = (0xD6, 0xDA)

CASE = {
    'name': 'CMessageAddAction::MarshalMessage',
    'short': 'AddAction::Marshal',
    'exe': 0x4F7AE0,
    'ours': 'CMessageAddAction::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageAddAction',
    'this_size': 0x100,
    'members': ('m_targetId', 'm_action'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'getshare_orig': GETSHARE,
        'release_orig': RELEASESHARE,
        'caictor_orig': CAICTOR,
        'caiset_orig': CAISET,
        'getname_orig': GETNAME,
        'getstring1_orig': GETSTRING1,
        'getstring2_orig': GETSTRING2,
        'getbuffer_orig': GETBUFFER,
        'operatoreq_orig': OPERATOREQ,
        'cstringdtor_orig': CSTRINGDTOR,
        'assert_orig': UTILASSERT,
        'gbc_orig': CHITIN_GLOBAL,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'caiset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'getname_ours': ('map', '?GetName@CAIObjectType@@QBE?AVCString@@XZ'),
        'getstring1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'getstring2_ours': ('map', '?GetString2@CAIAction@@QBE?AVCString@@XZ'),
        'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'operatoreq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'caidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'ctor0_ours': ('map', '??0CString@@QAE@XZ'),
        'getlength_ours': ('map', '?GetLength@CString@@QBEHXZ'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getoarray_ours': ('map',
                           '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}

# GetShare call stream: target dance first, then one instance dance per
# loop iteration.  rets = per-call rc; wr = whether the object pointer is
# written through the &pObject slot.
SETS = {
    'success': dict(
        targetId=0x2A5, rets=[0, 0, 0, 0], wr=[True, True, True, True],
        player=0x11223344, remoteId=0x55667788,
        instPlayer=0x76543210, instRemote=-0x11223344,
        actionId=0x2C1, spec1=1, spec2=-2, spec3=0x7FFFFFFF,
        dest=(0x12345678, -0x80000000),
        names=(b'NPC001', b'', b'X'), strs=(b'REF1', b's2')),
    'retry-shared': dict(
        targetId=11, rets=[4, 0, 0, 0, 0], wr=[False, True, True, True, True],
        player=7, remoteId=-9, instPlayer=-1, instRemote=1,
        actionId=2, spec1=0, spec2=0, spec3=0,
        dest=(1, 2), names=(b'a', b'bb', b''), strs=(b'', b'S')),
    'retry-denied': dict(
        targetId=0x99, rets=[5, 5, 0, 0, 0, 0],
        wr=[False, False, True, True, True, True],
        player=-0x80000000, remoteId=0x7FFFFFFF,
        instPlayer=0x55AA55AA, instRemote=0x10001,
        actionId=0x7FFF, spec1=-1, spec2=-0x80000000, spec3=42,
        dest=(-3, 4), names=(b'Z', b'', b'longishname'), strs=(b'S1', b'')),
    'target-fail': dict(
        targetId=-1, rets=[6], wr=[False],
        player=0, remoteId=0, instPlayer=0, instRemote=0,
        actionId=0x1234, spec1=7, spec2=8, spec3=9,
        dest=(0, 0), names=(b'q', b'w', b'e'), strs=(b'r', b't')),
    'instance-miss': dict(
        targetId=0x1234, rets=[0, 1, 1, 1], wr=[True, False, False, False],
        player=0x66660, remoteId=-0x66660,
        instPlayer=0xDEAD0000, instRemote=0xBEEF0000,
        actionId=-2, spec1=0x7FFFFFFF, spec2=-3, spec3=0,
        dest=(0x55555555, -0x55555556),
        names=(b'N1', b'N2', b'N3'), strs=(b'str1', b'str2')),
    'all-zero': dict(
        targetId=0, rets=[0, 0, 0, 0], wr=[True, True, True, True],
        player=0, remoteId=0, instPlayer=0, instRemote=0,
        actionId=0, spec1=0, spec2=0, spec3=0,
        dest=(0, 0), names=(b'', b'', b''), strs=(b'', b'')),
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
        o_actionid, o_spec, o_dest = O_ACTIONID, O_SPEC, O_DEST
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        a_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        act = nested_offset
        o_actionid = act(pdb, 'CMessageAddAction', ('m_action', 'm_actionID'))
        o_spec = tuple(act(pdb, 'CMessageAddAction', ('m_action', name))
                       for name in ('m_specificID', 'm_specificID2',
                                    'm_specificID3'))
        o_dest = (act(pdb, 'CMessageAddAction', ('m_action', 'm_dest', 'x')),
                  act(pdb, 'CMessageAddAction', ('m_action', 'm_dest', 'y')))
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        game_ptr = game + (GAME_ARRAY - ours_array)
        # ours copies the name/string bytes through imported memcpy; the
        # exe stores them with inline rep movs (c4fe3d0 rule).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        # ours reaches the array through its getters (inline mov chains in
        # the exe); stubbed so the chain lands on the same rarray address.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_ptr}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getoarray_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY}})
        # ours' CString plumbing the exe inlines (c501420 rule).
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CString::GetLength', 'kind': 'code',
                    'addr': addrs['getlength_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'rets': [len(v) for v in inp['names']]
                            + [len(v) for v in inp['names']]
                            + [len(v) for v in inp['strs']]})
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['caidtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + a_game, struct.pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_object, struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))
    m.uc.mem_write(inst + o_player,
                   struct.pack('<I', inp['instPlayer'] & 0xFFFFFFFF))
    m.uc.mem_write(inst + o_object,
                   struct.pack('<I', inp['instRemote'] & 0xFFFFFFFF))

    # m_action plants: exe offsets are listing literals, ours from the PDB.
    m.set_this(o_actionid, struct.pack('<h', inp['actionId']))
    for o, v in zip(o_spec, (inp['spec1'], inp['spec2'], inp['spec3'])):
        m.set_this(o, struct.pack('<i', v))
    for o, v in zip(o_dest, inp['dest']):
        m.set_this(o, struct.pack('<i', v))

    # Planted CStringData blocks: three CAIObjectType names + two strings.
    dn = [_cstring_data(m.uc, v) for v in inp['names']]
    ds = [_cstring_data(m.uc, v) for v in inp['strs']]

    # GetShare: target dance, then one instance dance per iteration.  The
    # index arg is m_targetId / the stubbed-zero objectType temp, identical
    # on both sides; the &pObject slot is masked and receives the block.
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['rets'],
                'rets_writes': [[(2, [inst if i else obj])]
                                if ok else []
                                for i, ok in enumerate(inp['wr'])]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # CAIObjectType ctor + Set: stubbed no-ops on both sides, so both read
    # the zeroed objectType temp (c501420 degenerate-but-equal rule).
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['caiset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    # GetName: sret CString.  The exe's loop calls it twice per object (VC6
    # never materialized our sName temp) so it is inline_ok on both sides;
    # each call's rets_writes fills the sret slot with the planted CString
    # whose m_pchData is the matching CStringData.  EAX returns the slot.
    m.add_stub({'name': 'CAIObjectType::GetName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True, 'ret': 'arg0',
                'rets_writes': ([[(0, [d])] for d in (dn[0], dn[1], dn[2])]
                                + [[(0, [d])] for d in (dn[0], dn[0],
                                                        dn[1], dn[1],
                                                        dn[2], dn[2])]
                                if side == 'orig' else
                                [[(0, [d])] for d in (dn[0], dn[1], dn[2],
                                                      dn[0], dn[1], dn[2])])})
    for key, addr_key, dptr in (('CAIAction::GetString1', 'getstring1_' + side, ds[0]),
                                ('CAIAction::GetString2', 'getstring2_' + side, ds[1])):
        m.add_stub({'name': key, 'kind': 'code',
                    'addr': addrs[addr_key], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'ret': 'arg0',
                    'rets_writes': [[(0, [dptr])], [(0, [dptr])]]})
    # GetBuffer: five calls on both sides (three names, two strings), same
    # order; this is a stack CString (masked), the length arg is compared.
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'rets': dn + ds})
    # CString operator= reduces to the shared-pointer assign primitive
    # (exe 2 visible calls, ours 5; inline_ok both).
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['operatoreq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    return m
