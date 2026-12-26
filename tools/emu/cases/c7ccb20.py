# Emu case: CVidBitmap::BltBmp8To24 (exe 0x7CCB20).
#
# Body shape (exe, listing-verified 0x7CCB20-0x7CCBED): thiscall; args
# pSurface [ebp+8], lPitch +0xC, pData +0x10, &bmpSize +0x14, nDataJump
# +0x18, dwFlags +0x1C (ret 0x18 at 0x7CCBEA). eax=1 return at 0x7CCBE1.
#
# Palette plumbing (all four callees stubbed both sides; the call stream
# carries the semantics): `mov dx, word [0x85e848]` 0x7CCB27 builds the
# TYPE arg -- only the LOW word is defined (CVidPalette::TYPE_RESOURCE ==
# 0 in ours, byte-verified 0 in both images per the 7B2C40 waiver); the
# upper word of edx is caller-inherited garbage, so SetPalette's arg3 is
# compared at USHORT width (arg_masks). Pushes accumulate right-to-left
# (type 0x7CCB41, count 0x7CCB50, table 0x7CCB56) while GetColorCount
# 0x77ECC0 and GetColorTable 0x77ECE0 pop nothing (bare rets 0x77ECD3 /
# callee), then CVidPalette::SetPalette 0x7BF390 pops all 12 (ret 0xc at
# 0x7BF3A7) = ours' SetPalette(RGBQUAD*, int, USHORT). Realize 0x7BF150
# takes 5 stack args (pushes 0x7CCB64-0x7CCB72 reversed: table, 0x18,
# dwFlags | 0x800000 0x7CCB69, this+0x28 = &m_paletteAffects 0x7CCB61,
# 0xff 0x7CCB64) = ours' Realize(DWORD*, INT, DWORD, CVIDIMG_PALETTEAFFECT*,
# DWORD) at src/CVidBitmap.cpp:688. Realize arg1 is the per-image global
# realization table (exe literal 0x9064F8 at 0x7CCB72; ours'
# CVidImage::rgbTempPal map-resolved) -- per-image addresses, compared
# masked-to-zero (the c7b2c40 GetResObject treatment).
#
# Pixel loop (both sides run it for real against the fixture-seeded
# table): inner do-while runs cx-1 pixels, each storing the whole table
# dword at 3-byte steps (0x7CCBB2 mov [edi],edx + lea edi,[edi+3] -- the
# dword's 4th byte lands on the NEXT pixel's slot and is overwritten by
# the next store); row tail 0x7CCBBC-C8 writes exactly 3 bytes (word +
# shr dl byte) leaving the seed byte at +3 intact -- ours'
# PutBmpPixel24(value, bLast) writes byte 3 only when !bLast
# (src/CVidBitmap.cpp:672), same split. Rows go UP: dest net -lPitch per
# row (0x7CCBCE sub edi,[ebp+0xC] with [ebp+0xC] = lPitch + 3*cx built
# at 0x7CCB7E-0x7CCB90; the inner loop already stepped +3*cx), src += cx
# + nDataJump (0x7CCBD1). Both loops are DO-WHILE (dec/jne 0x7CCBB7 /
# 0x7CCBD7) -- cx<=1 or cy=0 runs 2^32 iterations (un-drivable; ours
# pre-checks, documented in the source NOTE at src/CVidBitmap.cpp:690) --
# every set keeps cx>=2 AND cy>=1.
#
# Fixture: the global table is SEEDED per side (256 RGBQUADs, distinct
# B/G/R bytes + 0xAB high byte so the dword-spill vs tail-skip of the 4th
# byte is pinned); the surface is pre-seeded nonzero so a wrongly written
# (or skipped) row-last byte 3 shows; data bytes hit table index extremes
# 0x00 and 0xFF. Reach: dest walks up from sbuf+0x400, max span
# (cy-1)*pitch + 3*cx <= 0x50 on every set; src reads cy*(cx+jump) <= 14
# -- both inside the seeded blocks on both lanes.
#
# pRes: this->pRes (exe +0xA4, ours' layout.our_offsets) feeds the stubs'
# ecx on both sides -- seeded with the same fake-CResBitmap pointer.
# Ours-side offsets are read live via layout (never pinned); exe side
# uses frozen listing literals.

import struct
from pathlib import Path

# exe literals (vanilla iwd2.exe, listing-verified this session)
EXE_TABLE = 0x9064F8      # global realization table (Realize arg1 + loop)
EXE_GETCOUNT = 0x77ECC0   # CResBitmap::GetColorCount (bare ret, 0 args)
EXE_GETTABLE = 0x77ECE0   # CResBitmap::GetColorTable (0 stack args)
EXE_SETPAL = 0x7BF390     # CVidPalette::SetPalette (ret 0xc at 0x7BF3A7)
EXE_REALIZE = 0x7BF150    # CVidPalette::Realize (5 stack args)
EXE_TYPE_STATIC = 0x85E848  # word static folded into the TYPE arg
EXE_PRES = 0xA4           # CVidBitmap::pRes (exe offset)

CASE = {
    'name': 'CVidBitmap::BltBmp8To24',
    'short': 'CVidBitmap::BltBmp8To24',
    'exe': 0x7CCB20,
    'ours': ('map', '?BltBmp8To24@CVidBitmap@@QAEHPAEH0ABVCSize@@HI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xBA,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',         # eax = 1 both lanes (exe 0x7CCBE1)
    'vptr_norm': False,       # `this` members never written on this path
    'image': [],
    'extra': {
        'pal_orig': EXE_TABLE,
        'pal_ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
        'gc_orig': EXE_GETCOUNT,
        'gc_ours': ('map', '?GetColorCount@CResBitmap@@QAEHXZ'),
        'gt_orig': EXE_GETTABLE,
        'gt_ours': ('map', '?GetColorTable@CResBitmap@@QAEPAURGBQUAD@@XZ'),
        'sp_orig': EXE_SETPAL,
        'sp_ours': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'rl_orig': EXE_REALIZE,
        'rl_ours': ('map',
                    '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    },
}

# exe do-while loops: cx>=2 AND cy>=1 on every set (see docstring).
SETS = {
    'w2x1':         {'cx': 2, 'cy': 1, 'pitch': 8,  'jump': 0, 'flags': 0},
    'w3x2':         {'cx': 3, 'cy': 2, 'pitch': 12, 'jump': 0, 'flags': 0},
    'w4x2-jump':    {'cx': 4, 'cy': 2, 'pitch': 16, 'jump': 3, 'flags': 0},
    'w2x3-pitch8':  {'cx': 2, 'cy': 3, 'pitch': 8,  'jump': 0, 'flags': 0},
    'w5x2-flags':   {'cx': 5, 'cy': 2, 'pitch': 16, 'jump': 1, 'flags': 1},
    'w2x2-pitch18': {'cx': 2, 'cy': 2, 'pitch': 18, 'jump': 0, 'flags': 0},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    this = blk_alloc(CASE['this_size'])
    fakeres = blk_alloc(0x40)
    sbuf = blk_alloc(0x800)   # surface span
    dbuf = blk_alloc(0x400)   # source bytes (cx + jump per row)
    surf_cell = blk_alloc(4)
    pitch_cell = blk_alloc(4)
    data_cell = blk_alloc(4)
    sz = blk_alloc(8)         # const CSize& bmpSize
    jump_cell = blk_alloc(4)
    flags_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('surface', surf_cell, 4, 'val'),
                 ('pitch', pitch_cell, 4, 'val'),
                 ('data', data_cell, 4, 'val'),
                 ('size', sz, 8, 'ref'),
                 ('jump', jump_cell, 4, 'val'),
                 ('flags', flags_cell, 4, 'val')])

    if side == 'orig':
        pres_off = EXE_PRES
    else:
        import layout
        pres_off = layout.our_offsets(pdb, 'CVidBitmap')['pRes'][0]
    m.uc.mem_write(this + pres_off, struct.pack('<I', fakeres))

    m.uc.mem_write(surf_cell, struct.pack('<I', sbuf + 0x400))
    m.uc.mem_write(data_cell, struct.pack('<I', dbuf))
    m.uc.mem_write(sz, struct.pack('<ii', inp['cx'], inp['cy']))
    m.uc.mem_write(pitch_cell, struct.pack('<i', inp['pitch']))
    m.uc.mem_write(jump_cell, struct.pack('<i', inp['jump']))
    m.uc.mem_write(flags_cell, struct.pack('<I', inp['flags']))

    # global realization table: 256 distinct entries, high byte 0xAB so
    # the inner loop's dword-spill of byte 3 is distinguishable from the
    # row tail's leave-it-seeded
    pal = bytearray()
    for i in range(256):
        v = ((0xAB << 24) | (((i * 7 + 1) & 0xFF) << 16)
             | (((i * 13 + 2) & 0xFF) << 8) | ((i * 29 + 3) & 0xFF))
        pal += struct.pack('<I', v)
    m.uc.mem_write(addrs['pal_' + side], bytes(pal))

    # deterministic source bytes + table index extremes 0x00 / 0xFF
    data = bytearray((i * 37 + 11) & 0xFF for i in range(0x400))
    data[0] = 0x00
    data[1] = 0xFF
    m.uc.mem_write(dbuf, bytes(data))
    # nonzero surface preseed: a wrongly written (or skipped) row-last
    # byte 3 shows on both lanes identically
    m.uc.mem_write(sbuf, bytes((i * 13 + 5) & 0xFF for i in range(0x800)))

    # GetColorCount: record + ret 256 (the exe's non-error path returns
    # 0x100 at 0x77ECCE); the value flows into SetPalette's count arg.
    m.add_stub({'name': 'CResBitmap::GetColorCount', 'kind': 'code',
                'addr': addrs['gc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0x100})
    # GetColorTable: record-only; returns a stable fake-table pointer
    # (only consumed as SetPalette arg1, same both sides).
    m.add_stub({'name': 'CResBitmap::GetColorTable', 'kind': 'code',
                'addr': addrs['gt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'ret': fakeres + 0x10})
    # SetPalette: 3 stack args (exe ret 0xc at 0x7BF3A7). Arg3 (TYPE) is
    # built by `mov dx, word [0x85e848]` 0x7CCB27 -- low word only is
    # defined; compare at USHORT width (7B2C40 SetType treatment).
    m.add_stub({'name': 'CVidPalette::SetPalette', 'kind': 'code',
                'addr': addrs['sp_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, None, None, 0xffff]})
    # Realize: 5 stack args (pushes 0x7CCB64-0x7CCB72). Recorded args
    # carry ECX at index 0, so arg1 (the per-image global table: exe
    # 0x9064F8 literal at 0x7CCB72 / ours' map-resolved rgbTempPal) is
    # index 1 -- masked to zero (c7b2c40 GetResObject treatment for
    # per-image static addresses).
    m.add_stub({'name': 'CVidPalette::Realize', 'kind': 'code',
                'addr': addrs['rl_' + side], 'conv': 'thiscall',
                'nargs': 5, 'pop': 20, 'action': 'plain', 'ret': 0,
                'arg_masks': [None, 0, None, None, None, None]})
    return m
