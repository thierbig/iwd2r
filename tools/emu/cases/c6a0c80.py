"""0x6A0C80 CMemINI::ClearINI() - differential emu case.

Exe shape (iwd2r listing 0x6A0C80-0x6A0CB1, 22 instrs):
  edi = this; esi = [edi+4] (m_pNodeHead of the embedded CObList at
  this+0: vptr+0, m_pNodeHead+4, m_pNodeTail+8, m_nCount+0xC)
  delete walk, inline:
    per node: ecx = [eax+8] (node->data); esi = [esi] (node->pNext);
    if data: eax = [data]; push 1; call [eax+4] scalar deleting dtor
  then mov ecx,edi; call 0x7FB278 CObList::RemoveAll
  then mov dword ptr [edi+0x20],0 (mpLastSection = NULL)

Ours (src/CMemINI.cpp ClearINI) compiles the same shape: the
GetHeadPosition/GetNext walk and `delete section` are inline compat
code over the same node layout ({pNext@0,pPrev@4,data@8}); RemoveAll
is INLINED as a node-free loop through operator delete(void*, uint)
??3@YAXPAXI@Z then three zero stores (head +4 / tail +8 / count +0xC);
mpLastSection = NULL is the [this+0x20] store.  Layout parity checked
in-build against the PDB (m_pNodeHead 4, m_nCount 0xC, mpLastSection
0x20).

Fixture: CMemINI 0x24 zero-seeded; the list planted with 0/1/2 nodes;
the section data blocks sit behind a fake vtable whose slot +4 (CObject
slot 1) is the shared scalar-deleting-dtor stub; mpLastSection is
pre-planted with a non-zero section pointer in EVERY set so the
[this+0x20]=0 store is a real flip witness, not a 0->0.

Call-shape bridge (same family as c529f10, COMPAT RULE): the exe CALLS
real CObList::RemoveAll 0x7FB278 while ours inlines its own simplified
empty.  The real MFC body additionally maintains the free list
(node->pNext = m_pNodeFree; m_pNodeFree = node) -- compat-layer
behaviour ours' CPtrList does not model, and not the row under test.
The exe stub is therefore a normalisation hook (callable action):
walk-release the nodes, record the same three zero stores ours writes,
and return rec=None so the RemoveAll call itself is dropped; ours'
operator delete stub is inline_ok for the mirror reason.  The COMPARED
lanes are the deleting-dtor calls (args receiver+flag, push 1 both
sides), the head/tail/count zero stores and the mpLastSection flip.

'void': eax never set on either side.
"""

import struct

CASE = {
    'name': 'CMemINI::ClearINI()',
    'short': 'CMemINI::ClearINI: section delete walk + list empty',
    'exe': 0x6A0C80,
    'ours': ('map', '?ClearINI@CMemINI@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMemINI',
    'this_size': 0x24,
    # (empty CASE['members']: the harness's header-walk member lookup
    # can't parse the CTypedPtrList<CPtrList, void*> template base, so
    # no member pairs; layout parity is asserted in build() against the
    # PDB instead)
    'members': (),
    'field_mapped': False,
    'extra': {'op_delete': ('map', '??3@YAXPAXI@Z')},
    'returns': 'void',
}

# Shared stub-page slot (0x61000200 = c4d2cc0 stub page, as c529f10).
DTORV = 0x61000230

# exe real CObList::RemoveAll, called by the exe body (iwd2r listing).
REMOVE_ALL = 0x7FB278

# ours' inline RemoveAll is reached only through the inlined body; the
# deleting dtor is dispatched through the planted vtable slot +4 on
# BOTH sides (exe CObject slot 1 == ours' compat CObject slot 1:
# GetRuntimeClass@0, dtor@1), so one shared DTORV stub serves both.


def _remove_all(mach, raw):
    # Normalisation hook -- see module docstring.  raw[0] = list `this`
    # (thiscall, no stack args; CObList base at CMemINI+0).  Release
    # every node and zero head(+4)/tail(+8)/count(+0xC), recording the
    # stores so they compare against ours' inlined zero stores.
    lst = raw[0]
    head = struct.unpack('<I', mach.uc.mem_read(lst + 4, 4))[0]
    for _ in range(256):
        if not head:
            break
        head = struct.unpack('<I', mach.uc.mem_read(head, 4))[0]
    for off in (4, 8, 12):
        mach.uc.mem_write(lst + off, struct.pack('<I', 0))
        mach._rec_write(lst + off, 4, 0)
    return 0, None


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    exe = side == 'orig'
    BLK_PTR[0] = BLK_LO
    ini = blk_alloc(CASE['this_size'])
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    e1 = blk_alloc(8)
    e2 = blk_alloc(8)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', ini,
                CASE['this_size'], [])

    n = inp.get('n', 2)
    nulldata = inp.get('nulldata', False)

    m.set_this(0, b'\x00' * CASE['this_size'])

    head = 0
    if n >= 1:
        head = n1
    if n == 2:
        m.uc.mem_write(n1, struct.pack('<III', n2, 0,
                                       0 if nulldata else e1))
        m.uc.mem_write(n2, struct.pack('<III', 0, n1, e2))
    elif n == 1:
        m.uc.mem_write(n1, struct.pack('<III', 0, 0,
                                       0 if nulldata else e1))
    m.uc.mem_write(ini + 4, struct.pack('<I', head))
    # mpLastSection flip witness: non-zero in every set.
    m.uc.mem_write(ini + 0x20, struct.pack('<I', e1))

    for e in (e1, e2):
        m.uc.mem_write(e, struct.pack('<I', vt))
    m.uc.mem_write(vt, struct.pack('<II', 0, DTORV))

    if not exe:
        # layout parity vs the exe offsets this fixture plants (no
        # ours-side address literals -- the PDB is the source).
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        tt = layout.our_offsets(pdb, 'CMemINI')
        assert tt['m_pNodeHead'][0] == 4, 'm_pNodeHead'
        assert tt['m_nCount'][0] == 0xC, 'm_nCount'
        assert tt['mpLastSection'][0] == 0x20, 'mpLastSection'
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': "CMemINISection::`scalar deleting dtor'",
                'kind': 'code', 'addr': DTORV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'operator delete(void*,uint)',
                    'kind': 'code', 'addr': addrs['op_delete'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CObList::RemoveAll',
                    'kind': 'code', 'addr': REMOVE_ALL, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'action': _remove_all,
                    'default': {'ret': 0}})
    return m


SETS = {
    # Empty list: no dtor calls, RemoveAll still zeroes head/tail/count.
    'empty':    dict(n=0),
    # One section deleted, then emptied.
    'one':      dict(n=1),
    # Two sections, deletion order e1 -> e2 pins the HEAD-first walk.
    'two':      dict(),
    # NULL data slot skips the dtor call (compiler null guard on both
    # sides) while the walk still advances and empties the list.
    'nulldata': dict(n=2, nulldata=True),
}
