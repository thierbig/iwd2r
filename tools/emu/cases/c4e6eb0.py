"""emu case 0x4E6EB0 CImmunitiesEffect::OnList(CGameEffect* pEffect).

exe (listing-verified /tmp/task118/0x4E6EB0.txt, 0x4E6EB0..0x4E6F14): walks
the embedded CPtrList from [this+4] (m_pNodeHead), node {pNext@0, pPrev@4,
data@8} with data = CGameEffect*; per node: CGameEffect::Compare (0x48C5B0,
direct thiscall, this = node data, arg = pEffect) -- nonzero -> TRUE;
else if [data+0x11C] (m_compareIdOnly) != 0 and [data+0xC] == [arg+0xC]
(m_effectID) -> TRUE; else if [data+0x120] (m_compareIdAndFlagsOnly) != 0
and [data+0xC] == [arg+0xC] and [data+0x1C] == [arg+0x1C] (m_dwFlags) ->
TRUE; else next node.  Empty list -> FALSE.  eax 0/1, `ret 4`.

ours (src/CImmunities.cpp:38, CImmunitiesEffect : CTypedPtrList<CPtrList,
CGameEffect*>): identical three-arm walk through the compat CList (head@+4,
CNode {pNext@0, pPrev@4, data@8}, mfc_list.h); CGameEffect::Compare is
non-virtual (src/CGameEffect.h:313) so the call is direct, matched by the
map-resolved stub body.

Stubbed on both sides:
- CGameEffect::Compare (exe 0x48C5B0 / ours ?Compare@CGameEffect@@QAEHABV1@@Z):
  the real bodies walk the full CGameEffect record, which is not this row's
  scope; the stub injects the per-set return and compares the call stream
  (this = node data, arg = pEffect) so the arm order and node iteration are
  still verified.  BOOL return, so conv thiscall nargs 1 pop 4.

Planted per side: the 0x10-byte this (vptr 0, m_pNodeHead@+4, m_pNodeTail@+8,
m_nCount@+0xC per the exe CPtrList ctor 0x7fb239 layout confirmed against
compat/mfc_list.h), the CNode chain, a 0x128-byte CGameEffect record per node
and one for the pEffect argument.  Field offsets are per-side by design: the
exe pins 0xC/0x1C/0x11C/0x120 (listing), ours resolves the same four members
LIVE via layout.our_offsets(pdb, 'CGameEffect') -- ours' m_compareIdOnly sits
at 0x118 vs the exe's 0x11C (one-field drift, next member re-aligns at 0x120)
but OnList only ever reads the fields, so planting per side with equal FIELD
VALUES verifies the behavior without touching the shared CGameEffect layout.

Deliberately undriven: nothing writes; the record vptr is never read (Compare
is stubbed and non-virtual on both sides).
"""

import struct
from pathlib import Path

import layout

CASE = {
    'name': 'CImmunitiesEffect::OnList',
    'short': 'CImmunitiesEffect-OnList',
    'exe': 0x4E6EB0,
    'ours': ('map', '?OnList@CImmunitiesEffect@@QAEHPAVCGameEffect@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'cmp': 0x48C5B0,
        'cmp_ours': ('map', '?Compare@CGameEffect@@QAEHABV1@@Z'),
    },
}

# exe CGameEffect field offsets frozen from the listing (0x4E6ED1/0x4E6EDB/
# 0x4E6EE3/0x4E6EF5); ours resolved live in build().
EXE_OFF = {'m_effectID': 0xC, 'm_dwFlags': 0x1C,
           'm_compareIdOnly': 0x11C, 'm_compareIdAndFlagsOnly': 0x120}
FIELDS = ('m_effectID', 'm_dwFlags', 'm_compareIdOnly',
          'm_compareIdAndFlagsOnly')


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    nodes = inp['nodes']
    arg = inp['arg']
    this = blk_alloc(0x10)
    argblk = blk_alloc(0x128)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('pEffect', argblk, 0x128, 'ref')])
    if side == 'orig':
        off = EXE_OFF
    else:
        off = {k: layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                     'CGameEffect')[k][0] for k in FIELDS}

    def plant(blk, rec):
        m.uc.mem_write(blk + off['m_effectID'],
                       struct.pack('<I', rec['id']))
        m.uc.mem_write(blk + off['m_dwFlags'],
                       struct.pack('<I', rec['flags']))
        m.uc.mem_write(blk + off['m_compareIdOnly'],
                       struct.pack('<I', rec.get('idOnly', 0)))
        m.uc.mem_write(blk + off['m_compareIdAndFlagsOnly'],
                       struct.pack('<I', rec.get('idAndFlags', 0)))

    plant(argblk, arg)
    chain = [blk_alloc(0xC) for _ in nodes]
    recs = [blk_alloc(0x128) for _ in nodes]
    for i, (nd, rc) in enumerate(zip(chain, recs)):
        m.uc.mem_write(nd, struct.pack('<III',
                                       chain[i + 1] if i + 1 < len(chain) else 0,
                                       chain[i - 1] if i > 0 else 0, rc))
        plant(rc, nodes[i])
    m.uc.mem_write(this, struct.pack('<IIII', 0, chain[0] if chain else 0,
                                     chain[-1] if chain else 0, len(nodes)))
    m.add_stub({'name': 'CGameEffect::Compare', 'kind': 'code', 'addr': a('cmp'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None], 'default': {'ret': inp['cmp']},
                'inline_ok': True})
    return m


SETS = {
    'empty0': dict(nodes=[], arg=dict(id=0x40, flags=0x800), cmp=0),
    'cmp1': dict(nodes=[dict(id=0x40, flags=0x800)],
                 arg=dict(id=0x40, flags=0x800), cmp=1),
    'idonly': dict(nodes=[dict(id=0x41, flags=0x801, idOnly=1)],
                   arg=dict(id=0x41, flags=0x802), cmp=0),
    'idonlyMis': dict(nodes=[dict(id=0x41, flags=0x801, idOnly=1)],
                      arg=dict(id=0x42, flags=0x801), cmp=0),
    'idflags': dict(nodes=[dict(id=0x43, flags=0x803, idAndFlags=1)],
                    arg=dict(id=0x43, flags=0x803), cmp=0),
    'idflagsMisF': dict(nodes=[dict(id=0x43, flags=0x803, idAndFlags=1)],
                        arg=dict(id=0x43, flags=0x804), cmp=0),
    'none': dict(nodes=[dict(id=0x44, flags=0x804)],
                 arg=dict(id=0x44, flags=0x804), cmp=0),
    'twoNodes': dict(nodes=[dict(id=0x44, flags=0x804),
                            dict(id=0x45, flags=0x805, idOnly=1)],
                     arg=dict(id=0x45, flags=0x805), cmp=0),
}
