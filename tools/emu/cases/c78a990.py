"""0x78A990 CResRef::CResRef(const char* pName).

exe 0x78a990..0x78a9c8 ret 4: zeroes both dwords of this, then i<8 loop —
dl = pName[i], break on NUL, store, upcase via unsigned 0x60/0x7b bounds
(cmp dl,0x60 jbe / cmp dl,0x7b jae → sub 0x20). No calls at all.

Ours (src/CResRef.cpp 0x78A990): memset(m_resRef,0,8) + same loop with
char compares against '`'/'{' — identical outcomes incl. high-bit bytes
(>=0x80 fail both signed and unsigned lower bounds differently but never
fall inside 0x61..0x7a).

Fixture: arg is ('p', buf, 12, 'ref') with planted chars; no stubs on
either side (function is pure). Sets exercise clip-at-8, NUL breaks at
0/2, 0x60/0x7b edges, high-bit 0x80, already-upper.
"""
CASE = {
    'name': 'CResRef::CResRef(const char*)',
    'short': 'ctor from char*, pure loop, no stubs',
    'exe': 0x78A990,
    'ours': ('map', '??0CResRef@@QAE@PBD@Z'),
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
    pbuf = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('p', pbuf, 12, 'ref')])
    m.uc.mem_write(pbuf, inp['p'])
    return m


SETS = {
    'set1-lower': dict(p=b'ar1000\0\0\0\0\0\0'),
    'set2-exact-8-no-nul': dict(p=b'magmiss!'),
    'set3-over-8-clip': dict(p=b'averylongname'),
    'set4-empty': dict(p=b'\0' * 12),
    'set5-nul-at-2': dict(p=b'ab\0ZZZZZ\0\0\0\0'),
    'set6-edges-60-7b': dict(p=b'`a{z123\0'),
    'set7-high-bit-80': dict(p=b'\x80\x60\x7bup\0\0\0'),
    'set8-already-upper': dict(p=b'AR1001\0\0'),
}
