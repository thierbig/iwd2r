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
    a_pdata = blk_alloc(0x20)          # pData buffer (arg is the address)
    a_nlen = blk_alloc(4)              # nLength value
    a_skey = blk_alloc(0x18)           # sKey CString& (obj + header + text)
    a_ppv = blk_alloc(4)               # ppValue (function writes through it)
    a_pvl = blk_alloc(4)               # pValueLength (function writes through it)
    needle = blk_alloc(0x18)           # planted needle CString header + text
    payload = blk_alloc(0x20)          # operator new[] result
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('pData', a_pdata, 0x20, 'ref'),
        ('nLength', a_nlen, 4, 'val'),
        ('sKey', a_skey, 0x18, 'ref'),
        ('ppValue', a_ppv, 4, 'ref'),
        ('pValueLength', a_pvl, 4, 'ref'),
    ])
    needle_data = needle + 12
    skey_data = a_skey + 12
    m.uc.mem_write(a_pdata, _PDATA + b'\x00' * (0x20 - len(_PDATA)))
    m.uc.mem_write(a_nlen, p('<I', _NLEN))
    m.uc.mem_write(a_skey, p('<I', skey_data))
    m.uc.mem_write(skey_data - 12, p('<III', 1, 3, 3) + b'foo\x00')
    m.uc.mem_write(a_ppv, p('<I', 0))
    m.uc.mem_write(a_pvl, p('<I', 0))
    # CString header at [ptr-12..]: nRefs=1, nDataLength=5, nAllocLength=8;
    # the ctor stubs plant this data pointer and both bodies read [ptr-8]
    # as the needle length (exe 0x4D0E55, ours GetLength inline).
    m.uc.mem_write(needle, p('<III', 1, _NEEDLE_LEN, 8) + _NEEDLE + b'\x00')
    m.uc.mem_write(payload, b'\xAA' * 0x20)  # scratch: copy overwrites [0..6)

    setname = ('notfound' if inp.get('nf') else
               'empty' if inp.get('empty') else
               'newfail' if inp.get('newfail') else 'ok')

    # compared stubs
    m.add_stub({'name': 'CString_Find', 'kind': 'code',
                'addr': addrs['find_ours'] if side == 'ours'
                else addrs['find_orig'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0],                # &needleObj vs LPCTSTR data
                'rets': _FIND[setname]})
    m.add_stub({'name': 'op_new', 'kind': 'code',
                'addr': addrs['new_ours'] if side == 'ours'
                else addrs['new_orig'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None],             # size equal both sides
                'rets': ([payload] if not inp.get('newfail') else [0])})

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
