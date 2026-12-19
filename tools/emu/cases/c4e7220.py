"""emu case 0x4E7220 CImmunitiesWeapon::Marshal(BYTE** ptrPtr).

exe (listing-verified /tmp/task118/0x4E7220.txt, 0x4E7220..0x4E728B): writes
*ptrPtr = NULL (0x4E7228), computes size = [this+0xC] * 14 (m_nCount of the
embedded CPtrList; `lea esi,[eax*8]; sub esi,eax; shl esi,1`), returns 0
with *ptrPtr still NULL when size <= 0 (jle 0x4E7284), otherwise operator
news the buffer (0x7FC95B, `add esp,4` caller) and walks the node chain from
[this+4] (m_pNodeHead): each node {pNext@0, pPrev@4, data@8} holds a
CWeaponIdentification* whose 14 bytes are copied dword@0/4/8 + word@0xC into
the buffer at a 0xE stride, then *ptrPtr = buffer (0x4E7282) and eax = size
(`ret 4`).

ours (src/CImmunities.cpp:201, compiled body 0x61bff0 in our build): same
shape through the compat CList (mfc_list.h: head@+4, count@+0xC, CNode
{pNext@0, pPrev@4, data@8} -- layout comment cites exe CPtrList ctor
0x7fb239); the record copy is field-by-field (word@0, dword@2, dword@6,
dword@0xa via reinterpret_cast writes) instead of the exe's copy granularity
(dword@0/4/8, word@0xc) -- both cover the same touching 14-byte span per
record, which run.py's touching-write coalescing merges into equal write
sets.

Stubbed on both sides:
- operator new `bump_new` (exe 0x7FC95B / ours ??2@YAPAXI@Z): identical fixed
  bump order -> identical buffer (region, offset), so the *ptrPtr store and
  the record writes land in matching regions on both sides.

Planted per side (no stub needed -- Marshal never calls list methods): the
0x10-byte this (vptr 0, m_pNodeHead@+4, m_pNodeTail@+8, m_nCount@+0xC), the
CNode chain, and the 14-byte CWeaponIdentification records behind each node's
data pointer. The ptrPtr out-cell is sentinel-filled (0x5A5A5A5A) before the
run so a side that skipped the `*ptrPtr` store would DIFF on the cell.

Deliberately undriven:
- the exe's inconsistent-list arm (count > 0 but head == NULL, 0x4E724E
  `je 0x4e727e`): it would return a buffer of uninitialized heap (UB on the
  real path too); every set keeps head/count consistent.
"""

import struct

CASE = {
    'name': 'CImmunitiesWeapon::Marshal',
    'short': 'CImmunitiesWeapon-Marshal',
    'exe': 0x4E7220,
    'ours': ('map', '?Marshal@CImmunitiesWeapon@@QAEIPAPAE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    count = inp['count']
    this = blk_alloc(0x10)
    pp = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ptrPtr', pp, 4, 'ref')])
    m.uc.mem_write(pp, struct.pack('<I', 0x5A5A5A5A))
    nodes = [blk_alloc(0xC) for _ in range(count)]
    recs = [blk_alloc(0xE) for _ in range(count)]
    # exe CImmunitiesWeapon: vptr@0, CPtrList m_pNodeHead@4, m_pNodeTail@8,
    # m_nCount@0xC (CList layout, mfc_list.h afxcoll.h order / exe CPtrList
    # ctor 0x7fb239); CNode {pNext@0, pPrev@4, data@8}, data =
    # CWeaponIdentification* (<HIII>: itemType@0, itemFlags@2, flagMask@6,
    # attributes@0xA, 14 bytes at pack(2)).
    for i, (nd, rc) in enumerate(zip(nodes, recs)):
        m.uc.mem_write(nd, struct.pack('<III', nodes[i + 1] if i + 1 < count else 0,
                                       nodes[i - 1] if i > 0 else 0, rc))
        m.uc.mem_write(rc, struct.pack('<HIII', 0x1000 + i,
                                       0x00020004 + i,
                                       0x00020004 ^ (i << 16),
                                       0x30 + i))
    m.uc.mem_write(this, struct.pack('<IIII', 0, nodes[0] if count else 0,
                                     nodes[-1] if count else 0, count))
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    return m


SETS = {
    'count0': dict(count=0),
    'count1': dict(count=1),
    'count3': dict(count=3),
    'count6': dict(count=6),
}
