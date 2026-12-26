"""0x78ABB0 CResRef::operator==(const char* pName) const -> BOOL.

Case-insensitive resref compare against a C string, 8 bytes max, with the
exe's split signedness: the PNAME byte is compared SIGNED (movsx, `jl`/`jg`
against 0x61/0x7a) while the M_RESREF byte is compared UNSIGNED (`jb`/`ja`,
zero-extended).  Any high-byte (0x80+) pname char therefore mismatches the
same byte in m_resRef -- a byte-for-byte identical buffer is NOT equal.
That split is intentional on both sides (src NOTE comments) and the sets
prove it.

exe (0x78abb0..0x78ac1d, `ret 4`, this=ecx):
  0x78abb6 cmp byte [eax],0      pname[0]=='\0' fast path: TRUE iff
  0x78abbb..0x78abc3               m_resRef[0]==0 (sete)
  0x78abd1 loop: al = pname[i]; signed 'a'..'z' check -> ecx = c-0x20
                 else movsx ecx, al (SIGNED extend)
         al = m_resRef[i]; unsigned 'a'..'z' check -> eax = c-0x20
         else and eax,0xff (UNSIGNED extend)
  0x78ac00 cmp ecx,eax; jne -> 0 (FALSE) at 0x78ac19
  0x78ac04 test ecx,ecx; je -> 1 (TRUE) at 0x78ac0f (NUL terminates EQUAL)
  0x78ac0a loop cap edi==8 -> 1 (TRUE) at 0x78ac0f
No callees on either side -- the case is stub-free; the comparison lanes
are the retval plus the untouched `this`/pname buffer state (a stray
read past pname[8] would hit the 0xAA sentinel and show in the final
state, but both sides loop-cap at 8).

Ours (src/CResRef.cpp:122): the same loop with `int c1` from the signed
`char` pname (the NOTE: Signed math comment) and `int c2` from the BYTE
m_resRef (NOTE: Unsigned math); map ??8CResRef@@QBEHPBD@Z (public
thiscall const, BOOL=int, const char*).
Sets drive every arm: lowercase-pname/uppercase-m match (both toupper
paths), high-byte signedness split, mid-string mismatch, pname-NUL fast
path into empty and non-empty m_resRef, full-8 no-NUL loop exhaustion,
lowercase m_resRef (unsigned toupper), mixed case.
"""

CASE = {
    'name': 'CResRef::operator==(const char*)',
    'short': 'case-insensitive compare, signed pname vs unsigned m_resRef',
    'exe': 0x78ABB0,
    'ours': ('map', '??8CResRef@@QBEHPBD@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,                # RESREF = 8-byte char array at +0 (both)
    'members': (),
    'field_mapped': False,
    'returns': 'u32',              # BOOL
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    pname = blk_alloc(9)           # 8 compared bytes + sentinel, never read
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('pname', pname, 9, 'ref')])
    m.uc.mem_write(this, inp['m_res'])
    m.uc.mem_write(pname, inp['pname'] + b'\xaa')
    return m


def _s(m_res, pname):
    return {'m_res': m_res.ljust(8, b'\0')[:8], 'pname': pname}


SETS = {
    'set1-lower-pname-upper-m': _s(b'AR1000\0\0\0', b'ar1000'),
    'set2-high-byte-signedness': _s(b'\xffMAG\0\0\0\0', b'\xff'),
    'set3-mismatch-at-6': _s(b'AR1000Y', b'ar1000X'),
    'set4-empty-both': _s(b'\0' * 8, b''),
    'set5-empty-pname-nonempty-m': _s(b'AR1000\0\0\0', b''),
    'set6-full8-no-nul': _s(b'MAGMISS!', b'MAGMISS!'),
    'set7-lower-m-upper-pname': _s(b'ar1000\0\0', b'AR1000'),
    'set8-mixed-case': _s(b'MIXED\0\0\0', b'MiXeD'),
}
