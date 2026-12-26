"""0x78ACC0 CResRef::operator=(const CString& sName) -> CResRef (sret).

exe (0x78acc0..0x78ad35, sret-thiscall `ret 8`, this=ecx, sret=[esp+0xc]
on return): reads the CString arg NATIVELY -- esi = m_pchData ([esp+8]
deref), nDataLength = [esi-8]; zeroes both m_resRef dwords first
(0x78acd1/0x78acd5); copies min(8, len) RAW bytes with rep movsd/movsb
(0x78acee/0x78acf5) -- an embedded NUL does not stop the copy, trailing
bytes after a NUL inside the length are still taken; uppercases
min(8, len) bytes of m_resRef in place (unsigned `jbe`/`ja` against
0x60 '`' / 0x7b '{' at 0x78ad15..0x78ad1f); finally copies this -> sret
(0x78ad2d..0x78ad32) and returns sret in eax.

Ours (src/CResRef.cpp `// 0x78ACC0`): same shape via memset/memcpy and
the compat CString shim -- GetLength and operator const char* are
header-inline and CStringData (nRefs/nDataLength/nAllocLength at
m_pchData-12) is byte-identical to the exe, so one planted CString
works on both sides.  Ours' memset compiles to one inline `movq [edi],
xmm0`, but the min(8,len) memcpy goes through the CRT import thunk
0xbcf139 (unbound IAT executes garbage bytes) -> explicit iat stub
with action 'copy' (c4297c0/c4091b0 kit).

Fixture: CString block = 12-byte CStringData header + data + NUL, a
4-byte cell holding m_pchData passed by ref, this and sret blocks
pre-junked per set.  Sets drive: len>8 truncation, len<8 zero fill,
len==0 memset proof (pre-junked this), len==8 exact, embedded NUL with
junk after it (raw copy), '`'/'{' boundary chars (neither uppercased),
high bytes (unsigned compare leaves them), short copy over long junk.
"""

CASE = {
    'name': 'CResRef::operator=(const CString&)',
    'short': 'CString assign: zero-fill, min(8,len) raw copy, uppercase',
    'exe': 0x78ACC0,
    'ours': ('map', '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': '',
    'this_size': 8,                # RESREF = 8-byte char array at +0 (both)
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',              # sret buffer pointer in eax
    'extra': {'memcpy_ours': ('import', 'memcpy')},
}


def build(side, inp, pe, addrs, ctx):
    import struct

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(8)
    sret = blk_alloc(8)
    # CString object: one pointer (m_pchData); header 12 bytes below it.
    data = inp['cstr']
    n = len(data)
    obj = blk_alloc(4)
    hdr = blk_alloc(12 + n + 1)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 8,
                [('sret', sret, 8, 'ref'), ('pcs', obj, 4, 'ref')])
    m.uc.mem_write(this, inp['pre_this'])
    m.uc.mem_write(obj, struct.pack('<I', hdr + 12))
    m.uc.mem_write(hdr, struct.pack('<iii', -1, n, n + 1) + data + b'\0')
    if side == 'ours':
        # exe inlines rep movsd/movsb; ours calls the CRT memcpy import
        # thunk 0xbcf139 whose unbound IAT cell executes garbage ->
        # intercept with real copy semantics (c4297c0/c4091b0 kit)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


def _s(cstr, pre_this=b'OLDJUNK!'):
    return {'cstr': cstr, 'pre_this': pre_this.ljust(8, b'\0')[:8]}


SETS = {
    'set1-truncate-len11': _s(b'ar1000extra'),
    'set2-short-len5': _s(b'ab9!z'),
    'set3-empty-memsets': _s(b''),
    'set4-len8-exact': _s(b'RedArea1'),
    'set5-embedded-nul-raw-copy': _s(b'ab\0cdefg'),
    'set6-boundary-chars': _s(b'`az{A1'),
    'set7-high-bytes': _s(b'\x80\xe1\xff\x01'),
    'set8-short-over-junk': _s(b'ab', b'JUNKJUNK'),
}
