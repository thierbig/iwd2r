"""0x43F460 CBaldurProjector::PlayMovieNext(const CResRef&) -- queue a movie.

exe 0x43F460 (94 B): operator new(8) 0x7fc95b [call 0x43f465, add esp,4 at
0x43f46b]; null-check je 0x43f493; inline 8-byte CResRef copy into the node
([esp+0xc] -> [eax]/[eax+4], 0x43f472..0x43f481); CObList::AddTail at
list=ecx=edi+0x128 via 0x7fbe4e [call 0x43f487]; pop edi/esi; ret 4.
The null-new arm (je taken -> xor esi,esi; push esi; push 0x8a7b6c/0x8a7b34;
push 0x312; call UtilAssert 0x780c00; add esp,0x10; then CONTINUES with
AddTail(esi)) is NOT driven: the exe's release UtilAssert returns, while
ours' UTIL_ASSERT is noreturn (int3 after the 0x4069ec call at 0x493cb6).
An honest drive of that arm is a permanent DIFF by machine.py's noreturn
verdict, so the case pins the non-null path only and the divergence is
recorded in the evidence doc.

ours 0x493c20: same shape with named C++ seams -- operator new via ILT
0x408652, CResRef default ctor via ILT 0x40e435 (zeroes 8 bytes,
0x6f0bb0), CResRef::operator=(const CResRef&) via ILT 0x409e7b (sret form,
copies the 8 bytes into the node AND an [ebp-0x18] local, 0x6f0bc0; its
inner ILT 0x416ff9 resolves to a benign `mov eax,ecx; ret` at 0x6f1020),
AddTail via ILT 0x41df0c -> CObList::AddTail. The ctor/operator=/sret
writes are ours-side-only kept-seq traffic (stack local + zero-fill), so
the expected verdict is EQUAL(state) with identical node bytes and one
AddTail call recording (ecx=list, arg=node) on both sides.

Seams (all verified against the listings above):
  1. operator new -- COMPARED, cdecl pop 0 both sides (exe caller
     `add esp,4` 0x43f46b, ours `add esp,4` 0x493c57); returns the shared
     node block so AddTail's recorded arg matches.
  2. CObList::AddTail -- COMPARED, thiscall pop 4 both sides; arg_masks
     [None, None] records ecx (this+0x128, mirrored) and arg0 (node).

Sets: two resref payloads through the non-null path. Returns void.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x43F460 CBaldurProjector::PlayMovieNext',
    'short': 'PlayMovieNext',
    'exe': 0x43F460,
    'ours': ('map', '?PlayMovieNext@CBaldurProjector@@QAEXABVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurProjector',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'opnew': 0x7FC95B,
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
        'addtail': 0x7FBE4E,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    # arg1: const CResRef& -- 8 planted bytes per set
    res = blk_alloc(8)
    # operator new's product: one CObList node (pNext/pPrev/data), planted
    # identically per side so the AddTail arg records the same address
    node = blk_alloc(0x10)

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])
    m.arg_blocks = [('cResRef', res, 8, 'ref')]
    m.set_arg('cResRef', 0, pack('<8s', inp['res'].encode().ljust(8, b'\0')[:8]))

    # m_lMovies at this+0x128 is pinned by a compile-time static_assert in
    # src/CBaldurProjector.h (offsetof == 0x128, "the ctor builds m_lMovies
    # at +0x128 (0x43E688)"), so no runtime layout probe is needed here.

    # 1. operator new(8) -> shared node block (COMPARED)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': a('opnew'), 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'default': {'ret': node}})
    # 2. CObList::AddTail(node) at this+0x128 (COMPARED)
    m.add_stub({'name': 'CObList::AddTail', 'kind': 'code',
                'addr': a('addtail'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': 0}})
    return m


W = dict(res='MOVIE1')
SETS = {
    'ok': W,
    'ok2': dict(W, res='MOVIE2'),
}
