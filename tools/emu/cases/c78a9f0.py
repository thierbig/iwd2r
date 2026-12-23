"""0x78A9F0 CResRef::CopyToString(CString& str) const.

exe 0x78a9f0..0x78aa16 ret 4 (this=ecx, arg &str at entry [esp+4]):
sub esp,0xc -> temp[9] at [esp..esp+8]; two dword loads from this build
temp[0..8] (0x78a9f3/0x78a9f5/0x78a9fc/0x78aa05), NUL at temp[8]
(0x78aa09 mov byte [esp+0xc],0 AFTER the push); then ecx=&str
(0x78aa00 mov ecx,[esp+0x10]), push &temp (0x78aa04), call 0x7fcd57 =
CString::operator=(const char*) — the callee itself pops the arg (its
`ret 4` plus the caller's add esp,0xc together unwind sub+push; a pop=0
stub desyncs ESP and returns to eip=0), ret 4.

Ours (src/CResRef.cpp 0x78A9F0) map ?CopyToString@CResRef@@QBEXAAV
CString@@@Z 0x6f2d90: same temp build in the ebp frame, then call ILT
0x4201a8 -> ??4CString@@QAEAAV0@PBD@Z 0x9066f0 (compat CString assign,
real code) and @__security_check_cookie@4 0xba1cc4 in the epilogue.

Stub boundary (one comparable name 'CString::operator=(const char*)'):
the assign WORK is inside the stub (running it would drag ours' compat
new[]/memcpy imports in); what stays live and compared is the receiver
&str (thiscall receiver) and the &temp stack arg, deref-compared as a
cstring so the temp bytes must match the honest m_resRef+NUL render on
both sides. The stub plants str.m_pchData = chars via store_this so a
wrong dest pointer or a wrong return path shows as a final-state DIFF.
Receiver is compared (same blk address both sides); &temp is a per-image
stack address, so the POINTER value is not compared, only its bytes.
ours-only leaf: __security_check_cookie inline_ok no-action (exe VC6 has
no /GS cookie).

this+0 = m_resRef on both images (listing-verified; this_class left
empty, c4a4fc0 precedent). Sets drive the raw 8 resref bytes; the temp
render is bytes+NUL (CopyToString does NOT clip at an embedded NUL).
"""

CASE = {
    'name': 'CResRef::CopyToString',
    'short': 'm_resRef -> temp[9] -> CString assign, stub at operator=',
    'exe': 0x78A9F0,
    'ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'assign_orig': 0x7FCD57,   # exe CString::operator=(const char*)
        'assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'gs_ours': ('map', '@__security_check_cookie@4'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sobj = blk_alloc(4)            # the str& CString object {m_pchData}
    ebuf = blk_alloc(8)            # its pre-call (empty) buffer
    chars = blk_alloc(16)          # the stub's planted string buffer
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('str', sobj, 4, 'ref')])
    m.uc.mem_write(this, inp['resref'])
    m.uc.mem_write(sobj, int(ebuf).to_bytes(4, 'little'))
    m.uc.mem_write(ebuf, b'\0' * 8)
    m.uc.mem_write(chars, inp['chars'] + b'\0')

    m.add_stub({'name': 'CString::operator=(const char*)',
                'kind': 'code', 'addr': addrs['assign_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_cstr': [True],          # bytes AT &temp, not the ptr
                'action': 'store_this',
                'stores': [(0, 4, chars)],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'GS cookie', 'kind': 'code',
                    'addr': addrs['gs_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'set1-nul-padded': dict(resref=b'AR1000\0\0', chars=b'AR1000'),
    'set2-full8': dict(resref=b'MAGMISS!', chars=b'MAGMISS!'),
    'set3-embedded-nul': dict(resref=b'AB\0CDEFG', chars=b'AB\0CDEFG'),
    'set4-binary': dict(resref=b'\xff\xfe\x00\x01\x02\x03\x04\x05',
                        chars=b'\xff\xfe\x00\x01\x02\x03\x04\x05'),
    'set5-empty': dict(resref=b'\0' * 8, chars=b''),
}
