"""0x529F10 CProjectile::ClearEffects() - differential emu case.

Exe shape (objdump 0x529F10-0x529F43):
  edi = this; esi = [edi+0x82] (m_effectList head, CObList embedded at
  this+0x7E: vptr+0x7E, m_pNodeHead+0x82, m_pNodeTail+0x86, m_nCount+0x8A)
  delete walk, inline:
    per node: ecx = [eax+8] (node->data); esi = [esi] (node->pNext);
    if data: eax = [data] (vt); push 1; call [vt+0] scalar deleting dtor
  then lea ecx,[edi+0x7e]; call 0x7FB278 CObList::RemoveAll

Ours (src/CProjectile.cpp ClearEffects) compiles the SAME shape
(0x6C0130: identical delete walk byte-for-byte; RemoveAll INLINED as a
node-free loop through operator delete(void*, uint) ??3@YAXPAXI@Z
0xBA1C23 via ILT 0x404B92 -- push 0xC; push node -- then three zero
stores [edi+0x82], [edi+0x86], [edi+0x8A]).

Fixture: projectile 0x192 zero-seeded; the embedded list planted with
0/1/2 nodes {pNext@0,pPrev@4,data@8} whose data blocks sit behind a
fake vtable whose slot 0 is the shared scalar-deleting-dtor stub.
'one' vs 'two' flips the dtor-call count; 'nulldata' keeps a NULL data
slot to prove the compiler null guard skips the call on both sides.

Call-shape bridge: the exe CALLS real CObList::RemoveAll 0x7FB278 while
ours inlines its own simplified empty (free nodes + zero head/tail/
count).  The real MFC body additionally maintains the free list
(node->pNext = m_pNodeFree; m_pNodeFree = node) -- compat-layer
behaviour ours' CPtrList does not model, and not the row under test.
The exe stub is therefore a normalisation hook (callable action):
walk-release the nodes, record the same three zero stores ours writes,
and return rec=None so the RemoveAll call itself is inline_ok-dropped;
ours' operator delete stub is inline_ok for the mirror reason.  The
COMPARED lanes are the dtor calls (args this+flag) and the head/tail/
count zero stores.

'void': eax never set on either side.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile::ClearEffects()',
    'short': 'CProjectile::ClearEffects: delete walk + list empty',
    'exe': 0x529F10,
    'ours': ('map', '?ClearEffects@CProjectile@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x192,
    'members': ('m_effectList',),
    'field_mapped': False,
    'extra': {'op_delete': ('map', '??3@YAXPAXI@Z')},
    'returns': 'void',
}

# Shared stub-page slots (0x61000200 = c4d2cc0 stub page).
DTORV = 0x61000230

# ours' CRT operator delete(void*, uint) is ??3@YAXPAXI@Z, reached
# through ILT 0x404B92 from the inlined RemoveAll; resolved from
# ours' map via CASE['extra'] (no ours-side address literals).

# exe real CObList::RemoveAll, called by the exe body (iwd2r listing).
REMOVE_ALL = 0x7FB278


def _remove_all(mach, raw):
    # Normalisation hook -- see module docstring.  raw[0] = list `this`
    # (thiscall, no stack args).  Release every node and zero
    # head(+4)/tail(+8)/count(+0xC), recording the stores so they
    # compare against ours' inlined zero stores.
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

    BLK_PTR[0] = BLK_LO
    proj = blk_alloc(CASE['this_size'])
    n1 = blk_alloc(12)
    n2 = blk_alloc(12)
    e1 = blk_alloc(8)
    e2 = blk_alloc(8)
    vt = blk_alloc(8)
    m = Machine(side, pe, addrs[side], 'thiscall', proj, CASE['this_size'], [])

    n = inp.get('n', 2)
    nulldata = inp.get('nulldata', False)

    m.set_this(0, b'\x00' * CASE['this_size'])

    head = 0
    if n >= 1:
        head = n1
    if n == 2:
        m.uc.mem_write(n1, struct.pack('<III', n2, 0, 0 if nulldata else e1))
        m.uc.mem_write(n2, struct.pack('<III', 0, n1, e2))
    elif n == 1:
        m.uc.mem_write(n1, struct.pack('<III', 0, 0, 0 if nulldata else e1))
    m.uc.mem_write(proj + 0x82, struct.pack('<I', head))

    for e in (e1, e2):
        m.uc.mem_write(e, struct.pack('<I', vt))
    m.uc.mem_write(vt, struct.pack('<I', DTORV))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CGameEffect::`scalar deleting dtor\'',
                'kind': 'code', 'addr': DTORV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0xFFFFFFFF, 0xFFFFFFFF],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'operator delete(void*,uint)',
                    'kind': 'code', 'addr': addrs['op_delete'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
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
    # One effect deleted, then emptied.
    'one':      dict(n=1),
    # Two effects, deletion order e1 -> e2 pins the HEAD-first walk.
    'two':      dict(),
    # NULL data slot skips the dtor call (compiler null guard on both
    # sides) while the walk still advances and empties the list.
    'nulldata': dict(n=2, nulldata=True),
}
