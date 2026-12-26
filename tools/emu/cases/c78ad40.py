"""0x78AD40 CResRef::operator=(const char* pName) -> CResRef (sret).

exe (0x78ad40..0x78ad7f, sret-thiscall `ret 8`, this=ecx): zeroes both
m_resRef dwords first (0x78ad49/0x78ad50), then copies up to 8 bytes
from the NUL-terminated pName with unsigned byte semantics: `test al,
al` NUL break (0x78ad58), store, then unsigned '`'/'{' bounds
(`jbe`/`ja`, 0x78ad5e/0x78ad62) with `sub al, 0x20` uppercase re-store.
Copies this -> sret at 0x78ad77..0x78ad7c and returns sret in eax.
Stub-free (no calls, pName addressed as this-relative delta).

Ours (src/CResRef.cpp `// 0x78AD40`): same shape -- memset, unsigned
char loop, same break/uppercase order.  Only CRT memset runs unstubbed
in ours' lane (unstubbed calls are not compared).

Fixture: this pre-junked per set (proves the zero-fill), pName = 9-byte
block (8 chars + 0xAA sentinel the loop cap must never read), sret
block.  Sets drive: lowercase + zero fill, full-8 no-NUL exhaustion,
mixed case, all-NUL, high bytes (unsigned, not uppercased), junk after
an embedded NUL wiped, '`'/'{' boundaries, short name over long junk.
"""

CASE = {
    'name': 'CResRef::operator=(const char*)',
    'short': 'char* assign: zero-fill, NUL break, unsigned uppercase',
    'exe': 0x78AD40,
    'ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,                # RESREF = 8-byte char array at +0 (both)
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',              # sret buffer pointer in eax
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sret = blk_alloc(8)
    pname = blk_alloc(9)           # 8 copied bytes + sentinel, never read
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('sret', sret, 8, 'ref'), ('pname', pname, 9, 'ref')])
    m.uc.mem_write(this, inp['pre_this'])
    m.uc.mem_write(pname, inp['pname'] + b'\xaa')
    return m


def _s(pname, pre_this=b'JUNKJUNK'):
    return {'pname': pname, 'pre_this': pre_this.ljust(8, b'\0')[:8]}


SETS = {
    'set1-lower-nul-zerofill': _s(b'ar1000'),
    'set2-full8-no-nul': _s(b'abcdefgh'),
    'set3-mixed-case': _s(b'Ab9!zZ-_'),
    'set4-all-nul': _s(b''),
    'set5-high-bytes': _s(b'\x80\xe1\xff\x01'),
    'set6-junk-after-nul-wiped': _s(b'ab\0cdefg'),
    'set7-boundary-chars': _s(b'`az{'),
    'set8-short-over-junk': _s(b'red10'),
}
