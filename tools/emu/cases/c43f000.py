"""0x43F000 CBaldurProjector::PlayMovie(const CResRef&) -- drain the queue and start.

exe 0x43F000 (83 B): CResRef::operator!=(const CResRef&, "") 0x78ab40
[call 0x43f00f, literal "" at 0x8c5cf8; je 0x43f04e = empty-res exit];
count gate [esi+0x134] (test/je 0x43f044 = skip-drain); REAL inline drain
loop 0x43f029..0x43f03e -- CObList::RemoveHead 0x7fbe77 (runs real: head
unlink + FreeNode 0x7fbe35 recycle), operator delete(data) 0x7fc984
[call 0x43f031, add esp,4 0x43f036], loop re-read of [esi+0x134] at
0x43f036; then PlayMovieInternal(cResRef, 1) 0x43f230 [call 0x43f049];
pop esi/ebx; ret 4.

The exe drain hits a seam ours does not have: VC6 MFC CObList::FreeNode
decrements the count and, when it reaches 0, calls CObList::FreeAll
0x7fb278 -- which zeroes head/tail/count/nextfree/+0x14 and walks the
node-pool chain 0x7fb7c8 (ecx = old [list+0x14]; a test ecx,ecx/je guard
makes the call a no-op with our +0x14=0 plant, so it runs real unstubbed).
ours 0x4938b0 inlines the whole drain instead (head/tail unlink at
0x4938d1..0x4938ef, per-node delete(node,0xC) + delete(data,8) via sized
operator delete 0x404b33, count-- at 0x4938fe) and never touches the
exe-only free-list fields.  Net effect is equivalent reclamation (exe
recycles nodes and pool-frees at empty; ours deletes each node inline),
so both sides' node reclamation is equally masked: the exe's data delete
and ours' two deletes are inline_ok stubs, while RemoveHead/FreeNode/
FreeAll run REAL on the exe side.

Plant (identical per side): m_lMovies at this+0x128 -- vptr lane 0, head
+4, tail +8, count +0xc, nextfree +0x10 = 0, node-pool handle +0x14 = 0;
one node {pNext=0, pPrev=0, data} with data a separate 8-byte block.
This is the unique clean drain plant: with pNext=0 both sides end at the
same canonical empty list (exe FreeAll zeroes +0x4/+0x8/+0xc/+0x10/+0x14;
ours clears head/tail/count and leaves +0x10/+0x14 at their planted 0),
and FreeNode's single recycle write [node+0]=0 lands on an already-0
byte.  count>=2 cannot be planted cleanly: FreeNode recycles each freed
node onto the free-list chain, so the exe's final [nodeLast+0] is the
previous freed node while ours leaves it 0 -- a real compat-level
divergence recorded in the evidence doc, not stepped around.

Seams (all verified against the listings above):
  1. CResRef::operator!= -- inline_ok both sides (exe 0x78ab40 thiscall
     pop 4; ours ??9CResRef@@QBEHPBD@Z via ILT 0x40a420); per-set default
     ret drives the empty-res gate.  The compared "" literal differs per
     side (0x8c5cf8 vs 0xc494eb), so the stub cannot be COMPARED.
  2. operator delete -- inline_ok both sides; exe 0x7fc984 is cdecl
     pop 0 nargs 1 (caller add esp,4 0x43f036), ours ??3@YAXPAXI@Z is
     cdecl pop 0 nargs 2 (caller add esp,0x10 covers node+data).  Call
     counts differ (exe 1 vs ours 2), so COMPARED is impossible.
  3. PlayMovieInternal(const CResRef&, int) -- COMPARED, thiscall pop 8
     both sides (exe 0x43f230; ours ?PlayMovieInternal@CBaldurProjector@@
     QAEXABVCResRef@@H@Z 0x493950 via ILT 0x4045d4); arg_masks
     [None, None, None] records ecx (this, mirrored), arg0 (&cResRef,
     mirrored) and arg1 (the literal 1 push at 0x43f044/0x49391c).

Sets: empty-res (immediate exit), skip-drain (empty list straight to
PlayMovieInternal), drain1 (one real RemoveHead/FreeNode/FreeAll round
trip).  Returns void.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x43F000 CBaldurProjector::PlayMovie',
    'short': 'PlayMovie',
    'exe': 0x43F000,
    'ours': ('map', '?PlayMovie@CBaldurProjector@@QAEXABVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurProjector',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'image': [],
    'extra': {
        'neq': 0x78AB40,
        'neq_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'playinternal': 0x43F230,
        'playinternal_ours': ('map',
            '?PlayMovieInternal@CBaldurProjector@@QAEXABVCResRef@@H@Z'),
        'opdelete': 0x7FC984,
        'opdelete_ours': ('map', '??3@YAXPAXI@Z'),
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
    # the one queued list node {pNext, pPrev, data} + its data block
    node = blk_alloc(0x10)
    data = blk_alloc(8)

    count = inp['count']
    head = node if count else 0
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size, [])
    m.arg_blocks = [('cResRef', res, 8, 'ref')]
    m.set_arg('cResRef', 0, pack('<8s', inp['res'].encode().ljust(8, b'\0')[:8]))

    # m_lMovies at this+0x128 is pinned by the compile-time static_assert in
    # src/CBaldurProjector.h (offsetof == 0x128, "the ctor builds m_lMovies
    # at +0x128 (0x43E688)"), so no runtime layout probe is needed here.
    # {vptr lane, head, tail, count, nextfree, node-pool handle}
    m.uc.mem_write(this + 0x128, pack('<6I', 0, head, head, count, 0, 0))
    m.uc.mem_write(node, pack('<3I', 0, 0, data))
    m.uc.mem_write(data, pack('<8s', inp['res'].encode().ljust(8, b'\0')[:8]))

    # 1. CResRef::operator!= -- inline_ok (literals differ per side)
    m.add_stub({'name': 'CResRef::operator!=', 'kind': 'code',
                'addr': a('neq'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'default': {'ret': inp['neq']},
                'inline_ok': True})
    # 2. operator delete of the node data -- inline_ok (counts differ:
    #    exe deletes data only, ours deletes node+data)
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': a('opdelete'),
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'arg_masks': [0, 0], 'default': {'ret': 0},
                'inline_ok': True})
    # 3. PlayMovieInternal(cResRef, TRUE) -- COMPARED
    m.add_stub({'name': 'PlayMovieInternal', 'kind': 'code',
                'addr': a('playinternal'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    return m


W = dict(res='MOVIE1', neq=1, count=0)
SETS = {
    'empty-res': dict(W, res='', neq=0),
    'skip-drain': W,
    'drain1': dict(W, count=1),
}
