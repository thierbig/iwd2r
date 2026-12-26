"""0x7BEEA0 CVidPalette::CVidPalette(nType).

Zero-fill then the REAL SetType.  exe decode (annotate.py,
0x7BEEA0-0x7BEEDF): [+0xC]=0 (0x7BEEAB), byte [+0x16]=0 (0x7BEEAE),
[+0x18]=0 (0x7BEEB1), [+8]=0 (0x7BEEB4), call 0x7BEF30 SetType with
the pushed nType (0x7BEEB7); then [+0x10]=0xFFFFFF rgbGlobalTint
(0x7BEEC1), [+4]=0 m_nAUCounterBase (0x7BEEC8), [+0]=0 m_nAUCounter
(0x7BEECB), 7-byte m_rangeColors zeroed at +0x1C as dword/word/byte
(0x7BEECD/0x7BEED2/0x7BEED7), eax=esi return (0x7BEECF/0x7BEEDA
ret 4).

Ours (src/CVidPalette.cpp:533) matches field-for-field in the same
order; the one structural difference is the rangeColors zeroing: the
exe inlines the three stores, ours' memset compiles to a CRT memset
import -- single-side inline_ok stub, invisible to the verdict (the
written bytes still land in the write lane).

Fixture = the SetType case (c7bef30) verbatim: operator_new `bump_new`
both sides, operator delete inline_ok no-action both sides (never
fires here -- the ctor zeroes [+8] before SetType), fake vtable at
[vm+0] pointing at each side's REAL GetTransparentColor, g_pChitin
cell -> chitin -> [+0x3C4] -> eng -> [+4] -> vm.  this is
garbage-seeded 0x99 across all 0x24 bytes: every field SetType touches
is overwritten first.
"""

import struct

CASE = {
    'name': 'CVidPalette::CVidPalette',
    'short': 'Ctor: zero-fill + real SetType + rangeColors clear',
    'exe': 0x7BEEA0,
    'ours': ('map', '??0CVidPalette@@QAE@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidPalette',
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'gt': 0x799E50,
        'gt_ours': ('map', '?GetTransparentColor@CVidMode@@UAEIXZ'),
        'st': 0x7BEF30,
        'st_ours': ('map', '?SetType@CVidPalette@@QAEXG@Z'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # memset exists only in OURS' import table (the exe's CRT is
        # statically linked and inlines it) -- ours-side stub only
        'ms_ours': ('import', 'memset'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x1000)
    eng = blk_alloc(0x40)
    vm = blk_alloc(0x100)
    fvt = blk_alloc(0xE0)
    this = blk_alloc(0x24)
    nt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('nType', nt, 4, 'val')])
    m.set_arg('nType', 0, struct.pack('<I', inp['nType']))
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('dl'),
                'conv': 'cdecl',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'inline_ok': True})
    if side != 'orig':                 # exe inlines its memsets (static CRT)
        m.add_stub({'name': 'memset', 'kind': 'iat', 'addr': a('ms'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    m.uc.mem_write(this, b'\x99' * 0x24)
    m.uc.mem_write(chitin, b'\x99' * 0x1000)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', eng))
    m.uc.mem_write(eng, b'\x77' * 0x40)
    m.uc.mem_write(eng + 4, struct.pack('<I', vm))
    m.uc.mem_write(vm, b'\x66' * 0x100)
    m.uc.mem_write(vm, struct.pack('<I', fvt))
    m.uc.mem_write(fvt, b'\x44' * 0xE0)
    m.uc.mem_write(fvt + 0xDC, struct.pack('<I', a('gt')))
    return m


SETS = {
    # TYPE_RESOURCE: SetType sets [+8]=0 / [+0xC]=-1 over the ctor zeros
    'type-0': dict(nType=0),
    # TYPE_RANGE: SetType allocates the 0x400 block + transcolor entry 0
    'type-1': dict(nType=1),
}
