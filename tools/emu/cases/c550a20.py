"""Differential case for CNamedCreatureVariableHash::CNamedCreatureVariableHash
(exe 0x550A20, evidence docs/evidence/550A20.md).

exe shape (listing, thiscall ret 4, LONG nSize arg on the stack):
  [esi+4] = nSize (0x550A42)
  operator new(nSize * 4)                 -- 0x550A48 push, 0x550A57 call 0x7FC95B
  [esi+8] = new array (0x550A69)
  [esi]   = 0x84ED20 derived vtable (0x550A51)
  rep stosd zero-fill of the nSize pointer slots (0x550A6E), stosb tail
  dead for nSize*4 (always dword-aligned); returns this (0x550A7F mov eax, esi)

Ours (src/CVariableHash.cpp:435): m_nTableEntries = nSize; array-new
??_U@YAPAXI@Z; explicit NULL-fill loop (compiled memset/rep-stosd shape);
same field stores.  Base CVariableHashBase ctor is implicit -- if it
survives -O2 it stores its own vtable first; both vtable stores are
own-image values under vptr_norm, so the row compares the REAL stream:
count store, array-new pointer, NULL fill.

Fixture notes:
- the only stub traffic is the allocation itself: bump_new BOTH sides
  (deterministic, never 0 -- the exe has no reachable alloc-fail arm
  here: the rep stosd follows unconditionally, c550920 precedent).
- ours' NULL-fill loop may compile to a CRT memset call through the
  ucrt IAT (ours' IAT is unwired in the emu) -- memset stub wired
  ours-only as insurance, action 'fill' replays the same zero bytes
  (c7b2C40 precedent); if undriven it records nothing.
- ours' /GS epilogue may fire @__security_check_cookie@4 -- wired
  ours-only inline_ok insurance (absent in VC6), EAX is dead here.
- ours-side m_nTableEntries/m_hashEntries offsets are read live from the
  build PDB (layout.our_offsets) and only used to sanity-check that the
  layout is the exe's 4/8; the ctor writes both fields itself.
- verdict EQUAL(state) if ours keeps the implicit base-ctor vptr store
  (the exe's VC6 folded it into the single 0x84ED20 store): the extra
  own-image vptr write is zeroed by vptr_norm but stays in the write seq.
"""
import struct
from pathlib import Path

EXE = {
    'op_new': 0x7FC95B,        # operator new (cdecl, pop 0), call 0x550A57
    'vtbl': 0x84ED20,          # CNamedCreatureVariableHash vtable, store 0x550A51
}

OURS = {
    'op_new': ('map', '??_U@YAPAXI@Z'),        # operator new[] (array-new)
    'vtbl': ('map', '??_7CNamedCreatureVariableHash@@6B@'),
    'memset': ('import', 'memset'),            # insurance: NULL-fill loop
    'secchk': ('map', '@__security_check_cookie@4'),   # insurance: /GS
}

CASE = {
    'name': 'CNamedCreatureVariableHash::CNamedCreatureVariableHash',
    'short': 'CNamedCreatureVariableHash::ctor',
    'exe': 0x550A20,
    'ours': ('map', '??0CNamedCreatureVariableHash@@QAE@H@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 12,           # vptr + m_nTableEntries + m_hashEntries
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,         # ctor stores its OWN image's vtable(s)
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'ptr',          # both sides return this (exe mov eax, esi)
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    src = EXE if side == 'orig' else OURS
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(CASE['this_size'])
    nsize_cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nsize', nsize_cell, 4, 'val')])
    m.uc.mem_write(nsize_cell, struct.pack('<i', inp['nsize']))

    if side == 'ours':
        # live check: ours' hash layout must be the exe's 4/8 (the row
        # writes both fields itself, so this is a fixture sanity check)
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {}
        for cls in ('CNamedCreatureVariableHash', 'CVariableHashBase'):
            try:
                offs.update(layout.our_offsets(pdb, cls))
            except KeyError:
                pass
        assert offs['m_nTableEntries'][0] == 4, offs
        assert offs['m_hashEntries'][0] == 8, offs

    def stub(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': conv, 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('operator new[]', 'op_new', 'cdecl', 1, 0, action='bump_new')
    if side == 'ours':
        stub('memset', 'memset', 'cdecl', 3, 0, kind='iat', action='fill',
             inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', 'secchk', 'cdecl', 0, 0,
             default={'ret': 0}, inline_ok=True)
    return m


SETS = {
    # default caller size: 512 slots zero-filled
    'ctor-512': {'nsize': 512},
    # small table
    'ctor-4': {'nsize': 4},
    # single slot
    'ctor-1': {'nsize': 1},
    # degenerate: operator new(0) -> non-null (real MSVC does too), zero
    # fill of zero slots, count store 0
    'ctor-0': {'nsize': 0},
}
