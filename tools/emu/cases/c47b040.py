"""Differential emu case for CGameAreaNotes::AddANote (exe 0x47B040, ours
CGameAreaNotes.cpp AddANote).

Clones a CAreaUserNote onto the heap and appends it to m_areaNoteList:

    exe 0x47B040:  push     0x34
           0x47B047:  call     0x7fc95b             ; operator new (caller pops)
           0x47B04C:  mov      edx, eax
           0x47B04E:  add      esp, 4
           0x47B051:  test     edx, edx / je        ; NULL arm (xor edx,edx)
           0x47B055:  rep stosd x13               ; zero sizeof(CAreaUserNote)
           0x47B064:  mov      esi,[esp+0x10]       ; const CAreaUserNote&
           0x47B06F:  rep movsd x13               ; memcpy 0x34 bytes
           0x47B071:  push     edx
           0x47B072:  lea      ecx,[ebx+0x20]       ; &m_areaNoteList
           0x47B075:  call     0x7fbe4e             ; CPtrList::AddTail
           0x47B07C:  mov      eax, 1               ; return TRUE
           0x47B082:  ret      4

Ours is the same shape: new CAreaUserNote() (inline ctor memsets
sizeof(*this) = 0x34, FileFormat.h), memcpy of the same 0x34, inline
CTypedPtrList<CPtrList, CAreaUserNote*>::AddTail forwarding to the real
compat CPtrList::AddTail, return TRUE.  No UTIL_ASSERT in either body (the
only one of the four CGameAreaNotes mutators without one).

Fixtures.  CGameAreaNotes this blob 0x40 (c47be80/c47ae30 shape);
m_areaNoteList at +0x20 (exe listing 0x47B072; ours header pins /* 0020 */
-- CTypedPtrList<CPtrList,...> adds nothing), so head +0x24, tail +0x28,
count +0x2C and MFC's m_pNodeFree +0x30 (c406170 layout).  The const ref
arg arrives as a 'ref' cell over a 0x34 planted CAreaUserNote blob
({+0 WORD startX, +2 WORD startY, +4 STRREF note, +8 dwflags, +C id,
+10 DWORD notUsed[9]}, sizeof 0x34 on both images).

The list mutation runs FOR REAL on both sides (c406170 precedent -- the
exe side is statically-linked MFC, not import thunks).  The exe body-new
is intercepted at 0x7FC95B (the real operator new, `call malloc`); the
AddTail path never allocates because m_pNodeFree is planted with one free
node, popped by NewNode 0x7FB2C1.  Ours' operator new (??2@YAPAXI@Z) is
stubbed with a rets plan in call order -- the 0x34 note blob first, then
the same planted free node for ours' inline `new CNode` -- so both sides
perform their genuine linking writes on identical addresses.  The size
argument is masked (exe pushes only 0x34; ours pushes 0x34 then 0xC) and
the stub is inline_ok on both sides (exe: 1 call; ours: 1 or 2 depending
on whether compat pops the planted free list first).

Comparison surface = eax (u32, TRUE), the 0x34 note blob copied byte-for-
byte (payload planted per set), and the linked-list final state in the
this blob + node blobs: new node's pNext/pPrev/data, prior tail's pNext,
head/tail/count/free-slot updates.  Node-field write ORDER differs by
construction (exe NewNode links from args and zeroes data before the
caller stores it; ours' CNode ctor writes data first), so a set may land
on EQUAL(state) -- the final state must match either way.

Undriven, by design: the exe's NULL-from-new arm (0x47B062 -- operator
new never returns NULL, it throws) and the exe's CPlex allocation branch
(free list planted, c406170).

Sets: append into an empty list, after one node, after two nodes (count
3, real backlink chain), and an all-ones payload set that proves the copy
covers every byte including m_id at +0xC and the nine notUsed dwords.

Precedents: c406170 (MFC AddTail real-vs-real + planted free node + ours
operator-new rets plan), c47ae30 ('ref' out/clone arg cell), c47be80
(CGameAreaNotes fixture shape).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAreaNotes::AddANote',
    'short': 'CGameAreaNotes::AddANote',
    'exe': 0x47B040,
    'ours': ('map', '?AddANote@CGameAreaNotes@@QAEHABVCAreaUserNote@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'newobj_orig': 0x7FC95B,   # statically-linked CRT operator new
        'newobj_ours': ('map', '??2@YAPAXI@Z'),
        'mset_ours': ('import', 'memset'),
    },
    'returns': 'u32',
}

SETS = {
    # existing member nodes hold fake CAreaUserNote* payloads (0x41/0x42)
    # that neither AddTail body ever dereferences
    'empty':  {'nodes': [],           'x': 100, 'y': 200, 'note': 0x1234,
               'flags': 0x1,          'id': 7,  'pad': 0xA5A5A5A5},
    'one':    {'nodes': [0x41],       'x': 300, 'y': 400, 'note': 0x5678,
               'flags': 0x2,          'id': 8,  'pad': 0xA5A5A5A5},
    'two':    {'nodes': [0x41, 0x42], 'x': 500, 'y': 600, 'note': 0x9ABC,
               'flags': 0x80000000,   'id': 9,  'pad': 0xA5A5A5A5},
    'sentinel-ff':
              {'nodes': [],           'x': 0xFFFF, 'y': 0xFFFF,
               'note': 0xFFFFFFFF,   'flags': 0xFFFFFFFF, 'id': 0xFFFFFFFF,
               'pad': 0xEEEEEEEE},
}

# exe CGameAreaNotes m_areaNoteList (list base +0x20, listing 0x47B072);
# ours resolves live from the build PDB (c406170 precedent) and lands on
# the same values (CGameAreaNotes.h /* 0020 */).
EXE_LIST = 0x20
EXE_HEAD = 0x24
EXE_TAIL = 0x28
EXE_COUNT = 0x2C
EXE_FREE = 0x30           # m_pNodeFree -- planted, popped by NewNode
EXE_NEW = 0x7FC95B        # operator new (body alloc, caller pops)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    note = blk_alloc(0x34)                # the blob operator new returns
    free = blk_alloc(12)                  # the single free-list node
    nodes = [blk_alloc(12) for _ in inp['nodes']]
    cnote = blk_alloc(0x34)               # const CAreaUserNote& argument
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('cNote', cnote, 0x34, 'ref')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        list_off = (layout.our_offsets(pdb, 'CGameAreaNotes')
                    ['m_areaNoteList'][0])
        head, tail = list_off + 4, list_off + 8
        count, freehead = list_off + 0xC, list_off + 0x10
    else:
        head, tail, count, freehead = (EXE_HEAD, EXE_TAIL, EXE_COUNT,
                                       EXE_FREE)

    # Source CAreaUserNote payload (the copy source).
    payload = ([struct.pack('<HH', inp['x'] & 0xFFFF, inp['y'] & 0xFFFF),
                struct.pack('<II', inp['note'], inp['flags']),
                struct.pack('<I', inp['id'])]
               + [struct.pack('<I', inp['pad'])] * 9)
    m.uc.mem_write(cnote, b''.join(payload))

    # Existing member nodes {+0 next, +4 prev, +8 data} with REAL
    # backlinks; head/tail/count plus the planted free node (m_pBlocks /
    # m_nBlockSize stay zero, never read while m_pNodeFree is non-null).
    chain = nodes + [0]
    for i, nd in enumerate(nodes):
        prev = nodes[i - 1] if i else 0
        m.uc.mem_write(nd, struct.pack('<III', chain[i + 1], prev,
                                       inp['nodes'][i]))
    m.uc.mem_write(free, struct.pack('<III', 0, 0, 0))
    m.uc.mem_write(this + head, struct.pack('<I', nodes[0] if nodes else 0))
    m.uc.mem_write(this + tail, struct.pack('<I', nodes[-1] if nodes else 0))
    m.uc.mem_write(this + count, struct.pack('<I', len(nodes)))
    m.uc.mem_write(this + freehead, struct.pack('<I', free))

    # operator new both sides (exe 0x47B047, ours ??2@YAPAXI@Z): cdecl
    # caller-clean (pop 0 -- exe `add esp,4` at 0x47B04E).  Rets plan:
    # body 0x34 blob first; ours may then `new CNode` for the node the
    # exe pops off the planted free list.  Size arg masked (0x34 vs
    # 0x34+0xC traffic), counts not compared (inline_ok both sides).
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['newobj_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True, 'rets': [note, free]})

    if side == 'ours':
        # ours' inline CAreaUserNote ctor memset(0x34) reaches the CRT
        # through the IAT (call at 0x53A6B0); the exe zeroes inline
        # (rep stosd at 0x47B05E).  Single-side iat stub that really
        # fills (c4091b0 kit).
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['mset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True, 'default': {'ret': 0}})

    return m
