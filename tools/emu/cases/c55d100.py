"""0x55D100 CGameAnimationType::GetNeckOffsets(this, NECK_POINTS& sret, SHORT nDirection)

Exe 0x55D100-0x55D113 (ret 0x8): the 4-byte NECK_POINTS struct is returned
through the hidden sret pointer (stack arg 0), nDirection is stack arg 1:
`movswl 0x8(%esp),%eax; sar $1,%eax; mov 0x22(%ecx,%eax,4),%ecx;
mov 0x4(%esp),%eax; mov %ecx,(%eax); ret $8`.  Details proved by this case:
  * `sar $1` is an ARITHMETIC shift (floor division); on the non-negative
    range 0..16 it indexes entries 0..8, and our port returns the identical
    packed pair (`nDirection >> 1` for nDirection >= 0).
  * the 8-entry table at +0x22 is read as a 32-bit packed pair of SHORTs
    (x low word, y high word) and written verbatim to sret.
  * nDirection 15 and 16 read entries 7 and 8 (the 16.. boundaries; 16
    reads past the table at +0x42).
The whole this block gets distinct per-byte values so reads outside the
table land on distinguishable dwords, the 32-byte table is filled with
distinct pairs, and the sret block prefilled 0x55AA55AA so the 4-byte store
is visible in the final arg state.  Returns 'ptr' (EAX = sret pointer on
both sides).

Waiver -- negative nDirection is an exe-UB arm, NO set (c4c7600
ReverseFind==-1 precedent): the exe's `sar $1` computes entry -1 for
nDirection -1/-2 (reading the dword at this+0x1E,
m_pSndDeath/m_nSndFreq bytes), -2 for -3/-4, and so on -- an OOB read
outside the 8-entry table at this+0x22 whose value depends on unrelated
adjacent members.  Project rule: we do not copy exe undefined behaviour
(OOB reads/writes, leaks, dropped guards), so the port keeps the in-range
result and returns {0, 0} for nDirection < 0 instead of reproducing that
read.  No set compares the negative arm: the exe result is an OOB read
and our safe arm deliberately differs.
"""

import struct

CASE = {
    'name': 'CGameAnimationType::GetNeckOffsets',
    'short': 'AnimType::GetNeckOffsets',
    'exe': 0x55D100,
    'ours': 'CGameAnimationType::GetNeckOffsets',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

TABLE = [(0x0102 + i * 0x0101, -0x0200 - i * 0x111) for i in range(8)]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    res = blk_alloc(4)
    ndir = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sret', res, 4, 'ref'), ('nDirection', ndir, 4, 'val')])
    # distinct bytes outside the table so the entry-8 boundary read lands on
    # a distinguishable dword, not a uniform poison
    m.uc.mem_write(this, bytes(((i * 7 + 3) & 0xFF)
                              for i in range(CASE['this_size'])))
    for i, (x, y) in enumerate(TABLE):
        m.uc.mem_write(this + 0x22 + 4 * i,
                       struct.pack('<hh', x, y))
    m.set_arg('sret', 0, b'\xAA\x55\xAA\x55')
    m.set_arg('nDirection', 0, struct.pack('<i', inp['ndir']))
    return m


SETS = {f'ndir-{d:+d}': dict(ndir=d) for d in range(17)}
