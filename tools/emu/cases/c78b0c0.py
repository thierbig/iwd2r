"""Differential emu case: CDimmKeyTable::BuildNewTable (exe 0x78B0C0).

thiscall ret 4, arg0 = nLength. Shape per the exe listing
(0x78b0c0-0x78b186): stores m_nNewEntries = nLength, FALSE when
nLength <= 0 (signed jg @0x78b12e); otherwise _malloc(0x7e9772) of
nLength*0x18 (`lea eax,[eax+eax*2]; shl eax,3` @0x78b136-0x78b13a),
NULL -> m_nNewEntries = 0 + FALSE; per-entry init loop: inlined
CResRef op= from the "" literal 0x8c5cf8 (lowercase->uppercase copy
that breaks at the NUL, net two dword zero stores @entry+0/+4),
pRes=NULL, nID=-1, field_10=0, nResType=0xFFFF, bUpdated=FALSE;
returns TRUE in eax.

The allocation is stubbed on both sides with the same bump_new
action: exe _malloc 0x7e9772, ours operator new[] ??_U@YAPAXI@Z
(0x00b9cda7 in the build map) — MSVC routes `new CDimmKeyTableEntry[n]`
through the CRT operator new[] (no cookie: the entry struct has no
dtor).  Same-size request (nLength*0x18) both sides, so the bump
addresses line up and the per-entry write streams compare byte for
byte.
"""

import struct

CASE = {
    'name': 'CDimmKeyTable::BuildNewTable',
    'short': 'KeyTable::BuildNewTable',
    'exe': 0x78B0C0,
    'ours': 'CDimmKeyTable::BuildNewTable',
    'convention': 'thiscall',
    'this_class': 'CDimmKeyTable',
    'this_size': 0x24,
    'members': ('m_nNewEntries', 'm_pNewEntries'),
    'field_mapped': False,
    'extra': {
        'nw': 0x7E9772,
        'nw_ours': ('map', '??_U@YAPAXI@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    this = blk_alloc(0x24)
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [('nLength', a1, 4, 'val')])
    m.set_arg('nLength', 0, struct.pack('<i', inp['n']))
    stub = {
        'name': 'alloc',
        'kind': 'code',
        'addr': a('nw'),
        'conv': 'cdecl',
        'nargs': 1,
        'pop': 0,
        'arg_masks': [None],
        'action': 'bump_new',
    }
    if inp['oom']:
        stub['default'] = {'ret': 0}
    m.add_stub(stub)
    return m


SETS = {
    # nLength <= 0 arms: store + early FALSE, no allocation.
    'zero': {'n': 0, 'oom': False},
    'neg': {'n': -1, 'oom': False},
    # Single entry: full init loop once.
    'one': {'n': 1, 'oom': False},
    # 300 entries: the standalone count ExtendTable never uses (it
    # always asks nEntries+128); exercises a multi-hundred-entry loop.
    'many': {'n': 300, 'oom': False},
    # Allocation failure: m_nNewEntries reset to 0, FALSE.
    'oom': {'n': 8, 'oom': True},
}
