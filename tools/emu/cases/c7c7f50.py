"""0x7C7F50 untransform_subband0(prv, buf, step, count) -- leaf function
(no callees on either side), cdecl, void.

Fix under test (commit 08bd6fcc4): ours' count == 2 arm was an empty
loop; the exe (0x7c7f78-0x7c7fc0) runs one butterfly pair per iteration
-- step iterations, count only selects the arm:
    b0  = prv_lo + 2*prv_hi + old_b0
    b1  = 2*old_b0 - prv_hi - old_b1
    prv = (old_b0, old_b1) as two 16-bit halves;  prv += 4; buf += 4
count == 4 (0x7c7fd0..) and the general arm close the rest.  With an odd
count>>1 the general arm first does two rows by themselves
(0x7c80a1..0x7c80d4) and carries them into the groups of four; ours used to
skip them.  No shipped file has such a row count, a modded one can.

Args are 'ref' cells -- start() pushes the cell address for 'ref', so
the cells ARE the prv/buf buffers; step/count are 'val' cells.  Sizes
are per-set: buf needs 2*step ints (count 2), 4*step ints (count 4)
and 4*step + (7*step+1)*4 bytes (general, last outer iteration walks
to int index 7*step); prv needs 4 bytes per iteration plus the
initial quad read.

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
state is the two planted buffers plus the two scalar cells compared
byte-for-byte after the run; no stubs exist.
"""

import struct

CASE = {
    'name': 'untransform_subband0',
    'short': 'untransform_subband0',
    'exe': 0x7C7F50,
    'ours': 'untransform_subband0',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def seed(n, salt):
    return bytes((i * 7 + salt * 13 + 41) % 256 for i in range(n))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    prv = blk_alloc(inp['prv_len'])
    buf = blk_alloc(inp['buf_len'])
    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('prv', prv, inp['prv_len'], 'ref'),
                 ('buf', buf, inp['buf_len'], 'ref'),
                 ('step', blk_alloc(4), 4, 'val'),
                 ('count', blk_alloc(4), 4, 'val')])
    m.set_arg('step', 0, struct.pack('<i', inp['step']))
    m.set_arg('count', 0, struct.pack('<i', inp['count']))
    m.uc.mem_write(prv, seed(inp['prv_len'], 1))
    m.uc.mem_write(buf, seed(inp['buf_len'], 2))
    return m


SETS = {
    # THE FIX: the count == 2 butterfly, step pairs per call.
    'fix-count2-step3': dict(step=3, count=2, prv_len=16, buf_len=24),
    'count2-step1': dict(step=1, count=2, prv_len=8, buf_len=8),
    'count2-step2': dict(step=2, count=2, prv_len=12, buf_len=16),
    # adjacent arm, unchanged by the fix: 4-lane butterfly.
    'count4-step3': dict(step=3, count=4, prv_len=16, buf_len=48),
    'count4-step1': dict(step=1, count=4, prv_len=8, buf_len=16),
    # general arm with even lane count (count>>1 == 4).
    'general-even-step3': dict(step=3, count=8, prv_len=32, buf_len=104),
    # odd count>>1: two rows, then groups of four.
    'odd-count6-step1': dict(step=1, count=6, prv_len=8, buf_len=24),
    'odd-count6-step3': dict(step=3, count=6, prv_len=16, buf_len=72),
    'odd-count10-step2': dict(step=2, count=10, prv_len=8, buf_len=80),
    'odd-count14-step1': dict(step=1, count=14, prv_len=8, buf_len=56),
}
