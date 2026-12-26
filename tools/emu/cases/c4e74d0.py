"""emu case 0x4E74D0 CImmunitiesItemEquipList::operator=(const
CImmunitiesItemEquipList&).

exe (listing /tmp/task202/4E7420.txt, 0x4E74D0..0x4E758D): EH frame
(fs-only, 0x4E74D0..0x4E74E2, handler 0x8162fb), arg `other` at
[esp+0x10], walks the source CPtrList from [other+4] (m_pNodeHead),
node {pNext@0, pPrev@4, data@8} with data = CImmunitiesItemEquip*
{m_res CResRef@0 (8 bytes), m_error STRREF@8, m_pEffect@0xC}.
Per node (0x4E74FD..0x4E7562): `push 0x10; call 0x7FC95B` (operator new,
caller cleans `add esp,4` @0x4E750D), NULL-guard `test esi,esi; je
0x4E7530` (the guard path falls into stores at [0x8]/[0xC] -- both
images fault identically on a NULL new; only successful news planted);
0x4E7520: `mov ecx,esi; call 0x78A960` (CResRef default ctor zeroing
dst m_res, inlined rest of the CImmunitiesItemEquip ctor as
`mov [esi+0xC],0` @0x4E7527); `mov ecx,[ebx+8]; mov [esi+8],ecx`
(m_error copy 0x4E7532); `mov ecx,[ebx+0xC]; mov edx,[ecx]; call
[edx+4]` (virtual CGameEffect::Copy, vtable slot 1, 0x4E753B..0x4E7545)
-> `mov [esi+0xC],eax` (m_pEffect); `push ebx; lea eax,[esp+0x14]; push
eax; mov ecx,esi; call 0x78AC30` (CResRef::operator= -- VC6 RETURNS BY
VALUE, hidden sret arg1 + this=dst, `ret 8`; copies {src+0,src+4} into
dst AND the discarded stack temp; 0x4E754B..0x4E7553); `push esi; mov
ecx,ebp; call 0x7FBE4E` (CPtrList::AddTail).  Loop 0x4E7560; `mov
eax,ebp; ret 4` (returns this).

ours (src/CImmunities.cpp:384): same walk via GetHeadPosition/GetNext
(c4e7590 precedent: ours inlines the typed-list iteration to raw node
walking), `new CImmunitiesItemEquip` -> operator new + the real
out-of-line ctor ??0CImmunitiesItemEquip@@QAE@XZ (m_pEffect = NULL;
implicit CResRef member ctor), m_error store, m_pEffect->Copy(),
`pCopy->m_res = pEntry->m_res` -> ??4CResRef@@QAE?AV0@ABV0@@Z (ours
ALSO has the by-value sret shape -- map 0x6f2980), AddTail.  Both
FIXMEs (missing ClearAll, unconditional Copy) match the exe: the exe
walks without clearing either and Copy is called unconditionally on
both sides.

Stubbed on both sides (fixture doctrine c403fb0): operator new
(__cdecl pop 0, rets [nb1, nb2]); CPtrList::AddTail (thiscall pop 4);
CGameEffect::Copy (exe = nop pocket 0x4E745A after GetBonus, ours =
map-resolved ?Copy@CGameEffect@@UAEPAV1@XZ -- exe Copy not statically
resolvable, c431140/c4e7590 pocket precedent) with per-set default ret
so the [esi+0xC] store is proven.  Construction calls are SHAPE
asymmetries (exe calls CResRef's ctor directly, ours calls the
out-of-line CImmunitiesItemEquip ctor): inline_ok stubs on both sides
with no writes -- blocks come from the pre-zeroed pool, so the exe's
zero-init and ours' ctor stores are only zapped events (Task 192
inline_ok doctrine).  CResRef::operator= runs NATIVE on both sides
(trivial 8-byte copy, no calls) so the m_res copy is proven for real:
distinctive m_res content is planted per source record.

Planted per side: the 0x10-byte this (vptr 0, head@+4, tail@+8,
count@+0xC -- exe CPtrList ctor 0x7fb239 == compat/mfc_list.h), the
source chain (0..2 nodes), one record per source node with distinctive
m_res {lo,hi}, m_error, and the shared fake CGameEffect object (vtable
slot 1 = each side's Copy stub).  Heap addresses land at identical pool
offsets both sides (same alloc order), so AddTail's pushed pointer and
the returned `this` compare too ('returns': 'u32').

Sets: two-node plain; empty source; two-node extreme m_error / negative
m_res hi-dword.
"""

import struct
from pathlib import Path

import layout

CASE = {
    'name': 'CImmunitiesItemEquipList::operator=',
    'short': 'CImmunitiesItemEquipList-op=',
    'exe': 0x4E74D0,
    'ours': ('map', '??4CImmunitiesItemEquipList@@QAEAAV0@ABV0@@Z'),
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
        'copy': 0x4E745A,        # nop pocket 0x4E745A..0x4E745F after GetBonus
        'copy_ours': ('map', '?Copy@CGameEffect@@UAEPAV1@XZ'),
        'resctor_orig': 0x78A960,   # exe CResRef default ctor
        'resctor_ours': ('map', '??0CResRef@@QAE@XZ'),
        'objctor_ours': ('map', '??0CImmunitiesItemEquip@@QAE@XZ'),
    },
}

# exe CImmunitiesItemEquip offsets frozen from the listing
# (0x4E7532 m_error, 0x4E7538 m_pEffect; m_res@0 via ctor/op=); ours
# resolved live in build().
EXE_OFF = {'m_res': 0x0, 'm_error': 0x8, 'm_pEffect': 0xC}
FIELDS = ('m_res', 'm_error', 'm_pEffect')
REC_SIZE = 0x10


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    nb1 = blk_alloc(REC_SIZE)          # operator::new rets[0]
    nb2 = blk_alloc(REC_SIZE)          # operator::new rets[1]
    src = blk_alloc(0x10)              # arg: const CImmunitiesItemEquipList&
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
                                     'CImmunitiesItemEquip')[k][0]
               for k in FIELDS}

    m.uc.mem_write(vt + 4, struct.pack('<I', a('copy')))
    m.uc.mem_write(obj, struct.pack('<I', vt))

    nodes = [(n1, r1, inp['e1'], inp['r1']), (n2, r2, inp['e2'], inp['r2'])]
    nodes = nodes[:inp['n']]
    for i, (node, rec, err, res_hi) in enumerate(nodes):
        nxt = nodes[i + 1][0] if i + 1 < len(nodes) else 0
        m.uc.mem_write(node, struct.pack('<III', nxt, 0, rec))
        m.uc.mem_write(rec + off['m_res'],
                       struct.pack('<II', inp['res_lo'] & 0xFFFFFFFF,
                                   res_hi & 0xFFFFFFFF))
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
    # construction shape asymmetry: exe calls CResRef's ctor directly and
    # inlines the record ctor; ours calls the out-of-line record ctor.
    # inline_ok drops these from the compared calls; blocks are pre-zeroed
    # so no writes are needed from either (Task 192 doctrine).
    m.add_stub({'name': 'CResRef::ctor',
                'addr': addrs['resctor_' + which], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side != 'orig':
        # ours' compiled op= takes the ctor's RETURN as the object pointer
        # (mov edi,eax after the call), so the stub must hand back the new
        # blocks in lockstep with operator::new.
        m.add_stub({'name': 'CImmunitiesItemEquip::ctor',
                    'addr': addrs['objctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'rets': [nb1, nb2],
                    'inline_ok': True})
    return m


SETS = {
    'plain2': dict(n=2, e1=0x2B001, e2=0x2B002, res_lo=0x31414141,
                   r1=0x32324242, r2=0x33334343, copy=0xEE20001),
    'empty0': dict(n=0, e1=0, e2=0, res_lo=0, r1=0, r2=0, copy=0xEE20002),
    'extreme': dict(n=2, e1=-1, e2=0x7FFFFFFF, res_lo=0x31414141,
                    r1=-1, r2=0x7FFFFFFF, copy=0xEE20003),
}
