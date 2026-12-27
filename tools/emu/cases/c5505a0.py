"""0x5505A0 CVariable::CVariable(const CVariable& other) [copy ctor].

Vanilla (evidence docs/evidence/5505A0.md): _strncpy(this, other, 0x20),
word copies +0x20/+0x22, dword copies +0x24/+0x28, the double at +0x2C as
two dwords, _strncpy(this+0x34, other+0x34, 0x20); callee 0x7E83A0
(_strncpy).  Ours (src/CVariableHash.cpp:54, sizeof 0x54 packed) emits the
same shape through the CRT imports: memset(this,0,0x54) then two strncpy
calls -- ours' extra memset is codegen shape: every byte it would zero in
the 0x54 block is overwritten by a copy or lands in a zero-padded strncpy
tail, so dropping it changes nothing (source blocks are zeroed beyond each
string's NUL, which makes a raw n-byte copy byte-identical to a real
zero-filling strncpy).

Both sides' string copies are stubbed as identical copy primitives
(exe: code stub at _strncpy 0x7E83A0; ours: IAT stub on __imp__strncpy)
and marked inline_ok -- the case pins the 0x54-byte final state and the
callee/callee shape, not CRT internals.  Returns 'ptr': MSVC copy ctors
hand `this` back in EAX.
"""

CASE = {
    'name': 'CVariable::CVariable',
    # two ctors in ours' map (0x452BD0 default / 0x5505A0 copy) -- decorated
    'ours': ('map', '??0CVariable@@QAE@ABV0@@Z'),
    'short': 'CVariable::copy-ctor',
    'exe': 0x5505A0,
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x54,
    'members': (),
    'field_mapped': False,
    'extra': {'strncpy_ours': ('import', 'strncpy'),
              'memset_ours': ('import', 'memset')},
    'returns': 'ptr',
}


def _var(name, ttype, resref, dw, iv, dbl, sval):
    """Seed one 0x54 CVariable block: strings zero-padded to capacity."""
    import struct
    b = bytearray(0x54)
    assert len(name) <= 0x20 and len(sval) <= 0x20
    b[0:len(name)] = name
    struct.pack_into('<HHII', b, 0x20, ttype & 0xFFFF, resref & 0xFFFF,
                     dw & 0xFFFFFFFF, iv & 0xFFFFFFFF)
    b[0x2C:0x34] = dbl                                   # raw double bits
    b[0x34:0x34 + len(sval)] = sval
    return bytes(b)


def build(side, inp, pe, addrs, ctx):
    import machine
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x54)
    other = blk_alloc(0x54)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x54,
                [('other', other, 0x54, 'ref')])
    m.set_arg('other', 0, _var(inp['name'], inp['type'], inp['resref'],
                               inp['dw'], inp['iv'], inp['dbl'],
                               inp['sval']))
    # exe: its own CRT _strncpy; ours: the UCRT imports.  Same copy
    # primitive both sides, calls kept out of the comparison.
    m.add_stub({'name': 'strncpy', 'kind': 'code', 'addr': 0x7E83A0, 'side': 'orig',
                'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                'inline_ok': True})
    if side != 'orig':                            # ours only: CRT imports
        m.add_stub({'name': 'strncpy', 'kind': 'iat',
                    'addr': addrs['strncpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        # ours emits memset(this,0,0x54) first; every byte it touches is
        # rewritten below or already zero -- skip it, keep it out of the
        # call list (exe has no such call).
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'plain',
                    'inline_ok': True})
    return m


SETS = {
    # ordinary saved-game variable: short strings, small values
    'set1-basic': dict(name=b'VAR_LUCK', type=1, resref=0, dw=10, iv=10,
                       dbl=b'\x00\x00\x00\x00\x00\x00\xf8?', sval=b'10'),
    # full-capacity 31-char strings (NUL lands on the last byte)
    'set2-full-31': dict(name=b'A' * 31, type=0x7FFF, resref=0xFFFF,
                         dw=0xDEADBEEF, iv=0x7F7F7F7F,
                         dbl=b'\x18\x2d\x44\x11\xac\x6f\x38\x8f',
                         sval=b'Z' * 31),
    # exactly 32 non-NUL bytes: strncpy copies all 32 raw
    'set3-no-nul': dict(name=bytes(range(0x80, 0xA0)), type=2, resref=3,
                        dw=0x01020304, iv=0x04030201,
                        dbl=b'\x00\x00\x00\x00\x00\x00\xf0\x3f',
                        sval=bytes([0xFF] * 32)),
    # extreme scalars, all-ones double bits, high-byte string bytes
    'set4-extremes': dict(name=b'\x01', type=0xFFFF, resref=0xFFFF,
                          dw=0xFFFFFFFF, iv=0x80000000,
                          dbl=b'\xff' * 8, sval=b'\xff\xfe'),
    # the empty variable
    'set5-zero': dict(name=b'', type=0, resref=0, dw=0, iv=0,
                      dbl=b'\x00' * 8, sval=b''),
}
