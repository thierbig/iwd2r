"""emu case 0x4E7590 CImmunitiesItemTypeEquipList::OnList(DWORD dwType,
STRREF& strError, CGameEffect*& pEffect).

exe (listing-verified /tmp/task118/exe_0x4E7590.txt, 0x4E7590..0x4E75E2):
walks the embedded CPtrList from [this+4] (m_pNodeHead), node {pNext@0,
pPrev@4, data@8} with data = CImmunitiesItemTypeEquip* {m_type@0 DWORD,
m_error@4 STRREF, m_pEffect@8}; per node `cmp [data],arg1` (0x4E75A0);
hit 0x4E75C3: strError = [data+4] (m_error, 0x4E75C3..0x4E75CA), pEffect =
[data+8] virtual CGameEffect::Copy() through vtable slot 1 (0x4E75CF..0x4E75D1
and 0x4E75D8), eax 1, `ret 0xC`; miss (or empty head 0x4E75AA): pEffect = 0
FIRST then strError = -1 (0x4E75B2..0x4E75B8), eax 0, `ret 0xC`.

ours (src/CImmunities.cpp, CImmunitiesItemTypeEquipList : CTypedPtrList
<CPtrList, CImmunitiesItemTypeEquip*>): same-shape clone of row 0x4E7460
(c4e7460.py) with the resref compare replaced by a single dword compare --
no CResRef machinery, no extra unstubbed calls.  The hit path calls
[vtable+4] (slot 1) Copy on both sides.

Stubbed on both sides:
- CGameEffect::Copy (exe = nop pocket 0x4E75E5, padding 0x4E75E2.. before the
  next function; ours = map-resolved ?Copy@CGameEffect@@UAEPAV1@XZ): the
  exe's CGameEffect::Copy is not statically resolvable (no AVCGameEffect@@
  RTTI, vtables reference ILT thunks) -- c431140 dead-code-pocket precedent,
  address-hooked stub, name-matched against ours' map-resolved entry.
  nargs 0 pop 0, per-set default ret injected so the [arg3] store is proven.

Planted per side: the 0x10-byte this (vptr 0, head@+4, tail@+8, count@+0xC
-- exe CPtrList ctor 0x7fb239 == compat/mfc_list.h), the CNode chain, a
0xC-byte CImmunitiesItemTypeEquip record per node, the arg1 type value in a
'val' cell, and the two out-cells (strError, pEffect) pre-filled with
sentinel 0x5A5A5A5A.  Record offsets per-side by design: exe pins 0/4/8
(listing), ours resolves m_type/m_error/m_pEffect LIVE via
layout.our_offsets(pdb, 'CImmunitiesItemTypeEquip').  The pEffect object is
a fake block with a planted vtable whose slot 1 is each side's Copy stub.

Sets: empty miss; single-node mismatch; single-node hit; two nodes with the
second hitting (loop continuation, first node's m_error must not leak).
"""

import struct
from pathlib import Path

import layout

CASE = {
    'name': 'CImmunitiesItemTypeEquipList::OnList',
    'short': 'CImmunitiesItemTypeEquipList-OnList',
    'exe': 0x4E7590,
    'ours': ('map',
             '?OnList@CImmunitiesItemTypeEquipList@@QAEHIAAIAAPAVCGameEffect@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'copy': 0x4E75E5,  # nop pocket after 0x4E75E2 (objdump)
        'copy_ours': ('map', '?Copy@CGameEffect@@UAEPAV1@XZ'),
    },
}

# exe CImmunitiesItemTypeEquip offsets frozen from the listing
# (0x4E75A0/0x4E75C3/0x4E75CC); ours resolved live in build().
EXE_OFF = {'m_type': 0x0, 'm_error': 0x4, 'm_pEffect': 0x8}
FIELDS = ('m_type', 'm_error', 'm_pEffect')
SENTINEL = 0x5A5A5A5A


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    nodes = inp['nodes']
    this = blk_alloc(0x10)
    typecell = blk_alloc(4)        # arg1: DWORD dwType (value)
    strcell = blk_alloc(4)         # arg2: STRREF& out-cell
    objcell = blk_alloc(4)         # arg3: CGameEffect*& out-cell
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('dwType', typecell, 4, 'val'),
                 ('strError', strcell, 4, 'ref'),
                 ('pEffect', objcell, 4, 'ref')])
    if side == 'orig':
        off = EXE_OFF
    else:
        off = {k: layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                     'CImmunitiesItemTypeEquip')[k][0]
               for k in FIELDS}

    m.uc.mem_write(typecell, struct.pack('<I', inp['type']))
    m.uc.mem_write(strcell, struct.pack('<I', SENTINEL))
    m.uc.mem_write(objcell, struct.pack('<I', SENTINEL))

    # fake CGameEffect object + vtable (slot 1 = Copy) for the hit path
    vt = blk_alloc(0x10)
    obj = blk_alloc(0x10)
    m.uc.mem_write(vt + 4, struct.pack('<I', a('copy')))
    m.uc.mem_write(obj, struct.pack('<I', vt))

    chain = [blk_alloc(0xC) for _ in nodes]
    recs = [blk_alloc(0xC) for _ in nodes]
    for i, (nd, rc) in enumerate(zip(chain, recs)):
        m.uc.mem_write(nd, struct.pack('<III',
                                       chain[i + 1] if i + 1 < len(chain) else 0,
                                       chain[i - 1] if i > 0 else 0, rc))
        m.uc.mem_write(rc + off['m_type'], struct.pack('<I', nodes[i]['type']))
        m.uc.mem_write(rc + off['m_error'], struct.pack('<I', nodes[i]['err']))
        m.uc.mem_write(rc + off['m_pEffect'], struct.pack('<I', obj))
    m.uc.mem_write(this, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                     chain[-1] if chain else 0, len(nodes)))
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code', 'addr': a('copy'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp['copy']}, 'inline_ok': True})
    return m


SETS = {
    'empty0': dict(nodes=[], type=0x2B, copy=0xEE10000),
    'miss1': dict(nodes=[dict(type=0x2C, err=0x2B001)],
                  type=0x2D, copy=0xEE10001),
    'hit1': dict(nodes=[dict(type=0x2C, err=0x2B002)],
                 type=0x2C, copy=0xEE10002),
    'hit2': dict(nodes=[dict(type=0x2C, err=0x2B003),
                        dict(type=0x2E, err=0x2B004)],
                 type=0x2E, copy=0xEE10003),
}
