"""Differential case for CNamedCreatureVariableHash::~CNamedCreatureVariableHash
(exe 0x550A90, evidence docs/evidence/550A90.md).

exe shape (listing, thiscall ret 0):
  [edi]   = 0x84ED20 derived vtable (0x550AAF)
  if m_hashEntries != 0 and m_nTableEntries > 0 (signed jle 0x550AC9):
    for each slot: if entry != 0:
      if entry->m_pNext != 0: sub_550B30(entry) (0x550ADD call 0x550B30),
        operator delete(entry->m_pNext) (0x550AE6 call 0x7FC984),
        entry->m_pNext = 0 (0x550AEE)
      operator delete(entry) (0x550AF2 call 0x7FC984); slot = 0 (0x550AFD)
  operator delete(m_hashEntries) (0x550B0D call 0x7FC984)
  m_hashEntries = 0 (0x550B19); [edi] = 0x84ECD4 base vtable (0x550B1C)

The exe INLINES the ClearAll walk; ours (src/CVariableHash.cpp:446) calls
the out-of-line ClearAll COMDAT 0x550B60 (see c7b2C40's standing
inline-vs-COMDAT waiver shape: same stub traffic, same writes, same
order).  sub_550B30 runs REAL on both sides (exe 0x550B30 / ours' COMDAT):
the chain walk itself is compared through its operator-delete stub records
(one per chain node, deepest first) and the m_pNext=0 slot stores.

Fixture notes:
- entry blocks are 0x58 bytes (CVariable 0x54 + m_pNext); only +0x54 is
  read (0x550AD6 / 0x550AE2), so CVariable bytes stay zero.
- op_del: one name, per-side nargs (exe 0x7FC984 1-arg cdecl vs ours
  ??3@YAXPAXI@Z sized 2-arg), inline_ok BOTH sides -- ABI plumbing; the
  delete of a NULL m_hashEntries (null-array set) goes through the same
  stub (real operator delete(NULL) is a no-op, the 'free' action records
  the pointer only).
- vptr_norm: the exe stores TWO own-image vtables (0x84ED20 at entry,
  0x84ECD4 at 0x550B1C -- VC6 folds the base-dtor epilogue in even though
  CVariableHashBase has no user dtor); ours' epilogue has no base vptr
  store (trivial base).  The extra exe write is zeroed by vptr_norm but
  keeps the write seq differing, so this row can land EQUAL(state).
- ours-only @__security_check_cookie@4 insurance inline_ok (no /GS in VC6).
- ours-side field offsets for the SEEDS are read live from the build PDB
  (layout.our_offsets) -- never pinned as literals.
"""
import struct
from pathlib import Path

N_SLOTS = 8
ENTRY_STRIDE = 0x58        # CVariable (0x54) + m_pNext

EXE = {
    'op_del': 0x7FC984,        # operator delete (cdecl, pop 0)
}

OURS = {
    'op_del': ('map', '??3@YAXPAXI@Z'),        # sized scalar delete (pop 0)
    'op_dela': ('map', '??_V@YAXPAX@Z'),       # the table's delete[]
    'secchk': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CNamedCreatureVariableHash::~CNamedCreatureVariableHash',
    'short': 'CNamedCreatureVariableHash::dtor',
    'exe': 0x550A90,
    'ours': ('map', '??1CNamedCreatureVariableHash@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,     # exe dtor stores derived + base vtable, ours one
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

    # seeds: exe layout is frozen ([this+4] count, [this+8] array);
    # ours' are read live from the build PDB
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {}
        for cls in ('CNamedCreatureVariableHash', 'CVariableHashBase'):
            try:
                offs.update(layout.our_offsets(pdb, cls))
            except KeyError:
                pass
        cnt_off = offs['m_nTableEntries'][0]
        ent_off = offs['m_hashEntries'][0]
    else:
        cnt_off, ent_off = 4, 8

    # entry blocks + chains: 'chains' maps slot -> list of chain lengths
    # (each entry's m_pNext runs to a fresh block; last is NULL)
    slots = [None] * N_SLOTS
    for i, chain in enumerate(inp['chains']):
        if not chain:
            continue
        first = blk_alloc(ENTRY_STRIDE)
        cur = first
        for _ in range(chain - 1):
            nxt = blk_alloc(ENTRY_STRIDE)
            m.uc.mem_write(cur + 0x54, struct.pack('<I', nxt))
            cur = nxt
        slots[i] = first

    array = blk_alloc(N_SLOTS * 4)
    for i, p in enumerate(slots):
        if p:
            m.uc.mem_write(array + i * 4, struct.pack('<I', p))
    m.uc.mem_write(this + cnt_off, struct.pack('<i', inp['count']))
    if inp.get('null_array'):
        pass                      # leave [this+8] zero == NULL
    else:
        m.uc.mem_write(this + ent_off, struct.pack('<I', array))

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('operator delete', 'op_del', 'cdecl',
         1 if side == 'orig' else 2, 0, action='free', inline_ok=True)
    if side == 'ours':
        stub('operator delete', 'op_dela', 'cdecl', 1, 0, action='free',
             inline_ok=True)
        stub('@__security_check_cookie@4', 'secchk', 'cdecl', 0, 0,
             default={'ret': 0}, inline_ok=True)
    return m


def _set(count, chains=None, null_array=False):
    ch = [None] * N_SLOTS
    for i, c in (chains or {}).items():
        ch[i % N_SLOTS] = c
    return {'count': count, 'chains': ch, 'null_array': null_array}


SETS = {
    # every slot NULL: pure loop walk, array free
    'dtor-empty-table': _set(8),
    # NULL array: both guards short-circuit, operator delete(NULL)
    'dtor-null-array': _set(8, null_array=True),
    # count 0 with a seeded array: loop skipped, array freed
    'dtor-count-0': _set(0),
    # negative count: signed jle arm
    'dtor-count-neg': _set(-1),
    # the full walk: NULL, single, chain-3, NULL, chain-2, single over 6
    # slots -- sub_550B30 recursion + per-node delete order + slot clears
    'dtor-chains': _set(6, chains={1: 1, 2: 3, 4: 2, 5: 1}),
}
