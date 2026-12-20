"""Differential case for CNamedCreatureVariableHash::ClearAll (exe 0x550B60,
evidence docs/evidence/550B60.md).

exe shape (listing, thiscall ret 0):
  if m_hashEntries != 0 (test/je 0x550BBA) and m_nTableEntries > 0 (signed
  jle 0x550BBA):
    for each slot: if entry != 0:
      if entry->m_pNext != 0: sub_550B30(entry) (0x550B86 call 0x550B30),
        operator delete(entry->m_pNext) (0x550B8F call 0x7FC984),
        entry->m_pNext = 0 (0x550B97)
      operator delete(entry) (0x550B9F call 0x7FC984); slot = 0 (0x550BAA)

Ours (src/CVariableHash.cpp:456) is the same walk (NULL-array guard,
signed count loop, sub_550B30 chain walk, per-node deletes, slot clears).
sub_550B30 runs REAL on both sides (exe 0x550B30 / ours' COMDAT); the
chain walk is compared through its operator-delete stub records and the
m_pNext=0 stores.

Fixture notes:
- identical fixture to c550A90 (dtor) minus the vtable traffic: no
  ctor/dtor runs here, [this] stays zero-seeded, so vptr_norm is NOT set.
- entry blocks 0x58 bytes; only +0x54 (m_pNext) is read.
- op_del: one name, per-side nargs (exe 0x7FC984 1-arg vs ours ??3@YAXPAXI@Z
  sized 2-arg), inline_ok both (ABI plumbing; the free records the pointer).
- ours-only @__security_check_cookie@4 insurance inline_ok.
- ours-side field offsets for the SEEDS are read live from the build PDB.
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
    'secchk': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CNamedCreatureVariableHash::ClearAll',
    'short': 'CNamedCreatureVariableHash::ClearAll',
    'exe': 0x550B60,
    'ours': ('map', '?ClearAll@CNamedCreatureVariableHash@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,
    'members': (),
    'field_mapped': False,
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
    if not inp.get('null_array'):
        for i, p in enumerate(slots):
            if p:
                m.uc.mem_write(array + i * 4, struct.pack('<I', p))
        m.uc.mem_write(this + ent_off, struct.pack('<I', array))
    m.uc.mem_write(this + cnt_off, struct.pack('<i', inp['count']))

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


def _set(count, chains=None, null_array=False):
    ch = [None] * N_SLOTS
    for i, c in (chains or {}).items():
        ch[i % N_SLOTS] = c
    return {'count': count, 'chains': ch, 'null_array': null_array}


SETS = {
    # NULL array: the outer guard returns without touching the count
    'clear-null-array': _set(8, null_array=True),
    # count 0: inner guard (signed) skips the loop, slots seeded
    'clear-count-0': _set(0),
    # negative count: signed jle arm
    'clear-count-neg': _set(-1),
    # seeded slots, every entry NULL: full walk, zero deletes
    'clear-empty-slots': _set(8),
    # NULL, single, chain-3, NULL, chain-2, single: recursion + delete order
    'clear-chains': _set(6, chains={1: 1, 2: 3, 4: 2, 5: 1}),
}
