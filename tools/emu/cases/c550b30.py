"""Differential case for CNamedCreatureVariableHashEntry::sub_550B30
(exe 0x550B30; evidence docs/evidence/550B30.md).

exe shape (listing, thiscall ret 0):
  m_pNext = [this+0x54]; if 0 -> ret (0x550B38 je)
  sub_550B30(m_pNext) (0x550B3A call 0x550B30, receiver in ECX)
  operator delete(m_pNext) (0x550B43 call 0x7FC984, cdecl)
  [this+0x54] = 0 (0x550B4B)

Ours (src/CVariableHash.cpp:410) is the same recursion + delete + clear.
The recursive call runs REAL on both sides (same function address), so the
chain walk is compared through the operator-delete stub records and the
m_pNext=0 stores, exactly as in c550B60 (ClearAll), which is this fixture
minus the slot loop.

Fixture notes:
- entry blocks are m_pNext-offset + 4 bytes (0x58 with the pinned CVariable
  0x54); only +0x54 is read/written, no vtable (plain class, [this]
  zero-seeded, so vptr_norm is NOT set).
- op_del: one name, per-side nargs (exe 0x7FC984 1-arg cdecl vs ours
  ??3@YAXPAXI@Z sized 2-arg), inline_ok both; the free records the pointer.
- ours-only @__security_check_cookie@4 insurance inline_ok.
- ours-side m_pNext offset is read live from the build PDB (exe side pins
  0x54, same value the header's CVariable static_assert enforces).
"""
import struct
from pathlib import Path

EXE = {
    'op_del': 0x7FC984,        # operator delete (cdecl, pop 0)
}

OURS = {
    'op_del': ('map', '??3@YAXPAXI@Z'),        # sized scalar delete (pop 0)
    'secchk': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CNamedCreatureVariableHashEntry::sub_550B30',
    'short': 'CNamedCreatureVariableHashEntry::sub_550B30',
    'exe': 0x550B30,
    'ours': ('map', '?sub_550B30@CNamedCreatureVariableHashEntry@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x58,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    a = {k: addrs[k + ('_orig' if side == 'orig' else '_ours')] for k in src}

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = layout.our_offsets(pdb, 'CNamedCreatureVariableHashEntry')
        nxt_off = offs['m_pNext'][0]
    else:
        nxt_off = 0x54
    stride = nxt_off + 4

    this = blk_alloc(stride)
    m = Machine(side, pe, addrs[side], 'thiscall', this, stride, [])

    # chain of inp['depth'] nodes hanging off this->m_pNext
    depth = inp['depth']
    if depth:
        first = blk_alloc(stride)
        cur = first
        for _ in range(depth - 1):
            nxt = blk_alloc(stride)
            m.uc.mem_write(cur + nxt_off, struct.pack('<I', nxt))
            cur = nxt
        m.uc.mem_write(this + nxt_off, struct.pack('<I', first))

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('operator delete', 'op_del', 'cdecl',
         1 if side == 'orig' else 2, 0, action='free', inline_ok=True)
    if side == 'ours':
        stub('@__security_check_cookie@4', 'secchk', 'cdecl', 0, 0,
             default={'ret': 0}, inline_ok=True)
    return m


SETS = {
    # leaf: m_pNext == 0, immediate ret, no calls no writes
    'sub-next-null': {'depth': 0},
    # single successor: one recursion, one delete, one clear
    'sub-chain-1': {'depth': 1},
    # two successors: nested recursion, deletes unwind inner-first
    'sub-chain-2': {'depth': 2},
    # three successors: same shape one deeper
    'sub-chain-3': {'depth': 3},
}
