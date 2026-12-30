r"""0x4D0DA0 CGameSpy::sub_4D0DA0(pData, nLength, sKey, ppValue, pValueLength)
-- GameSpy key extractor.

Finds "\\<sKey>\\" in the raw query text and copies the value bytes into a
fresh buffer: *ppValue = new BYTE[len], *pValueLength = len.  Returns FALSE
when the key is absent (or new[] fails), TRUE otherwise (including the
zero-length-value case, which skips new[] entirely).  Both bodies do the
BYTE-width scan over the raw pData bytes in real code -- only the CString
needle construction and Find differ in decomposition:

  exe: helper 0x7FCED7(temp2, "\\", &sKey) builds "\\"+sKey callee-clean;
       ctor 0x7FCD07(&temp1, ret); dtor temp2; 0x7FCFAA(&temp1, "\\") appends
  ours: ctor("\\") + operator+=(const CString&) + operator+=(const char*)

All those helpers are inline_ok one-sided (exe has helper+dtor+1 add,
ours has ctor+2 adds) except the shared-name pairs (ctor PBD, ctor PBDH,
add PBD, dtor) which exist on both sides but are also inline_ok -- the
compare list is exactly Find + operator new.

The needle length IS read by real code on both sides: exe loads
temp1.m_pchData at 0x4D0E51 and reads nDataLength at [ptr-8] (0x4D0E55,
ebx = len + Find-idx = nStart); ours computes nIndex + sFind.GetLength()
which reads the same [ptr-8].  The ctor stubs therefore carry action
'init_cstr' writing the planted needle data pointer (header nDataLength=5
for needle "\\foo\\") through ECX on both sides; the += stubs are no-ops
so the planted length stays the final needle length.

Find (exe 0x7FAB62 thiscall; ours ?Find@CString@@QBEHPBD@Z reached via
ILink thunk) is the compared control-flow driver: arg0 differs in shape
(exe passes &needleObj, ours passes the LPCTSTR data pointer) -> masked;
the ret drives the -1 branch on both sides.  operator new (exe 0x7FC95B
cdecl pop 0; ours ??_U@YAPAXI@Z array-new map symbol -- new BYTE[]) is
compared with raw size arg (both derive len from the scan) and per-set
rets; the copy after new[] is inlined rep movs in the exe and a call to the
imported memcpy in ours, so ours stubs _memcpy with the 'copy' action.
(Unstubbed, the call jumped through the unresolved IAT slot into whatever
bytes that build had there: EQUAL or ERROR by luck of the link.)

Sets: notfound (Find -> -1 -> FALSE, no new), empty (needle at offset 11,
value region empty -> TRUE, no new), newfail (new -> NULL -> FALSE,
*pValueLength reset to 0), ok (new -> payload, copy "barbaz", TRUE).
notfound vs ok flips ONLY the Find stub ret (-1 vs 0) -- the
control-flow-driving stub flip for this case (call count differs too:
op_new only runs on ok/newfail).

Second read (task 259), 0x4D0DA0-0x4D0F40 against src/CGameSpy.cpp: same,
store for store, after one fix.  Ours cut the start and the value length to
a byte (BYTE nStart, static_cast<BYTE>(nEnd - nStart)); the exe cuts only
the scan index (0x4D0E5C `and eax,0xff`, 0x4D0E73 inc byte) and keeps the
start in ebx as a full int (0x4D0E58 add ebx,eax; 0x4D0E8C sub ecx,ebx;
0x4D0EE0 lea esi,[ebx+edi*1]).  Sets wrap-to-0 and late-key (a 300-byte
query: 'data', 'nlen' and 'idx' come from the set, and operator new[]
answers by the asked size -- 0x1000 or less gets the payload, more gets
NULL) were DIFF before the fix: exe new[] 0xFFFFFFFB / 0xFFFFFF36, FALSE,
*pValueLength 0; ours 251 / 54, TRUE, bytes of the query's tail copied.
Different in shape, not compared here: the third parameter of the
original is a CString BY VALUE -- every caller builds it in the argument
slot (0x4D1620-0x4D1639: CString(LPCTSTR) called with ecx = esp) and the
callee destroys it (0x4D0EC7 lea ecx,[esp+0x34]; 0x4D0ECB state -1;
0x4D0ED3 call 0x7FCC1A); ours takes a const reference and the caller
destroys its named local.  The case hands both sides one reference-shaped
argument and lists the destructors as inline_ok.
Not tested: the bodies of the needle helpers, CString::Find and operator
new[] (stubs; the needle is planted with length 5, never built from
sKey); a walk that meets no backslash in bytes 0..255 while nLength is
greater than 255 (loops forever on both sides); the NULL arm after new[]
in a real run (ours' new throws instead of returning NULL; reached here
through the stub only).
"""

CASE = {
    'name': 'CGameSpy::sub_4D0DA0',
    'short': 'GameSpyKeyExtract',
    'exe': 0x4D0DA0,
    'ours': 'CGameSpy::sub_4D0DA0',
    'convention': 'thiscall',
    'this_class': 'CGameSpy',
    'this_size': 0x2C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'find_ours': ('map', '?Find@CString@@QBEHPBD@Z'),
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'ctorpbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctorpbdh_ours': ('map', '??0CString@@QAE@PBDH@Z'),
        'addabv_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'addpbd_ours': ('map', '??YCString@@QAEAAV0@PBD@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'memcpy_ours': ('map', '_memcpy'),
        # exe VC6 CString helpers + CRT operator new (pefile-confirmed)
        'find_orig': 0x7FAB62,
        'new_orig': 0x7FC95B,
        'needlehelper_orig': 0x7FCED7,
        'ctorpbd_orig': 0x7FCD07,
        'ctorpbdh_orig': 0x7FA7F5,
        'addpbd_orig': 0x7FCFAA,
        'dtor_orig': 0x7FCC1A,
    },
}

# pData = "\foo\barbaz\tail" (16 bytes); needle "\foo\" found at index 0,
# value "barbaz" (6 bytes) at offset 5..10.  The empty set points Find at
# offset 11 ("\tail") so nStart = 16 == nLength and the scan yields len 0.
_PDATA = b'\\foo\\barbaz\\tail'
_NLEN = 16
_FIND = {'ok': [0], 'newfail': [0], 'empty': [11], 'notfound': [-1]}
_NEEDLE = b'\\foo\\'
_NEEDLE_LEN = 5


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    data = inp.get('data', _PDATA)
    dsz = max(0x20, (len(data) + 15) & ~15)
    a_pdata = blk_alloc(dsz)           # pData buffer (arg is the address)
    a_nlen = blk_alloc(4)              # nLength value
    a_skey = blk_alloc(0x18)           # sKey CString& (obj + header + text)
    a_ppv = blk_alloc(4)               # ppValue (function writes through it)
    a_pvl = blk_alloc(4)               # pValueLength (function writes through it)
    needle = blk_alloc(0x18)           # planted needle CString header + text
    payload = blk_alloc(0x100 if inp.get('bysize') else 0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('pData', a_pdata, dsz, 'ref'),
        ('nLength', a_nlen, 4, 'val'),
        ('sKey', a_skey, 0x18, 'ref'),
        ('ppValue', a_ppv, 4, 'ref'),
        ('pValueLength', a_pvl, 4, 'ref'),
    ])
    needle_data = needle + 12
    skey_data = a_skey + 12
    m.uc.mem_write(a_pdata, data + b'\x00' * (dsz - len(data)))
    m.uc.mem_write(a_nlen, p('<I', inp.get('nlen', _NLEN)))
    m.uc.mem_write(a_skey, p('<I', skey_data))
    m.uc.mem_write(skey_data - 12, p('<III', 1, 3, 3) + b'foo\x00')
    m.uc.mem_write(a_ppv, p('<I', 0))
    m.uc.mem_write(a_pvl, p('<I', 0))
    # CString header at [ptr-12..]: nRefs=1, nDataLength=5, nAllocLength=8;
    # the ctor stubs plant this data pointer and both bodies read [ptr-8]
    # as the needle length (exe 0x4D0E55, ours GetLength inline).
    m.uc.mem_write(needle, p('<III', 1, _NEEDLE_LEN, 8) + _NEEDLE + b'\x00')
    m.uc.mem_write(payload, b'\xAA' * (0x100 if inp.get('bysize') else 0x20))

    setname = ('notfound' if inp.get('nf') else
               'empty' if inp.get('empty') else
               'newfail' if inp.get('newfail') else 'ok')

    # compared stubs
    m.add_stub({'name': 'CString_Find', 'kind': 'code',
                'addr': addrs['find_ours'] if side == 'ours'
                else addrs['find_orig'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0],                # &needleObj vs LPCTSTR data
                'rets': [inp['idx']] if 'idx' in inp else _FIND[setname]})

    # 'bysize' sets: the answer follows the ASKED size, on both sides -- a
    # request near 4 GB fails as the real allocator fails it, a small one
    # gets the payload blob.  (rec None: the record carries the raw size.)
    def alloc_by_size(mac, raw):
        return (payload if 0 < raw[0] <= 0x1000 else 0), None

    new_spec = {'name': 'op_new', 'kind': 'code',
                'addr': addrs['new_ours'] if side == 'ours'
                else addrs['new_orig'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None]}             # size equal both sides
    if inp.get('bysize'):
        new_spec['action'] = alloc_by_size
    else:
        new_spec['rets'] = [payload] if not inp.get('newfail') else [0]
    m.add_stub(new_spec)

    # inline_ok helpers -- decomposition differs, never compared
    if side == 'ours':
        m.add_stub({'name': 'CString_CtorPBD', 'kind': 'code',
                    'addr': addrs['ctorpbd_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'init_cstr',
                    'val': needle_data, 'inline_ok': True})
        m.add_stub({'name': 'CString_AddABV', 'kind': 'code',
                    'addr': addrs['addabv_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_AddPBD', 'kind': 'code',
                    'addr': addrs['addpbd_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_CtorPBDH', 'kind': 'code',
                    'addr': addrs['ctorpbdh_ours'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                    'addr': addrs['dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'memcpy', 'kind': 'code',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'gs_NeedleHelper', 'kind': 'code',
                    'addr': addrs['needlehelper_orig'], 'conv': 'stdcall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_CtorPBD', 'kind': 'code',
                    'addr': addrs['ctorpbd_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'init_cstr',
                    'val': needle_data, 'inline_ok': True})
        m.add_stub({'name': 'CString_AddPBD', 'kind': 'code',
                    'addr': addrs['addpbd_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_CtorPBDH', 'kind': 'code',
                    'addr': addrs['ctorpbdh_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString_Destruct', 'kind': 'code',
                    'addr': addrs['dtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'notfound': {'nf': True},
    'empty': {'empty': True},
    'newfail': {'newfail': True},
    'ok': {},
}

# second read: a query longer than 255 bytes.  The scan index is a BYTE
# (exe 0x4D0E5C `and eax,0xff`, ours BYTE nEnd), so the walk leaves
# nStart, runs to 255 and wraps round to 0; the start and the length it
# is measured against stay 32-bit (exe 0x4D0E58 `add ebx,eax`,
# 0x4D0E8C `sub ecx,ebx`).  The length handed to new[] is then negative
# (near 4 GB as unsigned): the allocation fails and the answer is FALSE.
_X = b'x'
SETS.update({
    # value runs from 5 to 255 with no backslash; the wrapped walk meets
    # the query's first backslash at 0: length 0 - 5
    'wrap-to-0': dict(bysize=True, idx=0, nlen=300,
                      data=b'\\foo\\' + b'v' * 314),
    # the key is found at 297: the start is 302, the walk begins at 46
    # and stops at the backslash at 100: length 100 - 302
    'late-key': dict(bysize=True, idx=297, nlen=300,
                     data=_X * 100 + b'\\' + _X * 219),
})
