"""0x78AAF0 BOOL CResRef::operator!=(const CResRef& cResRef) const.

exe 0x78aaf0..0x78ab13 ret 4 (this=ecx, arg &other at entry [esp+4]):
pure inline two-dword compare, no calls at all — this[0] vs other[0]
(mov edx,[ecx] / mov esi,[eax] / cmp, jne -> TRUE at 0x78ab0d), then
this[1] vs other[1], equal -> xor eax,eax (FALSE) / else mov eax,1.
memcmp semantics: case-SENSITIVE, all 8 bytes always read (no NUL
short-circuit).

Ours (src/CResRef.cpp 0x78AAF0) map ??9CResRef@@QBEHABV0@@Z 0x6f2be0:
memcmp(m_resRef, other.GetResRef(), 8) != 0 — GetResRef is an inline
&this[0], so ours also reads all 8 bytes of both sides with no calls.

Zero stubs: neither image calls anything (ours' memcmp 8 expands to
inline cmp/jne pairs; any CRT call would surface as an unbound-import
crash, which the clean run disproves). this+0 = m_resRef and the arg
is the raw 8 comparison bytes on both images (listing-verified;
this_class left empty, c4a4fc0 precedent). Sets cover both dwords,
both edge bytes, case sensitivity, and high-bit equality.
"""

CASE = {
    'name': 'CResRef::operator!=(const CResRef&)',
    'short': 'inline 2-dword compare, memcmp semantics, no calls',
    'exe': 0x78AAF0,
    'ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    other = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('c', other, 8, 'ref')])
    m.uc.mem_write(this, inp['this_r'])
    m.uc.mem_write(other, inp['other'])
    return m


SETS = {
    'set1-identical': dict(this_r=b'AR1000\0\0', other=b'AR1000\0\0'),
    'set2-differ-dword0-b3': dict(this_r=b'AR1000\0\0', other=b'AR1001\0\0'),
    'set3-differ-dword1-b4': dict(this_r=b'AR1000\0\0', other=b'AR1100\0\0'),
    'set4-differ-dword1-b7': dict(this_r=b'AR1000\0\0', other=b'AR1000\0\x01'),
    'set5-high-bit-equal': dict(this_r=b'\x80R1000\0\0', other=b'\x80R1000\0\0'),
    'set6-case-differ': dict(this_r=b'AR1000\0\0', other=b'ar1000\0\0'),
    'set7-all-zero': dict(this_r=b'\0' * 8, other=b'\0' * 8),
}
