"""0x780C80 CUtil::UtilRandInt(LONG nRange, LONG nWeight) -> LONG [static].

Uniform random int in [0, nRange) offset by nWeight (end 0x780ca2,
cdecl, 2 stack args, caller cleanup, returns eax).  exe decode
(0x780c80-0x780ca2):
  call 0x7e8160                 -- CRT rand() (cdecl, eax = value)
  mov ecx,[esp+4]               -- nRange (args re-read AFTER the call)
  mov edx,[esp+8]               -- nWeight
  imul eax,ecx                  -- nRange * rand  (signed, wraps mod 2^32)
  sar eax,0xf                   -- >> 15 ARITHMETIC (signed shift)
  add eax,edx                   -- + nWeight
  cmp eax,ecx; jl 0x780c9c      -- nValue >= nRange ->
  lea eax,[ecx-1]               --   clamp to nRange-1
  test eax,eax; jge 0x780ca2    -- nValue < 0 -> xor eax,eax
  ret
Matches ours (src/CUtil.cpp, comment 0x780C80): `nWeight +
((nRange * rand()) >> 15)` with the same two clamps in the same order
-- LONG (signed) arithmetic throughout, imul/sar semantics on both
sides.

Stub doctrine (c40e670 rand precedent): rand is a same-named stub on
both sides (exe 0x7E8160 / ours compat ('map', '?iwd2r_rand@@YAHXZ'),
cdecl nargs 0 pop 0), default ret = the per-set rand value -- the
compared surface is the recorded one-call stream plus the returned
clamped value.  The sets flip the rand ret through all three clamp
regimes: in-range, >= nRange (high clamp), and negative (zero clamp),
including nRange = 0 (double clamp through nRange-1 = -1) and a
negative nRange.
"""

import struct

CASE = {
    'name': 'CUtil::UtilRandInt',
    'short': 'UtilRandInt',
    'exe': 0x780C80,
    'ours': ('map', '?UtilRandInt@CUtil@@SAHHH@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',           # LONG return, eax compared
    'vptr_norm': False,
    'extra': {
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    cells = blk_alloc(8)        # nRange, nWeight

    m = Machine(side, pe, addrs[side], 'cdecl', cells, 8,
                [('nRange', cells, 4, 'val'),
                 ('nWeight', cells + 4, 4, 'val')])
    m.uc.mem_write(cells, pack('<ii', inp['n'], inp['w']))

    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['r']}})
    return m


_BASE = dict(n=100, w=0, r=1000)

SETS = {k: dict(_BASE, **v) for k, v in {
    # typical: (100*1000) >> 15 == 3, both clamps inert.
    's1-typical':    dict(n=100, w=0, r=1000),          # -> 3
    # rand flip high: (100*32768) >> 15 == 100 >= nRange -> clamp 99.
    's2-clamp-high': dict(n=100, w=0, r=0x8000),        # -> 99
    # rand flip negative: (100*-1) >> 15 == -1 -> zero clamp.
    's3-clamp-neg':  dict(n=100, w=0, r=-1),            # -> 0
    # weight pushes over the top: 45 + 10 == 55 >= 50 -> clamp 49.
    's4-weight-high': dict(n=50, w=10, r=30000),        # -> 49
    # weight pulls under zero: 3 - 5 == -2 -> 0.
    's5-weight-neg': dict(n=100, w=-5, r=1000),         # -> 0
    # nRange 0: 0 >= 0 -> clamp to -1 -> < 0 -> 0 (double clamp).
    's6-zero-range': dict(n=0, w=0, r=12345),           # -> 0
    # negative nRange: (-5*32768) >> 15 == -5 >= -5 -> clamp -6 -> 0.
    's7-neg-range':  dict(n=-5, w=0, r=0x8000),         # -> 0
    # imul wraps mod 2^32: (0x7FFFFFFF)^2 == 1, >> 15 == 0, -1 -> 0.
    's8-imul-wrap':  dict(n=0x7FFFFFFF, w=-1, r=0x7FFFFFFF),  # -> 0
}.items()}
