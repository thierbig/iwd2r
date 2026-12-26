"""0x548490 CSearchBitmap::Uninit() -> void (thiscall, no stack args).

Frees the dynamic cost grid and drops one demand on the search bitmap:

    0x548490  push esi / mov esi, ecx
    0x548493  mov eax, [esi+0xBA]        m_pDynamicCost (CSearchBitmap.h
              pins the packed exe offset 0xBA)
    0x548499-9B  test / je 0x5484B0      skip the free when NULL
    0x54849D-A3  push eax; call 0x7FC984 (operator delete, cdecl);
              add esp, 4
    0x5484A6  mov [esi+0xBA], 0          only inside the branch
    0x5484B0  mov ecx, [esi+0xA4]        CResHelper<CResBitmap,1>::pRes
              (CVidBitmap helper subobject at +0xA0, pRes at +0xA4;
              live PDB path m_resSearch->pRes resolves to 0xA4 on ours)
    0x5484B6  call 0x77F190              CResBitmap::DecrementDemands
    0x5484BB  pop esi / ret

FINDING fixed before this case (commit 1a668d289): ours called
`m_resSearch.GetRes()->Release()`, which resolves to the shadowing
CResBitmap::Release -- the same cDimm.Release + demands reset but with a
CSingleLock on field_20 the exe never takes here.  Uninit now calls
DecrementDemands() to match call 0x5484B6 -> 0x77F190 (Ghidra draft
docs/evidence/548490.md: CResBitmap_DecrementDemands).

Fixtures.  this_size 0xF4 (c548f30/c547b10), zero-filled, then two
pointer plants: m_pDynamicCost (field_mapped live offset) and pRes (exe
literal 0xA4 / ours live nested_offset asserted == 0xA4).  Both callee
contracts are stubbed:

- operator delete: exe 0x7FC984 is the 1-arg cdecl thunk, ours' build
  routes scalar deletes through the sized ??3@YAXPAXI@Z (2-arg cdecl,
  c403f10).  The stubs declare ONE stack arg each -- [esp+4] is the
  freed pointer on both images regardless of ours' extra size tag --
  arg_masks [0] compares the pointer, pop 0 leaves the caller's own
  `add esp` in charge, action 'free'.  No inline_ok: the delete stays
  IN the compared call sequence with its argument.
- CResBitmap::DecrementDemands: same arity both sides (receiver only),
  arg_masks [0] pins the pRes value crossing the seam, void return.

Expected verdicts: full EQUAL per set -- the compared traffic is the
optional delete(ptr) call, the zero store to this+0xBA (only taken when
the pointer was non-NULL), the DecrementDemands(pRes) receiver, and the
final state; the four sets walk the branch x receiver matrix.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CSearchBitmap::Uninit',
    'short': 'SearchBitmap::Uninit',
    'exe': 0x548490,
    'ours': ('map', '?Uninit@CSearchBitmap@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CSearchBitmap',
    'this_size': 0xF4,
    'members': ('m_pDynamicCost',),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'opdel_orig': 0x7FC984,                   # exe operator delete
        'opdel_ours': ('map', '??_V@YAXPAX@Z'),   # sized operator delete
        'dd_orig': 0x77F190,                      # CResBitmap::DecrementDemands
        'dd_ours': ('map', '?DecrementDemands@CResBitmap@@QAEXXZ'),
    },
}

EXE_PRES = 0xA4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]

    this = blk_alloc(CASE['this_size'])
    dyn = blk_alloc(0x40)
    res = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    m.uc.mem_write(this, bytes(CASE['this_size']))
    m.set_this(off['m_pDynamicCost'], struct.pack('<I', dyn if inp['cost'] else 0))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        pres = layout.nested_offset(pdb, 'CSearchBitmap',
                                    ('m_resSearch', 'pRes'))
        assert pres == EXE_PRES, hex(pres)
    else:
        pres = EXE_PRES
    m.set_this(pres, struct.pack('<I', res if inp['res'] else 0))

    # operator delete: one declared stack arg (the freed pointer, [esp+4]
    # on both images), caller cleans the pushes (exe add esp,4 / ours
    # add esp,8 for the size tag), 'free' so the block actually leaves
    # the heap.
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'action': 'free', 'default': {'ret': 0}})
    # CResBitmap::DecrementDemands (exe 0x5484B6 -> 0x77F190): receiver
    # only, void return, the pRes value must cross the seam unchanged.
    m.add_stub({'name': 'CResBitmap::DecrementDemands', 'kind': 'code',
                'addr': addrs['dd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    return m


SETS = {
    # both plants live: free + zero store + DecrementDemands(res).
    'both':      dict(cost=1, res=1),
    # NULL cost grid: no delete, no zero store; demand drop still runs.
    'null-cost': dict(cost=0, res=1),
    # NULL pRes: free + zero store, then a NULL receiver across the seam
    # (neither image guards it -- the stub just records receiver 0).
    'null-res':  dict(cost=1, res=0),
    # both NULL: single DecrementDemands(0) call, no writes at all.
    'none':      dict(cost=0, res=0),
}
