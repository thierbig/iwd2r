# Emu case: CVidBitmap::GetPixelValue BYTE& overload (exe 0x7B3000).
#
# Body shape (exe, listing-verified 0x7B3000-0x7B30BF): thiscall; args
# BYTE& value [esp+8], INT x +0xC, INT y +0x10, BOOLEAN bDemanded +0x14
# (ret 0x10 at 0x7B30BF). Guard ladder, both sides arm-for-arm:
#   1. bitcount gate: `mov ax, word [esi+0xB0]` 0x7B3003 (m_nBitCount,
#      WORD); ==8 je 0x7B302F, ==4 je 0x7B302F, else the assert arm
#      0x7B3016-2C pushes (0, expr 0x8BAF5C, file 0x8BAC90, __LINE__
#      0x1CE8=7400) and calls CUtil::UtilAssert 0x780C00 (caller cleans
#      0x10) -- UNDRIVEN here: every set keeps m_nBitCount in {8,4}
#      (UtilAssert is the macro-waived callee, cf. Task 117r; ours'
#      UTIL_ASSERT at src/CVidBitmap.cpp:115).
#   2. pRes NULL guard: `mov ecx, [esi+0xA4]` 0x7B302F, je 0x7B30B8 ->
#      xor eax,eax / pop esi / ret 0x10 (FALSE). pRes offset: exe +0xA4,
#      ours layout.our_offsets.
#   3. bitcount re-check 0x7B3039-4A, jne -> FALSE.
#   4. bDemanded (byte [esp+0x14] 0x7B304C): nonzero -> direct arm
#      0x7B3093 pushes (dbl=[esi+0xB6], y, x) and calls CResBitmap::
#      GetPixelValue 0x77F0B0 (ecx=pRes), then `mov ecx,[esp+8]; mov
#      [ecx],al` 0x7B30A9 writes the out-param BYTE (callee pops its 3
#      stack args), eax=1.
#   5. else Demand arm: CResBitmap::Demand 0x77EC60 (thiscall, 0 stack
#      args) 0x7B3054; NULL -> FALSE; else GetPixelValue(x, y, dbl) with
#      ecx RELOADED from [esi+0xA4] 0x7B306C, `mov [ecx],al` 0x7B3076,
#      then CResBitmap::DecrementDemands 0x77F190 0x7B3085 (= ours'
#      pRes->Release() inlined to the real callee), eax=1.
# m_bDoubleSize: exe reads the full DWORD [esi+0xB6] and pushes it as
# GetPixelValue arg3 (ours: BOOL, same 4-byte ABI). Ours mirrors all of
# this at src/CVidBitmap.cpp:105-123 (assert line 7400, same guard
# order, Release after get).
#
# Fixture: value is a 1-byte 'ref' cell poisoned 0x99 -- the demand-fail
# set proves no write lands (cell stays 0x99) while the success sets
# show the stubbed GetPixelValue return byte. The three callees are
# stubbed BOTH sides (the case verifies CVidBitmap's own ladder:
# Demand/GetPixelValue/DecrementDemands sequencing + out-param write +
# returns), with per-set rets: GetPixelValue rets a distinct byte,
# Demand rets a fake data ptr (or 0 for the fail set). Stubs record
# [ecx, args...] (ECX at index 0) -- ecx = fakeres on every hit,
# identical both sides (deterministic allocator).
#
# Reach: no memory derefs beyond this (0xBA), fakeres, and the arg
# cells; stubs never touch memory.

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
    'exe': 0x7B3000,
    'ours': ('map', '?GetPixelValue@CVidBitmap@@QAEHAAEHHE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xBA,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',    # BOOL: eax = 1 success / 0 fail (0x7B30AE/0x7B30BC)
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
    vcell = blk_alloc(1)      # BYTE& value (poisoned; compared post-run)
    x_cell = blk_alloc(4)
    y_cell = blk_alloc(4)
    dem_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('value', vcell, 1, 'ref'),
                 ('x', x_cell, 4, 'val'),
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
    # poison the out-param: success sets must show the stubbed byte, the
    # demand-fail / null-pRes sets must leave it untouched
    m.uc.mem_write(vcell, struct.pack('<B', 0x99))

    # CResBitmap::GetPixelValue(x, y, dbl): 3 stack args, callee pops 12
    # (exe ret 0xC proven by `mov ecx,[esp+8]` 0x7B30A9 landing on value).
    # Ret: the pixel byte the out-param must receive.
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
