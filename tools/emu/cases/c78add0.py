"""0x78ADD0 CResRef::operator+=(const CString& sName) -> CResRef (sret).

exe 0x78ADD0 (sret-thiscall, ret 8, this=ecx, sret=[esp+0xc]): builds a temp
char[9] from m_resRef by two inline dword stores + a NUL byte (0x78ae02/0x78ae0f/
0x78ae13 -- NOT a strlen: the whole 8 bytes are always taken, embedded NULs ride
along), assigns it to the local sResRef CString (call 0x7fcd57 at 0x78ae17),
appends sName (0x7fcfe6 at 0x78ae25), MakeUpper (0x7fd0f0 at 0x78ae2e), then
ZEROES both m_resRef dwords BEFORE the length check (stores at 0x78ae3b/0x78ae3d),
reads nDataLength inline ([ecx-8] = m_pchData-8), skips the copy when len <= 0
(jle 0x78ae74), else GetBuffer(8) (0x7fcffe at 0x78ae5a) and an inline rep
movsd/movsb copy of min(len,8) bytes into m_resRef (0x78ae6a/0x78ae71); finally
copies this -> sret (0x78ae83/0x78ae88), ~CString (0x7fcc1a at 0x78ae8f), ret 8.
Callee identities from the IEex names db: CString_operator_equ,
CString_operator_plus_equ, CString_MakeUpper, CString_GetBuffer, CString_Destruct.

The exe lane cannot run those five callees stub-free: CString::operator=
(0x7fcd57) calls through the function-pointer cell [0x84713c] -> 0x4a373c, which
reads the startup-initialized global [0x8cf6dc] (in .data's uninitialized tail --
zero in the file image) and reaches a virtual call that lands in .rdata garbage
(0x8607d8) -> UC_ERR_READ_UNMAPPED at 0x8607e0 on every set. So BOTH lanes are
stubbed at the same five semantic points with the same stub names, all inline_ok
(exe inlines CopyToString; ours calls CopyToString 0x6f2d90 whose inner
CString::operator=(const char*) ??4CString@@QAEAAV0@PBD@Z is outlined at
0x9066f0). The stubs act as a per-set oracle: build() plants one final CStringData
block {refs=-1, len, alloc=len+1} holding uppercase(m_resRef-as-C-string + sName
bytes) plus a NUL; the assign stubs store that buffer pointer into the receiver
CString (action store_this), the GetBuffer stubs return it, the other three are
no-op rets. ours' body memcpy goes through the ('import','memcpy') iat stub.

Ours (src/CResRef.cpp `// 0x78ADD0`): CopyToString into a local CString, +=,
MakeUpper, then `if GetLength() > 0` memcpy -- NO zero-fill of m_resRef before
the copy. Sets with a nonzero stale tail after a short result DIFF on the
unpatched tree by design (fixture probes the missing zero-fill:
set1-empty-append-zero-fills / set2-short-append-stale-tail /
set5-append-past-nul-stale); set6/set7 are no-stale controls, set3/set4 are
exact-fill/truncation controls, set8 checks MakeUpper byte fidelity on high
bytes (ASCII-only upper, matching the C-locale toupper).
"""

CASE = {
    'name': 'CResRef::operator+=(const CString&)',
    'short': 'append: temp[9]=m_resRef, =+=MakeUpper, ZERO m_resRef, copy min(len,8)',
    'exe': 0x78ADD0,
    'ours': ('map', '??YCResRef@@QAE?AV0@ABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',
    'extra': {
        'memcpy_ours': ('import', 'memcpy'),
        'assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'append_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'makeupper_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

EXE_CALLEES = {
    'assign': 0x7FCD57,
    'append': 0x7FCFE6,
    'makeupper': 0x7FD0F0,
    'getbuffer': 0x7FCFFE,
    'dtor': 0x7FCC1A,
}

OURS_EXTRA = (
    ('assign', 'assign_ours'),
    ('append', 'append_ours'),
    ('makeupper', 'makeupper_ours'),
    ('getbuffer', 'getbuffer_ours'),
    ('dtor', 'dtor_ours'),
)


def _upper(data):
    return bytes(c - 0x20 if 0x61 <= c <= 0x7A else c for c in data)


def _final(inp):
    mres = inp['pre_this'].split(b'\0')[0]
    return _upper(mres + inp['sname'])


def _s(sname, pre_this=b'OLDJUNK!'):
    return {'sname': sname, 'pre_this': pre_this.ljust(8, b'\0')[:8]}


SETS = {
    'set1-empty-append-zero-fills': _s(b'', b'ab\0XYZW'),
    'set2-short-append-stale-tail': _s(b'10', b'red\0JUNK'),
    'set3-append-fills-eight': _s(b'', b'abcdefgh'),
    'set4-append-truncates-at-8': _s(b'extra', b'ar1000extra'),
    'set5-append-past-nul-stale': _s(b'Z', b'ab\0cdefg'),
    'set6-lower-m-no-stale': _s(b'', b'xyz\0\0\0\0\0'),
    'set7-empty-both': _s(b'', b'\0' * 8),
    'set8-high-bytes-upper': _s(b'', b'\x80\xe1\xff\x01'),
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sret = blk_alloc(8)
    final = _final(inp)
    blkf = blk_alloc(12 + len(final) + 1)
    obj = blk_alloc(4)
    n = len(inp['sname'])
    hdr = blk_alloc(12 + n + 1)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('sret', sret, 8, 'ref'), ('sname', obj, 4, 'ref')])
    m.uc.mem_write(this, inp['pre_this'])
    m.uc.mem_write(obj, struct.pack('<I', hdr + 12))
    m.uc.mem_write(hdr, struct.pack('<iii', -1, n, n + 1) + inp['sname'] + b'\0')
    m.uc.mem_write(blkf, struct.pack('<iii', -1, len(final), len(final) + 1)
                   + final + b'\0')
    buf = blkf + 12
    if side == 'orig':
        stub_addrs = dict(EXE_CALLEES)
    else:
        stub_addrs = {k: addrs[x] for k, x in OURS_EXTRA}
    m.add_stub({'name': 'str_assign', 'addr': stub_addrs['assign'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'store_this', 'stores': [(0, 4, buf)],
                'inline_ok': True})
    m.add_stub({'name': 'str_append', 'addr': stub_addrs['append'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'str_makeupper', 'addr': stub_addrs['makeupper'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'str_getbuffer', 'addr': stub_addrs['getbuffer'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': buf}, 'inline_ok': True})
    m.add_stub({'name': 'str_dtor', 'addr': stub_addrs['dtor'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
