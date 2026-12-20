"""Emulate CMoveList::~CMoveList (exe 0x59EAD0) against ours.

exe shape (iwd2.exe, 79 bytes, SEH-framed thiscall, void):
  0x59EAD0  push -1 / push 0x821f58 / SEH setup (fs:[0] writes -> tib,
          dropped by keep())
  0x59EAE0  mov [esi],0x851904       ; ~CMoveList vtable into this+0
  call 0x4E71B0                     ; CMoveList::ClearAll
  0x59EAEB  mov ecx,esi / call 0x7FB298  ; base ~CPtrList (-> ~CList)
  SEH teardown (fs:[0] restore), leave / ret

  ClearAll 0x4E71B0: esi = [edi+4] (m_pNodeHead, this+4); loop: eax =
  [esi+8] (node data = CMoveListEntry*), push eax, call operator delete
  0x7FC984 (cdecl, caller-clean add esp,4), esi = [esi] (pNext); then
  mov ecx,edi / call 0x7FB278 (CPtrList::RemoveAll).
  RemoveAll 0x7FB278: stores 0 into [this+0xC] m_nCount, [this+0x10]
  m_pNodeFree, [this+8] m_pNodeTail, [this+4] m_pNodeHead; ecx =
  [this+0x14] m_pBlocks; call 0x7FB7C8 FreeFreeListWithBlocks (NULL-
  guarded: 0x7FB7C8 test ecx,ecx / je ret); [this+0x14] = 0.
  Base dtor 0x7FB298: SEH setup (call 0x7eac9c), vtable 0x85f9a0 into
  this+0, call 0x7FB278 (RemoveAll a SECOND time -- MFC CList::~CList),
  fs:[0] teardown, ret.

ours: src/CMoveList.cpp:29 ~CMoveList { ClearAll(); } + the implicit
base chain (~CTypedPtrList inline -> ~CList override { RemoveAll(); }).
ClearAll (CMoveList.cpp:33-41) walks GetHeadPosition/GetNext and deletes
each entry, then RemoveAll.

Layout parity: compat/mfc_list.h mirrors MFC afxcoll.h exactly -- CList
is 0x1C bytes (vptr+0, m_pNodeHead+4, m_pNodeTail+8, m_nCount+0xC,
m_pNodeFree+0x10, m_pBlocks+0x14, m_nBlockSize+0x18), CNode {pNext+0,
pPrev+4, data+8} -- matching exe RemoveAll/ClearAll field addresses, so
this_size 0x1C and raw this-offset seeds compare directly.  No own
members on CMoveList (all inherited), hence no members/field_mapped.

Known compat divergence, stubbed not hidden: ours' CList::RemoveAll
(mfc_list.h:163-175) deletes each CNode individually and leaves
m_pNodeFree/m_pBlocks untouched; the exe frees nodes wholesale through
FreeFreeListWithBlocks 0x7FB7C8 and zeroes +0x10/+0x14.  The node free
count therefore differs by design (exe: entries only, blocks NULL;
ours: entries + nodes), so operator delete is stubbed inline_ok on
BOTH sides (exe 0x7FC984 cdecl 1-arg pop 0; ours sized ??3@YAXPAXI@Z
cdecl pop 0 -- c572080 / remove_at recipe): the frees execute as no-op
'action free' but record nothing, and the comparison rides the write
lane.  Expected verdicts EQUAL(state): the exe's +0x10/+0x14 stores
have no ours counterpart (compat shim semantics, CCriticalSection-dtor
precedent), but every cell ends zero on both sides.  Entries are
zero-filled blocks both sides so neither entry dtor writes (exe's
ClearAll deletes the raw pointer with no dtor call at all; ours runs
the empty-CString dtor inline, no free on a null buffer).

Fixture: zeroed 0x1C list object; s2/s3 plant MFC node chains
({next, prev, entry} nodes + zeroed 0x20 entries) at this+4 with the
matching tail/count seeds.  No stack args.
"""

from struct import pack

CASE = {
    'name': 'CMoveList::~CMoveList',
    'short': 'SEH; vtable; ClearAll walk deleting entries; RemoveAll x2 '
             '(base ~CList); node-block free vs ours per-node delete',
    'exe': 0x59EAD0,
    'ours': ('map', '??1CMoveList@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CMoveList',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {'del': 0x7FC984,
              'del_ours': ('map', '??3@YAXPAXI@Z')},
    'returns': 'void',
}

# fixture keys:
#   n    entries in the planted node chain (0 / 1 / 2)
SETS = {
    's1_empty': dict(n=0),
    's2_one':   dict(n=1),
    's3_two':   dict(n=2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    vm = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))

    # no stack args -- dtor
    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'],
                [])

    # operator delete: paired name, inline_ok BOTH sides -- the frees run
    # as no-op 'free' actions and stay out of calls_eq, because the node
    # free count differs by design (ours' compat CList::RemoveAll deletes
    # each node; the exe block-frees via 0x7FB7C8).  cdecl, caller-clean
    # (pop 0) on both sides; ours is the sized 2-arg ??3.
    del_at = addrs['del'] if side == 'orig' else addrs['del_ours']
    m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': del_at,
                'conv': 'cdecl', 'nargs': 1 if side == 'orig' else 2,
                'pop': 0, 'action': 'free', 'inline_ok': True})

    if inp['n'] >= 1:
        n1 = blk_alloc(0xC)
        e1 = blk_alloc(0x20)
        m.uc.mem_write(e1, bytes(0x20))     # zeroed entry: no dtor writes
        head, tail = n1, n1
        if inp['n'] >= 2:
            n2 = blk_alloc(0xC)
            e2 = blk_alloc(0x20)
            m.uc.mem_write(e2, bytes(0x20))
            m.uc.mem_write(n1, pack('<III', n2, 0, e1))
            m.uc.mem_write(n2, pack('<III', 0, n1, e2))
            head, tail = n1, n2
        else:
            m.uc.mem_write(n1, pack('<III', 0, 0, e1))
        m.uc.mem_write(vm + 4, pack('<I', head))        # m_pNodeHead
        m.uc.mem_write(vm + 8, pack('<I', tail))        # m_pNodeTail
        m.uc.mem_write(vm + 0xC, pack('<I', inp['n']))  # m_nCount
    return m
