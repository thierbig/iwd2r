"""0x78A970 CResRef::CResRef(const CString& sName).

`*this = sName` -- the ctor forwards to CResRef::operator=(const CString&).

exe (iwd2.exe, VC6, 0x78a970..0x78a98d, `ret 4`, this=ecx):
  0x78a970 mov eax,[esp+4]     ; CString& arg
  0x78a974 sub esp,8           ; local temp = discarded operator= sret
  0x78a97a lea ecx,[esp+4]     ; sret = &local (discarded return)
  0x78a97e push eax / push ecx ; arg1 = &sName, arg0 = sret
  0x78a982 call 0x78acc0       ; operator=(CString&) -- runs FOR REAL, no stub
  0x78a987 mov eax,esi; ret 4  ; ctor returns `this` (esi)
  The callee is fully inline (0x78acc0: mov esi,[eax] = m_pchData, mov ebx,
  [esi-8] = CStringData::nDataLength at chars-8, min(8,len) rep movs into
  this, unsigned '`'..'{'' upcase loop, then copies this through the sret
  and `ret 8`).  It reads ONLY the planted CString bytes, so it is drivable
  headlessly with no stub at all.

ours (src/CResRef.cpp:10 `CResRef::CResRef(const CString& sName) { *this =
sName; }`, map ??0CResRef@@QAE@ABVCString@@@Z): same forwarding call into
ours' operator= (map ?operator=@CResRef@@QAE?AV0@@ABVCString@@@Z), whose
body (src/CResRef.cpp:165) reads GetLength()/LPCTSTR inline --
compat/mfc_string.h:54/31 are header-inline and Header() (line 125) puts
nDataLength at chars-8, the exact MFC layout -- then memsets m_resRef and
rep-movs min(8,len) with the same unsigned upcase compare.  If the build
inlines operator= into the ctor the call shape changes but the writes and
`this` return do not, which is the honest observable for this row.

Fixture: a planted fake CString both sides at deterministic blk_alloc
addresses -- CStringData {nRefs=-1, nDataLength=len, nAllocLength=len+1}
then the chars + NUL, and the 4-byte CString object {m_pchData -> chars};
the arg block IS the CString object, so both sides deref identical bytes.
`this` is the bare 8-byte m_resRef at +0 (this_class left empty, c78aa30
precedent: no header-derived layout consulted; exe reads [ecx]/[ecx+4]).

Sets: lowercase clip-in, exact 8, over-8 clip at 8, empty (len 0 -> both
loops skip, all zeros), the 0x60 '`' / 0x7b '{' non-letter edges, a
high-bit byte 0x80 (unsigned compare: NOT upcased -- exe `cmp al,0x60
jbe` / `cmp al,0x7b jae` on the byte, ours `m_resRef[i] > 0x60` on BYTE),
and already-uppercase pass-through.
"""

import struct

CASE = {
    'name': 'CResRef::CResRef(CString&)',
    'short': 'ctor forwards to operator=(CString&), no stubs',
    'exe': 0x78A970,
    'ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,                # m_resRef[8] at +0, no other state
    'members': (),
    'field_mapped': False,
    'returns': 'u32',              # both sides return `this` in eax
    'extra': {
        # ours imports memcpy from msvcprt.dll (call through unbound IAT
        # 0x103fa10 -> junk); the exe copies inline (rep movs 0x78acee).
        # ours-side only, inline_ok: the exe's inline rep movs is its
        # counterpart.  The 'copy' action IS memcpy's honest semantics.
        'memcpy_ours': ('import', 'memcpy'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sobj = blk_alloc(4)            # CString object {m_pchData}
    cdata = blk_alloc(32)          # CStringData hdr 12 + chars up to 19+NUL
    chars = cdata + 12
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('s', sobj, 4, 'ref')])

    s = inp['s']
    m.uc.mem_write(cdata, struct.pack('<iii', -1, len(s), len(s) + 1))
    m.uc.mem_write(chars, s + b'\0')
    m.uc.mem_write(sobj, struct.pack('<I', chars))

    if side == 'ours':
        # memcpy from the import table, honest 3-arg copy (cdecl: caller
        # cleans, pop 0).  inline_ok: exe does the same copy inline.
        m.add_stub({'name': 'memcpy', 'addr': addrs['memcpy_' + side],
                    'kind': 'iat', 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'inline_ok': True,
                    'action': 'copy'})
    return m


SETS = {
    'set1-lower-clip-in': dict(s=b'ar1000'),
    'set2-exact-8': dict(s=b'magmiss!'),
    'set3-over-8-clip': dict(s=b'averylongname'),
    'set4-empty': dict(s=b''),
    'set5-edges-60-7b': dict(s=b'ab_`{z0'),
    'set6-high-bit-80': dict(s=b'\x80\x60\x7bup'),
    'set7-already-upper': dict(s=b'AR1001'),
}
