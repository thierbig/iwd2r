# Emu case: CVidBitmap::GetPixelValue BYTE-return overload (exe 0x7B30C0).
#
# Clone of c7b3000 (the BYTE& overload) with the value& arg dropped.
# Body shape (exe, listing-verified 0x7B30C0-0x7B3175): thiscall; args
# INT x [esp+0xC], INT y +0x10, BOOLEAN bDemanded +0x14 (after the
# ebx/esi register saves; ret 0xC at 0x7B314D/0x7B316C/0x7B3173).
# Guard ladder, both sides arm-for-arm:
#   1. bitcount gate: `mov ax, word [esi+0xB0]` 0x7B30C6 (m_nBitCount,
#      WORD); ==8 je 0x7B30F2, ==4 je 0x7B30F2, else the assert arm
#      0x7B30D9-EF pushes (0, expr 0x8BAF5C, file 0x8BAC90, __LINE__
#      0x1D10 = 7440) and calls CUtil::UtilAssert 0x780C00 (caller
#      cleans 0x10) -- UNDRIVEN here: every set keeps m_nBitCount in
#      {8,4} (macro-waived callee, cf. Task 117r; ours' UTIL_ASSERT at
#      src/CVidBitmap.cpp:137).
#   2. pRes NULL guard: `mov ecx, [esi+0xA4]` 0x7B30F2, je 0x7B316F ->
#      xor al,al / ret 0xC (returns 0). pRes offset: exe +0xA4, ours
#      layout.our_offsets.
#   3. bitcount re-check 0x7B30FC-0D, jne -> 0x7B316F (0).
#   4. bDemanded (byte [esp+0x14] 0x7B310F): nonzero -> direct arm
#      0x7B3150 pushes (dbl=[esi+0xB6], y, x) and calls CResBitmap::
#      GetPixelValue 0x77F0B0 (ecx=pRes); result parked in bl
#      0x7B3166, returned via `mov al, bl` 0x7B3168.
#   5. else Demand arm: CResBitmap::Demand 0x77EC60 0x7B3117; NULL ->
#      0x7B3168 with bl still 0 (entry `xor bl, bl` 0x7B30C4) = return
#      0 -- NOT the xor-al,al exit, i.e. the exe reaches the same
#      `mov al, bl` tail from both the demand-fail and success paths;
#      ours' `return 0` / `return value` compile to the same
#      observable. Else GetPixelValue(x, y, dbl) with ecx RELOADED
#      from [esi+0xA4] 0x7B3130, bl = al 0x7B3142, then
#      CResBitmap::DecrementDemands 0x77F190 0x7B3144 (= ours'
#      pRes->Release() inlined to the real callee), `mov al, bl`
#      0x7B3149, ret 0xC.
# Ours mirrors all of this at src/CVidBitmap.cpp:126-164 (assert line
# 7440, same guard order, Release after get, 0 returns on fail arms).
#
# Fixture: identical to c7b3000 minus the out-param cell -- the three
# callees are stubbed BOTH sides with per-set rets (GetPixelValue rets
# a distinct byte the u8 return must carry; Demand rets a fake data
# ptr, or 0 for the fail set). Stubs record [ecx, args...] (ECX at
# index 0) -- ecx = fakeres on every hit, identical both sides
# (deterministic allocator). Reach: no memory derefs beyond this
# (0xBA), fakeres, and the arg cells; stubs never touch memory.

import struct
from pathlib import Path

# exe literals (vanilla iwd2.exe, listing-verified this session)
EXE_PRES = 0xA4        # CVidBitmap::pRes (exe offset)
EXE_BITCOUNT = 0xB0    # CVidBitmap::m_nBitCount (WORD, exe offset)
EXE_DBL = 0xB6         # CVidBitmap::m_bDoubleSize (DWORD, exe offset)
EXE_GPV = 0x77F0B0     # CResBitmap::GetPixelValue (3 stack args, pop 0xC)
EXE_DEMAND = 0x77EC60  # CResBitmap::Demand (thiscall, 0 stack args)
EXE_DEC = 0x77F190     # CResBitmap::DecrementDemands (= pRes->Release())

CASE = {
    'name': 'CVidBitmap::GetPixelValue',
    'short': 'CVidBitmap::GetPixelValue',
    'exe': 0x7B30C0,
    'ours': ('map', '?GetPixelValue@CVidBitmap@@QAEEHHE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xBA,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',     # BYTE: al = pixel byte / 0 on fail arms
    'vptr_norm': False,  # vtable never rewritten on this path
    'image': [],
    'extra': {
        'gpv_orig': EXE_GPV,
        'gpv_ours': ('map', '?GetPixelValue@CResBitmap@@QAEEHHH@Z'),
        'demand_orig': EXE_DEMAND,
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'dec_orig': EXE_DEC,
        'dec_ours': ('map', '?DecrementDemands@CResBitmap@@QAEXXZ'),
    },
}

# Every set keeps m_nBitCount in {8, 4}: the UtilAssert arm is un-driven
# (see docstring). dbl = m_bDoubleSize seed; dem = bDemanded arg;
# demand_ok gates the Demand stub's return (0 = fail); pres = 0 seeds a
# NULL pRes.
SETS = {
    '8-demand-ok':    {'bits': 8, 'dbl': 0, 'dem': 0, 'x': 3,  'y': 5,
                       'demand_ok': 1, 'gpv': 0x5A, 'pres': 1},
    '8-demanded':     {'bits': 8, 'dbl': 1, 'dem': 1, 'x': 7,  'y': 2,
                       'demand_ok': 1, 'gpv': 0x3C, 'pres': 1},
    '8-demand-fail':  {'bits': 8, 'dbl': 0, 'dem': 0, 'x': 3,  'y': 5,
                       'demand_ok': 0, 'gpv': 0x5A, 'pres': 1},
    '4-demand-ok':    {'bits': 4, 'dbl': 0, 'dem': 0, 'x': 1,  'y': 9,
                       'demand_ok': 1, 'gpv': 0x7F, 'pres': 1},
    'null-pRes':      {'bits': 8, 'dbl': 0, 'dem': 0, 'x': 3,  'y': 5,
                       'demand_ok': 1, 'gpv': 0x5A, 'pres': 0},
    '4-dbl-demand-ok': {'bits': 4, 'dbl': 1, 'dem': 0, 'x': 2, 'y': 6,
                        'demand_ok': 1, 'gpv': 0x21, 'pres': 1},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    this = blk_alloc(CASE['this_size'])
    fakeres = blk_alloc(0x40)
    x_cell = blk_alloc(4)
    y_cell = blk_alloc(4)
    dem_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('x', x_cell, 4, 'val'),
                 ('y', y_cell, 4, 'val'),
                 ('bDemanded', dem_cell, 4, 'val')])

    if side == 'orig':
        pres_off = EXE_PRES
        bits_off = EXE_BITCOUNT
        dbl_off = EXE_DBL
    else:
        import layout
        offs = layout.our_offsets(pdb, 'CVidBitmap')
        pres_off = offs['pRes'][0]
        bits_off = offs['m_nBitCount'][0]
        dbl_off = offs['m_bDoubleSize'][0]

    pres = fakeres if inp['pres'] else 0
    m.uc.mem_write(this + pres_off, struct.pack('<I', pres))
    m.uc.mem_write(this + bits_off, struct.pack('<H', inp['bits']))
    m.uc.mem_write(this + dbl_off, struct.pack('<I', inp['dbl']))
    m.uc.mem_write(x_cell, struct.pack('<i', inp['x']))
    m.uc.mem_write(y_cell, struct.pack('<i', inp['y']))
    m.uc.mem_write(dem_cell, struct.pack('<I', inp['dem']))

    # CResBitmap::GetPixelValue(x, y, dbl): 3 stack args, callee pops 12
    # (exe ret 0xC, proven at c7b3000). Ret: the byte the u8 return
    # must carry.
    m.add_stub({'name': 'CResBitmap::GetPixelValue', 'kind': 'code',
                'addr': addrs['gpv_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain', 'ret': inp['gpv']})
    # Demand(): thiscall, 0 stack args; fake data ptr or 0 (fail set).
    m.add_stub({'name': 'CResBitmap::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'ret': (fakeres + 0x20) if inp['demand_ok'] else 0})
    # DecrementDemands() = pRes->Release(): record-only, void.
    m.add_stub({'name': 'CResBitmap::DecrementDemands', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    return m
