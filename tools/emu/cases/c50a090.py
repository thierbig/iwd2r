"""0x50A090 CMessageSetTrigger::UnmarshalMessage(BYTE* pData, DWORD dwSize).

    CAIObjectType objectType(0,...,0,-1,0,0);          (11-arg ctor, stubbed
        no-op both sides; the temp lives on the stack)
    UTIL_ASSERT(pData != NULL);                        (noreturn stub; null set
        stops both sides at the same assert after the ctor)
    cnt = CNetwork::SPEC_MSG_HEADER_LENGTH (3);
    player/remoteId = *(int*)(pData+cnt) ...;
    if (Find(player, remoteId, &local) != TRUE) return FALSE;
    m_targetId = local;                                (this+4)
    m_trigger.m_triggerID = SHORT(pData+cnt);          (this+0xC)
    m_trigger.m_specificID = int(pData+cnt);           (this+0xE)
    objectType.m_sName = CString(pData+cnt, nameLength);
        (ctor + operator= stubbed; args pin the wire pointer and length.
         ours clamps the name copy to SCRIPTNAME_SIZE=32 (P4-10), the exe
         does not; every driven set keeps nameLength <= 32)
    9 selector bytes, classMask DWORD, instance player/remote pair;
    if (Find(...) == TRUE) instance = local;           (Find out slot)
    else if (player==0 && remote==-1) instance = -1;   (INVALID_INDEX arm)
    else return FALSE;                                 (mid-decode reject)
    SetSpecialCase(pData+cnt);                         (arg = wire+offset)
    m_trigger.m_triggerCause.Set(objectType);          (this+0x12)
    m_trigger.m_flags/specific2/3 = 3 x LONG;          (this+0x4E/52/56)
    string1/string2: SHORT len + bytes -> CString(ptr,len) + operator=
        into this+0x5A / this+0x5E
    UTIL_ASSERT(cnt == dwSize); return TRUE;

Stubs mirror the source callees: Find scripted rets/rets_writes; the
CString (ptr,len) ctor, CString::operator=, CAIObjectType ctor,
SetSpecialCase and Set no-op (state observed through `this` writes,
Find args/out, and the wire-offset args of the ctor/SetSpecialCase);
CString-and-CAIObjectType dtors inline_ok so the exe's inlined dtor calls
(VC6 calls CString_Destruct twice at the tail) and ours' outlined
CAIObjectType dtor drop out of the call compare.

Fixture: g_pBaldurChitin -> fake chitin -> fake game; the exe inlines
game+0x375A (CGameRemoteObjectArray), ours inlines game+0x3728 (live PDB
offset).  Each side's game pointer is biased so both land on one shared
array block at game+0x3800; Find's `this` therefore compares equal.
pData passed to Unmarshal includes the 3-byte SPEC_MSG_HEADER (test
tests/test_message_set_trigger.cpp); payload starts at +3.

Returns 'u32' -- `virtual BOOL UnmarshalMessage(BYTE*, DWORD)`.
Sets: full-decode, target-miss, instance-miss, instance-absent (sentinel
pair, TRUE), all-zero, edge-values, dwsize-mismatch (assert), pdata-null
(assert).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC
CHITIN_GAME = 0x1C54
GAME_RARRAY = 0x375A       # exe CInfGame embedded CGameRemoteObjectArray
FIND = 0x59B300            # exe CGameRemoteObjectArray::Find
CAICTOR = 0x40AE80         # exe CAIObjectType 11-arg ctor
CAISET = 0x40B6E0          # exe CAIObjectType::Set
SETSPECIAL = 0x40D430      # exe CAIObjectType::SetSpecialCase
CTORSTR = 0x7FA7F5         # exe CString(char const*, int)
OPERATOREQ = 0x7FCD07      # exe CString::operator=
CSTRINGDTOR = 0x7FCC1A     # exe CString::~CString
UTILASSERT = 0x780C00

CASE = {
    'name': 'CMessageSetTrigger::UnmarshalMessage',
    'short': 'SetTrigger::Unmarshal',
    'exe': 0x50A090,
    'ours': 'CMessageSetTrigger::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetTrigger',
    'this_size': 0x62,
    'members': ('m_targetId', 'm_sourceId', 'm_trigger'),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'chitin_orig': CHITIN_GLOBAL,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'find_orig': FIND,
        'find_ours': ('map', '?Find@CGameRemoteObjectArray@@QAEHIHAAH@Z'),
        'caictor_orig': CAICTOR,
        'caictor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'setspecial_orig': SETSPECIAL,
        'setspecial_ours': ('map',
                            '?SetSpecialCase@CAIObjectType@@QAEXPBE@Z'),
        'set_orig': CAISET,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'ctorstr_orig': CTORSTR,
        'ctorstr_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'operatoreq_orig': OPERATOREQ,
        'operatoreq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstringdtor_orig': CSTRINGDTOR,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'caidtor_ours': ('map', '??1CAIObjectType@@QAE@XZ'),
        'assert_orig': UTILASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def _wire(inp):
    w = bytearray(b'\xC7\xC6\xC5')            # SPEC_MSG_HEADER, skipped reads
    w += struct.pack('<ii', inp['player'], inp['remoteId'])
    w += struct.pack('<h', inp['triggerId'])
    w += struct.pack('<i', inp['specificId'])
    w += struct.pack('<h', len(inp['name'])) + inp['name']
    w += bytes(inp['sel'])                    # 9 selector bytes
    w += struct.pack('<I', inp['classMask'] & 0xFFFFFFFF)
    w += struct.pack('<ii', inp['instPlayer'], inp['instRemote'])
    w += bytes(inp['special'])                # 5 SetSpecialCase bytes
    w += struct.pack('<iii', inp['flags'], inp['spec2'], inp['spec3'])
    w += struct.pack('<h', len(inp['str1'])) + inp['str1']
    w += struct.pack('<h', len(inp['str2'])) + inp['str2']
    return bytes(w), len(w)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        ours_rarray = nested_offset(pdb, 'CInfGame',
                                    ('m_cRemoteObjectArray',))
    else:
        chitin_game, ours_rarray = CHITIN_GAME, GAME_RARRAY

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    null = bool(inp.get('null'))
    wire, wire_len = _wire(inp)
    pdata = blk_alloc(0x200)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)
    rarray = game + 0x3800
    if side == 'ours':
        game_ptr = rarray - ours_rarray
    else:
        game_ptr = rarray - GAME_RARRAY

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', pdata, 0x200, 'val' if null else 'ref'),
                 ('dwSize', dwsize, 4, 'val')])
    m.set_arg('dwSize', 0, struct.pack('<I',
                                       inp.get('dwOverride', wire_len)))
    if not null:
        m.uc.mem_write(pdata, wire)
    m.set_this(0x04, struct.pack('<I', 0xDEAD0000))   # m_targetId poison
    m.set_this(0x08, struct.pack('<I', 0xFEEDFACE))   # m_sourceId untouched
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_ptr))

    m.add_stub({'name': 'CGameRemoteObjectArray::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'rets': inp['findRets'],
                'rets_writes': [[(2, [loc])] if ret == 1 else []
                                for ret, loc in zip(inp['findRets'],
                                                    inp['findLocals'])]})
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['caictor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::CString(char const *, int)', 'kind': 'code',
                'addr': addrs['ctorstr_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['operatoreq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::SetSpecialCase', 'kind': 'code',
                'addr': addrs['setspecial_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    if side == 'ours':
        m.add_stub({'name': 'CAIObjectType::~CAIObjectType', 'kind': 'code',
                    'addr': addrs['caidtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


def _set(**kw):
    base = dict(player=0xAAAA, remoteId=0x3333, triggerId=907,
                specificId=-5, sel=(2, 3, 4, 5, 6, 7, 8, 9, 10),
                classMask=0x11223344, instPlayer=8, instRemote=0x1002,
                special=b'\x0c\x0d\x0e\x0f\x10', flags=0x1234, spec2=77,
                spec3=-88, name=b'TRIG1', str1=b'ONE', str2=b'TWO',
                findRets=[1, 1], findLocals=[0x777, 0x888])
    base.update(kw)
    return base


SETS = {
    'set1-full-decode': _set(),
    # target Find miss: FALSE before any store; one Find call
    'set2-target-miss': _set(
        player=0xBEEF, remoteId=-700, findRets=[0], findLocals=[0x999]),
    # cause-instance Find miss with a real (non-sentinel) pair: FALSE after
    # targetId/triggerID/specificID/name/selectors are read
    'set3-instance-miss': _set(
        findRets=[1, 0], findLocals=[0x777, 0x999]),
    # cause-instance absent sentinel pair (0, -1): INVALID_INDEX arm, TRUE
    'set4-instance-absent': _set(
        instPlayer=0, instRemote=-1, findRets=[1, 0],
        findLocals=[0x777, 0x999]),
    # all-zero boundary: zero ids/fields/empty strings, Find hits
    'set5-all-zero': _set(
        player=0, remoteId=0, triggerId=0, specificId=0, sel=(0,) * 9,
        classMask=0, instPlayer=0, instRemote=0, special=b'\0' * 5,
        flags=0, spec2=0, spec3=0, name=b'', str1=b'', str2=b'',
        findRets=[1, 1], findLocals=[0, 0]),
    # full-width selectors/ids, 32-byte name (bounded copy edge <= 32),
    # 16/8-byte strings
    'set6-edge-values': _set(
        player=-1, remoteId=0x7FFFFFFF, triggerId=-1, specificId=0x7FFFFFFF,
        sel=(0xFF,) * 9, classMask=0xFFFFFFFF, instPlayer=-2,
        instRemote=0x7F001, special=b'\xff' * 5,
        flags=-0x80000000, spec2=0x7FFFFFFF, spec3=-1,
        name=b'N' * 32, str1=b'S' * 16, str2=b'T' * 8,
        findRets=[1, 1], findLocals=[0x1357, 0x9ABC]),
    # dwSize off by 4 past the real wire: both sides halt at the closing
    # noreturn UtilAssert stub after a full decode
    'set7-dwsize-mismatch': _set(
        name=b'MISMATCH', str1=b'R1', str2=b'R2',
        findRets=[1, 1], findLocals=[0x777, 0x888],
        dwOverride=0x1000),
    # pData == NULL: both sides stop at the first UtilAssert after the ctor
    'set8-pdata-null': _set(null=True, findRets=[0], findLocals=[0]),
}
