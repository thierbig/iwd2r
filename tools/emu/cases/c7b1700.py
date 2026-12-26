"""Differential case for CVidTile::~CVidTile
(exe 0x7B1700, evidence docs/evidence/7B1700.md).

exe shape (listing, thiscall ret 0, SEH frame around the body):
  eax = m_nBlendTableRefs (0x9068F8); eax--; store
  if eax == 0 and m_pBlendTable (0x9060F0) != 0:
    operator delete(m_pBlendTable) (0x7B173C call 0x7FC984); ptr = 0
  lea ecx, [edi+4]; call CVidPalette::~CVidPalette (0x7B1759 call 0x7BEEE0)

ours' ??1CVidTile is a tail-jmp thunk (map 0x82D790 -> ILT 0x408E9F ->
??1CVidImage 0x82D740): the blend-table free (m_nBlendTableRefs
?m_nBlendTableRefs@CVidImage@@2HA @0x102AE3C, m_pBlendTable
?m_pBlendTable@CVidImage@@2PAEA @0x102AE38) plus ~m_cPalette at this+4
(ours' ILT 0x412FAD -> ??1CVidPalette 0x843A10). Same net traffic as the
exe's inlined-base-dtor shape: one operator-delete record when the count
exhausts, otherwise none; ~CVidPalette runs REAL on both sides (zeroed
member: m_nType != TYPE_RANGE so the owner-delete branch is dead).

The statics are IMAGE-LOCAL, so both sides' are preseeded with the same
values (refs count + optional blend-table pointer) before start; the
post-dtor static values land on 'other' lanes, but the op_del record
carries the pointer so the free itself is compared.

Fixture notes:
- op_del: exe 0x7FC984 (1-arg cdecl) vs ours ??_V@YAXPAX@Z (operator
  delete[], 1-arg cdecl), inline_ok BOTH sides -- ABI plumbing; the
  'free' action records the pointer only.
- vptr_norm: belt-and-braces (neither side's ~CVidPalette stores a
  vtable on a zeroed member).
- this is zeroed: ~CVidPalette reads m_nType (+0x14) / m_bPaletteOwner
  (+0x16) of the member at this+4 only.
- ours-side static addresses resolve from the build map -- never pinned.
"""
import struct
from pathlib import Path

EXE = {
    'op_del': 0x7FC984,        # operator delete (cdecl, pop 0)
    'refs': 0x9068F8,          # CVidImage::m_nBlendTableRefs
    'bptr': 0x9060F0,          # CVidImage::m_pBlendTable
}

OURS = {
    'op_del': ('map', '??_V@YAXPAX@Z'),   # operator delete[] (cdecl, pop 0)
    'refs': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'),
    'bptr': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
}

CASE = {
    'name': 'CVidTile::~CVidTile',
    'short': 'CVidTile::dtor',
    'exe': 0x7B1700,
    'ours': ('map', '??1CVidTile@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xA8,         # exe: pRes @0xA0, m_dwFlags @0xA4
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    src = EXE if side == 'orig' else OURS
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    blendptr = blk_alloc(0x20) if inp['ptr_set'] else 0
    m.uc.mem_write(a['refs'], struct.pack('<i', inp['refs']))
    m.uc.mem_write(a['bptr'], struct.pack('<I', blendptr))

    spec = {'name': 'operator delete[]', 'kind': 'code', 'addr': a['op_del'],
            'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
            'inline_ok': True}
    m.add_stub(spec)
    return m


SETS = {
    # last reference: count exhausts, blend table freed and pointer nulled
    'dtor-last-ref': dict(refs=1, ptr_set=True),
    # more references outstanding: guard fails, no delete
    'dtor-more-refs': dict(refs=2, ptr_set=True),
    # count exhausts but the table pointer is already NULL: no delete
    'dtor-null-blendtable': dict(refs=1, ptr_set=False),
    # count underflows negative: signed dec, jne taken, no delete
    'dtor-underflow': dict(refs=0, ptr_set=True),
}
