"""0x78AC50 CResRef::operator=(BYTE* resRef) -> CResRef (by value, sret).

exe (0x78ac50..0x78acbb, sret-thiscall: arg0 = hidden sret buffer, arg1 =
resRef, this = ecx, `ret 8`):
  0x78ac57..0x78ac5e  2-dword inline copy resRef -> m_resRef (no memset:
                      a full 8-byte overwrite)
  0x78ac63..0x78ac7b  INLINED MakeUpper toupper loop (unsigned `jbe 0x60`
                      / `jae 0x7b` bounds), stops at the first NUL
  0x78ac8f..0x78ac9f  NUL arm: zero-fill m_resRef[i+1 .. 7] (the exe's
                      inline MakeUpper tail; ours calls MakeUpper 0x78AD90
                      out-of-line, same semantics)
  0x78ac7d..0x78ac88 / 0x78acab..0x78acb7  copy the 8 result bytes into
                      the sret; `mov eax, esi/sret` -> returns the sret
                      pointer
Ours (src/CResRef.cpp:157): `memcpy(m_resRef, resRef, RESREF_SIZE);
MakeUpper(); return *this;` -- same contract, ours' MakeUpper is a real
call (unstubbed here: it runs natively, pure loop) while the exe inlined
it, so ours' call lane has one extra callee the exe executes inline; the
compared lanes are the retval and the this/sret final state.  ours'
MakeUpper NUL arm calls the CRT memset import (0xbcf12d thunk, unbound
IAT) -> explicit iat stub with action 'fill' (c4091b0 kit); without it
the thunk executes garbage bytes and the tail zero-fill silently
vanishes.
Sets drive: lowercase with NUL (zerofill tail), full-8 lowercase (no
zerofill), mixed case, all-NUL src (fill-7 arm), high bytes passing the
unsigned bounds unchanged, junk-after-NUL wiped by the zerofill, and a
pre-junked `this` proving the full overwrite.
"""

CASE = {
    'name': 'CResRef::operator=(BYTE*)',
    'short': 'copy + inline/extraline MakeUpper, sret by value',
    'exe': 0x78AC50,
    'ours': ('map', '??4CResRef@@QAE?AV0@PAE@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',              # the sret pointer
    'extra': {'memset_ours': ('import', 'memset')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sret = blk_alloc(8)
    src = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('sret', sret, 8, 'ref'), ('src', src, 8, 'ref')])
    m.uc.mem_write(this, inp['pre_this'])
    m.uc.mem_write(src, inp['src'])
    if side == 'ours':
        # MakeUpper NUL arm: memset(m_resRef+i+1, 0, 7-i) via the CRT
        # import thunk -- intercept with the real fill semantics
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m


def _s(src, pre_this=b'OLDJUNK'):
    return {'src': bytes(src).ljust(8, b'\0')[:8], 'pre_this': pre_this}


SETS = {
    'set1-lower-nul-zerofill': _s(b'ar1000'),
    'set2-full8-no-nul': _s(b'abcdefgh'),
    'set3-mixed-case': _s(b'Ab9!zZ-_'),
    'set4-all-nul-src': _s(b'\0' * 8),
    'set5-high-bytes-pass': _s(b'\x80\xe1\xff\x01\0\0\0\0'),
    'set6-junk-after-nul-wiped': _s(b'ab\0cdefg', b'JUNKJUNK'),
    'set7-upper-unchanged': _s(b'REDAREA'),
}
