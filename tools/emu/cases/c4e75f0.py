"""emu case 0x4E75F0 CImmunitiesItemTypeEquipList::operator=(const
CImmunitiesItemTypeEquipList&).

exe (listing /tmp/task202/4E7420.txt, 0x4E75F0..0x4E764D): no EH frame,
arg `other` at [esp+4], walks the source CPtrList from [other+4]
(m_pNodeHead), node {pNext@0, pPrev@4, data@8} with data =
CImmunitiesItemTypeEquip* {m_type@0, m_error@4, m_pEffect@8}.  Per node
(0x4E7601..0x4E763E): `push 0xC; call 0x7FC95B` (operator new, caller
cleans `add esp,4` @0x4E7611), NULL-guard `cmp eax,esi; je 0x4E761F`;
0x4E7618: inlined CImmunitiesItemTypeEquip ctor `mov [eax],esi; mov
[eax+8],esi` (m_type = 0, m_pEffect = 0, esi = 0; m_error untouched);
`mov ecx,[ebx+4]; mov [esi+4],ecx` (m_error copy 0x4E761F); `mov
ecx,[ebx+8]; mov edx,[ecx]; call [edx+4]` (virtual CGameEffect::Copy,
vtable slot 1, 0x4E7625..0x4E762A) -> `mov [esi+8],eax`; `mov eax,[ebx];
push esi; mov ecx,ebp; mov [esi],eax; call 0x7FBE4E` (m_type copy +
CPtrList::AddTail).  Loop 0x4E763C; `mov eax,ebp; ret 4` (returns this).

ours (src/CImmunities.cpp:456): same walk via GetHeadPosition/GetNext
(c4e7590 precedent: ours inlines the typed-list iteration), `new
CImmunitiesItemTypeEquip` -> operator new + the out-of-line ctor
??0CImmunitiesItemTypeEquip@@QAE@XZ (m_type = 0; m_pEffect = NULL),
m_error store, m_pEffect->Copy(), m_type store, AddTail.  Both FIXMEs
(missing ClearAll, unconditional Copy) match the exe.

Stubbed on both sides (fixture doctrine c403fb0): operator new (__cdecl
pop 0, rets [nb1, nb2]); CPtrList::AddTail (thiscall pop 4);
CGameEffect::Copy (exe = nop pocket 0x4E75EB in the 0x4E75E2.. padding
after OnList, ours = map-resolved ?Copy@CGameEffect@@UAEPAV1@XZ --
c431140/c4e7590 pocket precedent) with per-set default ret so the
[esi+8] store is proven.  Construction is a SHAPE asymmetry (exe
inlines the record ctor, ours calls it): ours-only inline_ok stub, no
writes -- blocks are pre-zeroed, matching the exe's inlined zero stores
(Task 192 doctrine).

Planted per side: the 0x10-byte this (vptr 0, head@+4, tail@+8,
count@+0xC -- exe CPtrList ctor 0x7fb239 == compat/mfc_list.h), the
source chain (0..2 nodes), one 0xC-byte record per source node with
distinctive m_type/m_error and the shared fake CGameEffect object
(vtable slot 1 = each side's Copy stub).  Heap addresses land at
identical pool offsets both sides, so AddTail's pushed pointer and the
returned `this` compare too ('returns': 'u32').

Sets: two-node plain; empty source; two-node extreme/negative values.
"""

import struct
from pathlib import Path

import layout

CASE = {
    'name': 'CImmunitiesItemTypeEquipList::operator=',
    'short': 'CImmunitiesItemTypeEquipList-op=',
    'exe': 0x4E75F0,
    'ours': ('map', '??4CImmunitiesItemTypeEquipList@@QAEAAV0@ABV0@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'new_orig': 0x7FC95B,    # exe operator new import thunk
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addtail_orig': 0x7FBE4E,  # exe MFC import CPtrList::AddTail(void*)
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'copy': 0x4E75EB,        # nop pocket 0x4E75EB..0x4E75EF
        'copy_ours': ('map', '?Copy@CGameEffect@@UAEPAV1@XZ'),
        'objctor_ours': ('map', '??0CImmunitiesItemTypeEquip@@QAE@XZ'),
    },
}

# exe CImmunitiesItemTypeEquip offsets frozen from the listing
# (0x4E761F m_error, 0x4E7625 m_pEffect, 0x4E7630 m_type); ours resolved
# live in build().
EXE_OFF = {'m_type': 0x0, 'm_error': 0x4, 'm_pEffect': 0x8}
FIELDS = ('m_type', 'm_error', 'm_pEffect')
REC_SIZE = 0xC


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    nb1 = blk_alloc(REC_SIZE)          # operator::new rets[0]
    nb2 = blk_alloc(REC_SIZE)          # operator::new rets[1]
    src = blk_alloc(0x10)              # arg: const CImmunitiesItemTypeEquipList&
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    r1 = blk_alloc(REC_SIZE)
    r2 = blk_alloc(REC_SIZE)
    vt = blk_alloc(0x10)
    obj = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('other', src, 0x10, 'ref')])

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    if side == 'orig':
        off = EXE_OFF
    else:
        off = {k: layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                     'CImmunitiesItemTypeEquip')[k][0]
               for k in FIELDS}

    m.uc.mem_write(vt + 4, struct.pack('<I', a('copy')))
    m.uc.mem_write(obj, struct.pack('<I', vt))

    nodes = [(n1, r1, inp['t1'], inp['e1']),
             (n2, r2, inp['t2'], inp['e2'])][:inp['n']]
    for i, (node, rec, typ, err) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, rec))
        m.uc.mem_write(rec + off['m_type'], struct.pack('<I', typ & 0xFFFFFFFF))
        m.uc.mem_write(rec + off['m_error'],
                       struct.pack('<I', err & 0xFFFFFFFF))
        m.uc.mem_write(rec + off['m_pEffect'], struct.pack('<I', obj))
    head = nodes[0][0] if nodes else 0
    m.uc.mem_write(src, struct.pack('<II', 0, head))

    which = 'orig' if side == 'orig' else 'ours'
    m.add_stub({'name': 'operator::new',
                'addr': addrs['new_' + which], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'rets': [nb1, nb2]})
    m.add_stub({'name': 'CPtrList::AddTail',
                'addr': addrs['addtail_' + which], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameEffect::Copy',
                'addr': a('copy'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['copy']}})
    if side != 'orig':
        # exe inlines the record ctor (zero stores); ours calls it
        # out-of-line.  inline_ok drops it; pool blocks pre-zeroed.
        # ours' compiled op= takes the ctor's RETURN as the object pointer,
        # so the stub hands back the new blocks in lockstep with new.
        m.add_stub({'name': 'CImmunitiesItemTypeEquip::ctor',
                    'addr': addrs['objctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [nb1, nb2],
                    'inline_ok': True})
    return m


SETS = {
    'plain2': dict(n=2, t1=0x2B, t2=0x2C, e1=0x2B001, e2=0x2B002,
                   copy=0xEE30001),
    'empty0': dict(n=0, t1=0, t2=0, e1=0, e2=0, copy=0xEE30002),
    'extreme': dict(n=2, t1=0xFFFFFFFF, t2=0x7FFFFFFF, e1=-1, e2=0x7FFFFFFF,
                    copy=0xEE30003),
}
