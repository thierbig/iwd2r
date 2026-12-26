"""0x7C8170 untransform_subband(prv, buf, step, count) -- leaf function
(no callees on either side), cdecl, void.

Fix under test (commit 5d90adf3f + follow-up), the count == 4 arm
(0x7c81a8-0x7c8220).  Four defects found by reading + this case:
- v5/v6 were seeded at buf + 3*step and buf + 2*step BYTES; the exe
  seeds them at int offsets 3*step and 2*step (lea scaling:
  buf + 12*step and buf + 8*step bytes, 0x7c81ba/0x7c81db/0x7c81fa).
- the first store dropped the old buf[0] accumulator: `add esi,ebx`
  at 0x7c81b6 makes lane 0  prv[0] + 2*prv[1] + old_buf0.
- the second prv word sits at int index 1 (mov [ecx-4],eax at
  0x7c821d, byte +4); ours stored it at v26+4 INTS (byte +16).
- the 2*step lane is a dword RMW (mov [ebp],eax at 0x7c81ee); ours
  did a 1-byte += through unsigned char* v6.

Lanes sit at int offsets 0 / step / 3*step / 2*step (v4 = buf+4*step
bytes, v5 = buf+12*step bytes, v6 = buf+8*step bytes), advancing one
int per iteration; prv gets its pair written at bytes 8i and 8i+4
(v26 += 2 ints per iteration).  The general arm (count>>2 butterflies
of four, prv pair v26[0..1], 8 bytes per outer iteration) closes the
else side; its odd-lane path is even here.

Args are 'ref' cells -- start() pushes the cell address for 'ref', so
the cells ARE the prv/buf buffers; step/count are 'val' cells.

Expected verdict: EQUAL per set -- 'returns' is 'void', the measured
state is the two planted buffers plus the two scalar cells compared
byte-for-byte after the run; no stubs exist.
"""

import struct

CASE = {
    'name': 'untransform_subband',
    'short': 'untransform_subband',
    'exe': 0x7C8170,
    'ours': 'untransform_subband',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def seed(n, salt):
    return bytes((i * 5 + salt * 11 + 43) % 256 for i in range(n))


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
    # THE FIX: count == 4 arm, step butterflies, lanes at int offsets
    # 0 / step / 3*step / 2*step.
    'fix-count4-step3': dict(step=3, count=4, prv_len=40, buf_len=48),
    'count4-step1': dict(step=1, count=4, prv_len=24, buf_len=16),
    'count4-step2': dict(step=2, count=4, prv_len=40, buf_len=32),
    # general arm (count>>2 == 2 quads), even lanes.
    'general-even-step3': dict(step=3, count=8, prv_len=32, buf_len=104),
}
