"""0x509C40 CMessageSetTrigger::MarshalMessage emu case.

    UTIL_ASSERT(pData && dwSize);                      (undriven)
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (no ReleaseShare,
                                                        buffer untouched)
    player/remoteId = pObject->m_remotePlayerID/+m_remoteObjectID;
    ReleaseShare(m_targetId, THREAD_ASYNCH, INFINITE);
    *dwSize = 0xE + (cause name length + 2) + 0x26
              + (m_string1 length + 2) + (m_string2 length + 2);
    wire = remote pair, SHORT triggerID, LONG specificID,
           SHORT nameLength + name, nine cause selector bytes,
           DWORD classMask, cause instance remote pair (or (0, -1) when the
           second GetShare fails; it retries SHARED/DENIED just like the
           target dance), five m_SpecialCase bytes,
           LONG m_flags/m_specific2/m_specific3,
           two length-prefixed trigger strings; closing cnt==*dwSize assert.

Stubs: GetShare/ReleaseShare, CAIObjectType::GetName (sret CString),
CString::GetBuffer, CString::operator= / ~CString, UtilAssert, and ours'
imported memcpy (vanilla inlines the copies).  GetName is a compiler-shape
asymmetry: VC6 calls it three times (size pass, length pass, buffer pass)
while ours materialises sName once and calls it twice; inline_ok on both
sides, rets_writes hands every call the same planted CStringData pointer.
CString operator= is likewise handbook-different: VC6 copies m_string1/2 to
stack temps before GetBuffer (assign_ecx writes the member pointer through
ECX so the temp length read works), ours calls GetBuffer on the members
directly; inline_ok drops the call and GetBuffer masks its `this` arg (the
min-length argument and the returned wire bytes are still compared).
Trigger strings/cause name are planted VC6 MFC CStringData blocks (same
4-byte CString layout on both sides; no string lane needed).

`this` offsets come from the live PDB (ours) / header literals (exe): the
packed CMessageSetTrigger/CAITrigger/CAIObjectType layouts agree, so all
field traffic is at identical offsets; m_trigger is asserted at +0xC.

Returns 'void'.  Sets: success, retry-shared (SHARED then DENIED before
SUCCESS), target-fail (*dwSize=0), instance-fail ((0,-1) fallback pair),
instance-retry, all-zero, edge-values (full-width selectors/ids, 32-byte
name, 16/8-byte strings).
"""

import struct
from pathlib import Path

from layout import nested_offset, our_offsets

CHITIN_GLOBAL = 0x8CF6DC   # exe g_pBaldurChitin
CHITIN_GAME = 0x1C54       # exe CChitin+0x1C54 -> CInfGame
GAME_ARRAY = 0x372C        # exe CInfGame embedded CGameObjectArray
GETSHARE = 0x599A50        # exe CGameObjectArray::GetShare
RELEASESHARE = 0x599E70    # exe CGameObjectArray::ReleaseShare
GETNAME = 0x40CAC0         # exe CAIObjectType::GetName (sret CString)
GETBUFFER = 0x7FCFFE       # exe CString::GetBuffer
OPERATOREQ = 0x7FCD07      # exe CString::operator=(const CString&)
CSTRINGDTOR = 0x7FCC1A     # exe CString::~CString
UTILASSERT = 0x780C00      # exe CUtil::UtilAssert

CASE = {
    'name': 'CMessageSetTrigger::MarshalMessage',
    'short': 'SetTrigger::Marshal',
    'exe': 0x509C40,
    'ours': 'CMessageSetTrigger::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessageSetTrigger',
    'this_size': 0x62,
    'members': ('m_targetId', 'm_sourceId', 'm_trigger'),
    'field_mapped': False,      # identical packed layout both sides
    'returns': 'void',
    'extra': {
        'chitin_orig': CHITIN_GLOBAL,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getshare_orig': GETSHARE,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'release_orig': RELEASESHARE,
        'release_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'getname_orig': GETNAME,
        'getname_ours': ('map', '?GetName@CAIObjectType@@QBE?AVCString@@XZ'),
        'getbuffer_orig': GETBUFFER,
        'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'operatoreq_orig': OPERATOREQ,
        'operatoreq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'cstringdtor_orig': CSTRINGDTOR,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'assert_orig': UTILASSERT,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def _cstring_data(uc, val):
    """Plant a VC6/MFC CStringData block for val; return the data pointer."""
    from machine import blk_alloc
    hdr = blk_alloc(12 + len(val) + 1)
    uc.mem_write(hdr, struct.pack('<iii', 1, len(val), len(val)) + val + b'\0')
    return hdr + 12


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        ours_array = nested_offset(pdb, 'CInfGame', ('m_cObjectArray',))
        go = our_offsets(pdb, 'CGameObject')
        o_player = go['m_remotePlayerID'][0]
        o_object = go['m_remoteObjectID'][0]
        game_ptr = None                     # filled after game alloc
    else:
        chitin_game, ours_array = CHITIN_GAME, GAME_ARRAY
        o_player, o_object = 0x62, 0x66

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    pp = blk_alloc(4)
    buf = blk_alloc(0x200)
    pdw = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)
    obj = blk_alloc(0x80)
    inst = blk_alloc(0x80)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pData', pp, 4, 'ref'), ('dwSize', pdw, 4, 'ref')])
    # Planted CStringData blocks, allocated in the same order both sides so
    # every stored pointer compares equal.
    dn_name = _cstring_data(m.uc, inp['name'])
    ds1 = _cstring_data(m.uc, inp['str1'])
    ds2 = _cstring_data(m.uc, inp['str2'])

    if side == 'ours':
        game_ptr = game + (GAME_ARRAY - ours_array)
    else:
        game_ptr = game

    m.set_arg('pData', 0, struct.pack('<I', buf))
    m.set_arg('dwSize', 0, struct.pack('<I', 0xDEADBEEF))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_ptr))
    m.uc.mem_write(obj + o_player, struct.pack('<I', inp['player'] & 0xFFFFFFFF))
    m.uc.mem_write(obj + o_object, struct.pack('<I', inp['remoteId'] & 0xFFFFFFFF))
    m.uc.mem_write(inst + o_player, struct.pack('<I', inp['ip'] & 0xFFFFFFFF))
    m.uc.mem_write(inst + o_object, struct.pack('<I', inp['ir'] & 0xFFFFFFFF))

    off = ctx['off'][side]
    base = off['m_trigger']
    assert base == 0xC, hex(base)
    cause = base + 0x06
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(base + 0x00, struct.pack('<H', inp['triggerId'] & 0xFFFF))
    m.set_this(base + 0x02, struct.pack('<i', inp['specificId']))
    # cause: m_sName CString pointer (GetName stub supplies the content)
    m.set_this(cause + 0x00, struct.pack('<I', dn_name))
    sel = inp['sel']
    for i, delta in enumerate((4, 5, 6, 7, 8)):
        m.set_this(cause + delta, struct.pack('<B', sel[i] & 0xFF))
    for i, delta in enumerate((0x13, 0x14, 0x15, 0x16)):
        m.set_this(cause + delta, struct.pack('<B', sel[5 + i] & 0xFF))
    m.set_this(cause + 0x0A, struct.pack('<i', inp['instance']))
    m.set_this(cause + 0x0E, inp['special'])
    m.set_this(cause + 0x18, struct.pack('<I', inp['classMask'] & 0xFFFFFFFF))
    m.set_this(base + 0x42, struct.pack('<i', inp['flags']))
    m.set_this(base + 0x46, struct.pack('<i', inp['spec2']))
    m.set_this(base + 0x4A, struct.pack('<i', inp['spec3']))
    m.set_this(base + 0x4E, struct.pack('<I', ds1))
    m.set_this(base + 0x52, struct.pack('<I', ds2))

    # GetShare: target dance first, then the cause-instance dance.
    objs = {'target': obj, 'inst': inst}
    wr = inp['wr']
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['getshare_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': inp['rets'],
                'rets_writes': [[(2, [objs[w]])] if w else []
                                for w in wr]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    # GetName: VC6 calls 3x, ours 2x; inline_ok drops the count difference and
    # each call's sret slot receives the planted CStringData pointer.
    m.add_stub({'name': 'CAIObjectType::GetName', 'kind': 'code',
                'addr': addrs['getname_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True, 'ret': 'arg0',
                'rets_writes': [[(0, [dn_name])] for _ in range(4)]})
    # GetBuffer: mask the receiver (VC6 reads a stack temp copy of the member
    # strings, ours reads the member directly); compare the min-length arg.
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'rets': [dn_name, ds1, ds2]})
    # operator=: exe only (copies member m_pchData into stack temps).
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
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-success': dict(
        targetId=0x2A5, triggerId=907, specificId=-5,
        sel=(2, 3, 4, 5, 6, 7, 8, 9, 10), instance=0x42,
        classMask=0x11223344, special=b'\x0c\x0d\x0e\x0f\x10',
        flags=0x1234, spec2=77, spec3=-88,
        name=b'TRIG1', str1=b'ONE', str2=b'TWO',
        player=7, remoteId=0x1001, ip=8, ir=0x1002,
        rets=[0, 0], wr=['target', 'inst']),
    'set2-retry-shared': dict(
        targetId=11, triggerId=0x1234, specificId=0x7FFFFFFF,
        sel=(0, 0xFF, 0, 0xFF, 0, 0xFF, 0, 0xFF, 0), instance=-9,
        classMask=0x80000000, special=b'\xff\x00\x7f\x80\x01',
        flags=-1, spec2=0, spec3=0x7FFFFFFF,
        name=b'a', str1=b'', str2=b'S',
        player=-0x80000000, remoteId=-2, ip=0x55AA55AA, ir=0x10001,
        rets=[4, 5, 0, 0], wr=[None, None, 'target', 'inst']),
    'set3-target-fail': dict(
        targetId=-1, triggerId=1, specificId=2,
        sel=(1,) * 9, instance=3, classMask=4, special=b'\x01' * 5,
        flags=5, spec2=6, spec3=7,
        name=b'NEVER', str1=b'X', str2=b'Y',
        player=0xDEAD, remoteId=0xBEEF, ip=0, ir=0,
        rets=[6], wr=[None]),
    'set4-instance-fail': dict(
        targetId=0x1234, triggerId=-2, specificId=0x4D2,
        sel=(0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18),
        instance=0x7FFFFFFF, classMask=0xFFFFFFFF,
        special=b'\xaa\xbb\xcc\xdd\xee',
        flags=0x01020304, spec2=-0x01020304, spec3=0x55555555,
        name=b'CAUSE', str1=b'STR1', str2=b'STR2',
        player=0x7FFFFFFF, remoteId=-0x80000000, ip=0x1111, ir=0x2222,
        rets=[0, 6], wr=['target', None]),
    'set5-instance-retry': dict(
        targetId=-3, triggerId=0xFFFF, specificId=-0x80000000,
        sel=(0x7F, 0x80, 0x81, 0, 1, 2, 3, 4, 5), instance=0x100,
        classMask=0x0F0F0F0F, special=b'\x10\x20\x30\x40\x50',
        flags=0x7FFFFFFF, spec2=-1, spec3=0,
        name=b'N', str1=b'longer-string', str2=b'z',
        player=1, remoteId=2, ip=-5, ir=-6,
        rets=[0, 5, 4, 0], wr=['target', None, None, 'inst']),
    'set6-all-zero': dict(
        targetId=0, triggerId=0, specificId=0,
        sel=(0,) * 9, instance=0, classMask=0, special=b'\0' * 5,
        flags=0, spec2=0, spec3=0, name=b'', str1=b'', str2=b'',
        player=0, remoteId=0, ip=0, ir=0,
        rets=[0, 0], wr=['target', 'inst']),
    'set7-edge-values': dict(
        targetId=-0x80000000, triggerId=-1, specificId=0x7FFFFFFF,
        sel=(0xFF,) * 9, instance=0x7FFFFFFF, classMask=0xFFFFFFFF,
        special=b'\xff' * 5, flags=-1, spec2=-0x80000000, spec3=0x7FFFFFFF,
        name=b'N' * 32, str1=b'S' * 16, str2=b'T' * 8,
        player=0xFFFFFFFF, remoteId=-2, ip=-3, ir=0x7FFFFFFF,
        rets=[0, 0], wr=['target', 'inst']),
}
