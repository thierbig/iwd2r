"""Differential emu case: CDimmKeyTable::Hash (exe 0x78B650).

Hash is the leaf of the CDimmKeyTable rehash family: thiscall ret 8,
args (CResRef& resRef, int nResType), divisor m_nEntries (this+0xC).

Shape per the exe listing (0x78b650-0x78b6cb): unsigned div everywhere
(div ebp, ebp=0x2f for the %47; div [ecx+0xC] for %m_nEntries); a jump
table at 0x78b6cc shifts k=1..7 by 3*k bits (k=0 no shift);
``mov al,[esi+edx]`` zero-extends the byte, so a >=0x80 byte must hash
the same as ours' BYTE GetAt.  Final ``lea eax,[edi+ebx]; xor edx,edx;
div [ecx+0xC]; mov eax,edx``.

No stubs: both sides run real code; the only memory touched is the
arg block and this.  Sets cover empty (0 iterations), 1/2/8 chars (all
shift widths), 8-byte wrap (v1 overflows 32 bits), 0x80 bytes, and a
negative-ish nResType (27*a3 sign width).
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::Hash',
    'short': 'KeyTable::Hash',
    'exe': 0x78B650,
    'ours': 'CDimmKeyTable::Hash',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_nEntries',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x24)
    rrblk = blk_alloc(8)
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('resRef', rrblk, 8, 'ref'),
                 ('nResType', a1, 4, 'val')])
    rr = inp['rr'][:8].ljust(8, b'\x00')
    m.set_arg('resRef', 0, rr)
    m.set_arg('nResType', 0, struct.pack('<I', inp['ty'] & 0xFFFFFFFF))
    m.set_this(off['m_nEntries'], struct.pack('<I', inp['n']))
    return m


SETS = {
    # Empty resref: loop breaks at k=0, result (1 + 27*ty) % n.
    'empty': {'rr': b'', 'ty': 0x11, 'n': 47},
    # One char: only the k=0 (unshifted) term.
    'one': {'rr': b'Z', 'ty': 0, 'n': 47},
    # Two chars: k=1 shift (<<3).
    'two': {'rr': b'ab', 'ty': 0x101, 'n': 1024},
    # Full 8 chars: every jump-table shift, and v1 wraps 32 bits
    # (product of eight (b%47) terms exceeds 2^32).
    'full8': {'rr': b'ABCDEFGH', 'ty': 0x101, 'n': 4096},
    # Bytes >= 0x80: exe zero-extends (mov al,[..]); ours GetAt returns
    # BYTE.  A DIFF here is the sign-extension finding.
    'high-bytes': {'rr': b'\x80\xff\x81\x7f\xfe\x90\xa0\xb0', 'ty': 0x2b, 'n': 997},
    # Negative-ish nResType: 27*a3 must match at 32-bit width both sides.
    'neg-type': {'rr': b'MN', 'ty': 0xFFFF0017, 'n': 53},
    # n=1 edge: v3 % 1 == 0 kills v1, final % 1 == 0.
    'n1': {'rr': b'QWERTY12', 'ty': 0x35, 'n': 1},
}
