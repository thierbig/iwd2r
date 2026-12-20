"""CASE 0x7C87B0 CCrypt::DecryptText (ours
?DecryptText@CCrypt@@QAEHPADAAH@Z, src/CCrypt.cpp:78).

exe body 0x7C87B0-0x7C882C vs ours 0x4a7d20-0x4a7d8c -- fully
self-contained (no calls; the header compare is exe `repe cmpsb`
0x7c87cd vs ours' inlined 2-byte word compare 0x4a7d32-3a):

  BOOL CCrypt::DecryptText(CHAR* pszText, INT& nSize)
    nSize gate:   exe `cmp ebx,2 / jl fail` 0x7c87b9-c (nSize <
                  nHeaderSize) -- ours originally compiled
                  `cmp ecx,0x40 / jl` 0x4a7d2d (nSize < nKeySize);
                  FIXED to `nSize < nHeaderSize` (exe listing is the
                  authority; for 2 <= nSize < 64 ours returned FALSE
                  where the exe decrypts, e.g. a 40-byte payload).
    header check: memcmp(pszText, ENCRYPT_HEADER, 2) != 0 -> FALSE
                  (exe hdr global 0x85eb88 = FF FF / key global
                  0x85eb8c; ours 0xc4dc38 / 0xc4dc40, real image
                  data both sides -- no plant needed).
    nSize -= 2; shift loop pszText[i] = pszText[i+2] for i < nSize
    (exe 0x7c87e8-f4 vs ours 0x4a7d46-52).
    XOR loop pszText[j] ^= ENCRYPT_KEY[k], k = (k+1) % 64 via the
    SAME signed-mod idiom on both sides (`and ecx,0x8000003f / jns /
    dec / or 0xffffffc0 / inc` exe 0x7c880b-17, ours 0x4a7d6a-76).
    return TRUE; both fail arms return FALSE; ret 8 (thiscall).

Fixture: two planted blobs per side (symmetric addresses) -- TXT
0x100 bytes of deterministic filler with the 2-byte header prefix
planted per set, NSZ a dword cell holding the inbound nSize; both
args pushed by address ('ref').  No stubs at all -- every byte write
lands in the write stream and final_state (exe and ours write the
same byte granularity).

Sets: dc-short (nSize=1 -> gate FALSE both sides) / dc-header
(nSize=40, text not FF FF-prefixed -> header FALSE) / dc-small
(nSize=10, decrypts 8 bytes -- the arm the old nKeySize gate got
wrong) / dc-full (nSize=70, decrypts 68 bytes, key index wraps past
64 exercising the mod idiom).
"""
import struct

CASE = {
    'name': 'CCrypt::DecryptText',
    'short': 'CCryptDec',
    'exe': 0x7C87B0,
    'ours': ('map', '?DecryptText@CCrypt@@QAEHPADAAH@Z'),
    'convention': 'thiscall',
    'this_class': 'CCrypt',
    'this_size': 1,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'image': [],
    'extra': {},
}

FILLER = bytes((0x20 + i) & 0xFF for i in range(0x100))

W = dict(size=10, header=b'\xff\xff')
SETS = {
    'dc-short': dict(W, size=1),
    'dc-header': dict(W, header=b'\xaa\xbb'),
    'dc-small': dict(W),
    'dc-full': dict(W, size=70),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    txt = blk_alloc(0x100)
    nsz = blk_alloc(4)
    this = blk_alloc(1)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'thiscall', this, 1,
                [('txt', txt, 0x100, 'ref'), ('nsz', nsz, 4, 'ref')])
    m.set_arg('txt', 0, inp['header'] + FILLER[2:])
    m.set_arg('nsz', 0, pack('<i', inp['size']))

    return m
