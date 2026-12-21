"""0x7B6F20 CVidBlitter::SoftKeyRow(pDest, pSrc, nBytes, nKey).

exe 0x7B6F20 (thiscall, this unused [ebp-4]@0x7b6f27, ret 0x10 @0x7b706a):
FORWARD word copy of a 16bpp row, skipping words equal to the color
key.  Same dword-loop skeleton as SoftKeyRow's mirror sibling without
the ror (plain copy: edx = loaded dword @0x7b6f59, eax ^= key
@0x7b6f5b):
  both words key -> write nothing @0x7b6f5d
  only low src word key -> shr edx,0x10, store high word @0x7b6f65
  only high src word key -> store low word @0x7b6f75
  neither -> store the dword @0x7b6f7a.
Tails key-check the whole word (0x7b702c: cmp ax,bx / je skips both
bytes, else writes both @0x7b7036).  dest&3 split (0x7b6f3a/0x7b6f42/
0x7b6f9f/0x7b6fbf): the dest&3==2 arm copies the leading src word
[esi],[esi+1] @0x7b6fd2 first; dest&3 odd with nBytes>=4 asserts via
CUtil::UtilAssert 0x780c00 @0x7b7048 and writes nothing (waived, see
evidence parity_waiver; odd nBytes is unreachable -- row counts are
2*width, and the tails there read outside the row).

The caller SoftSrcKeyBlt replicates the 16-bit key across the dword it
pushes (0x7b754c mov ebp,eax / 0x7b7552 shl ebp,0x10 / 0x7b7555 or
ebp,eax), so both per-word compares test the same K; ours takes WORD
nKey and compares each word against K.  This case drives the row
directly with the caller's replicated-key contract, key hits covering
every loop branch (low-half, high-half, both-half skip), a key tail
word, a key leading word in the dest&3==2 arm and the empty row.

No stub drives control flow; the driven diversity is the key-hit
pattern plus nBytes/alignment (visible as different write sets with
--verbose).  A UtilAssert stub is parked on the orig side only for
safety.
"""

import struct

CASE = {
    'name': 'CVidBlitter::SoftKeyRow',
    'short': 'blitter-softkeyrow',
    'exe': 0x7B6F20,
    'ours': ('map', '?SoftKeyRow@CVidBlitter@@SAXPAEPBEIG@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'utilassert': 0x780C00,   # exe CUtil::UtilAssert (never driven)
    },
}

BUFSZ = 0x40
KEY = 0xBEEF
BASE_WORD = 0x4000


def src_words(n, hits):
    """Row content: BASE_WORD+i everywhere except key words at `hits`."""
    words = [BASE_WORD + i for i in range(BUFSZ // 2)]
    for i in hits:
        words[i] = KEY
    out = bytearray()
    for w in words:
        out += struct.pack('<H', w)
    return bytes(out)


def build(side, inp, pe, addrs, ctx):
    # unicorn only loads in the emu venv -- import inside build (case contract)
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # exe is thiscall (hidden this, unused); ours is a static member (cdecl)
    conv = 'thiscall' if side == 'orig' else 'cdecl'

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    dst = blk_alloc(BUFSZ) + inp['mis']   # dest alignment under test
    src = blk_alloc(BUFSZ)
    ncell = blk_alloc(4)
    kcell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], conv, this, CASE['this_size'],
                [('pDest', dst, BUFSZ - inp['mis'], 'ref'),
                 ('pSrc', src, BUFSZ, 'ref'),
                 ('nBytes', ncell, 4, 'val'),
                 ('nKey', kcell, 4, 'val')])
    m.set_arg('nBytes', 0, struct.pack('<I', inp['n']))
    # the exe caller pushes (K<<16)|K (0x7b754c/0x7b7552/0x7b7555)
    m.set_arg('nKey', 0, struct.pack('<I', (KEY << 16) | KEY))
    m.uc.mem_write(dst, b'\xaa' * (BUFSZ - inp['mis']))
    m.uc.mem_write(src, src_words(inp['n'], inp['hits']))

    if side == 'orig':
        m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                    'addr': addrs['utilassert'], 'conv': 'cdecl',
                    'nargs': 4, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 1}})
    return m


SETS = {
    'k-n0-empty':        dict(n=0, mis=0, hits=[]),
    'k-n2-key':          dict(n=2, mis=0, hits=[0]),
    'k-n2-clean':        dict(n=2, mis=0, hits=[]),
    'k-n6-tailkey':      dict(n=6, mis=0, hits=[2]),
    'k-n6-tailclean':    dict(n=6, mis=0, hits=[]),
    'k-n16-lo-half':     dict(n=16, mis=0, hits=[1]),
    'k-n16-hi-half':     dict(n=16, mis=0, hits=[4]),
    'k-n16-both-halves': dict(n=16, mis=0, hits=[6, 7]),
    'k-n8d2-leadkey':    dict(n=8, mis=2, hits=[0]),
    'k-n20d2-tailkey':   dict(n=20, mis=2, hits=[9]),
    'k-n22d2-full':      dict(n=22, mis=2, hits=[]),
}
