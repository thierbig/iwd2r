"""0x78BF50 CResCache::CResCache -- default ctor.

CResCache::CResCache()
thiscall, 0 stack args; returns this (eax).

exe 0x78BF50 (listing-verified): SEH frame 0x78bf50-0x78bf5e; the two
CString members are INLINE archetype copies -- 0x78bf66/0x78bf7b
[esi+0x108] = [0x8c1758], 0x78bf7d/0x78bf89 [esi+0x10c] = [0x8c1758]
(the MFC empty-CString archetype global).  0x78bf95-0x78bf9e the
CPtrList member ctor runs REAL at 0x7fb239 (thiscall, push 0xa
nBlockSize, callee pops 4): zeroes pHead/pTail/nCount/pNodeFree/
pBlocks (+0x12c..+0x13c), stores its own vtable 0x85f9a0 at +0x128,
sets +0x140 = 0xa -- no allocation.  0x78bfa3 the exe then overwrites
the list vptr with the CTypedPtrList vtable 0x85dc18 (two vptr stores
total).  0x78bfb7 getcwd(workingDirectory=esi+4, 0x104) through the
CRT wrapper 0x7e9bf7 (cdecl, caller `add esp,8` 0x78bfbc).  0x78bfc6
m_sDirName operator= (0x7FCD07) from the DEFAULT_CACHE_DIRECTORY
global 0x8fb928 (thiscall, callee pops 4).  Then the scalar fields
0x78bfd0-0x78bffb: +0x110 = 0, +0x11c = 0xa6e49c0, +0x120 = 0xa6e49c0
(m_nCacheSize / m_nAvailableCacheSize ~ 174.5 MB), +0x114 = 0,
+0x118 = 0, +0x124 = 0, [esi] = 0 (m_bInitialized last);
0x78bffd InitializeCriticalSection(&esi+0x144) through IAT 0x8472d4
(stdcall, callee pops 4); returns esi.

ours 0x6EAE40 (disasm-verified): SEH + cookie READ only ([0xeb3640]
xor into the guard cookie push -- no cookie store).  The CString
members go through real ctor calls ??0CString@@QAE@XZ (ILT 0x416176)
at 0x6eae70/0x6eae82; the list init is FULLY INLINED 0x6eae87-0x6eaec3
-- same five zero stores, +0x140 = 0xa, ONE vptr store 0xc69ee8 (the
CTypedPtrList vtable; ours never stores the intermediate CPtrList
vtable).  getcwd through the ucrt IAT slot `call [__imp__getcwd]`
0x6eaeda (cdecl, caller `add esp,8`).  operator= via ILT 0x40ac63 ->
??4CString@@QAEAAV0@ABV0@@Z with the ours-side DEFAULT_CACHE_DIRECTORY
global 0xef1b90 ('map').  Identical scalar stores 0x6eaf39-0x6eaf36;
ICS shim ?InitializeCriticalSection@@YAX... (ILT 0x4128c3, cdecl,
caller `add esp,4` 0x6eaf41); returns edi.

Fixture: exe's archetype global [0x8c1758] is planted to 0 so the
inline archetype copies write 0; ours' real CString ctors are
inline_ok one-sided stubs (build-specific empty-CString archetype
pointer -- writing ours' real pointer would desync the state lanes on
a value that carries no CResCache semantics), so both sides leave
+0x108/+0x10c at the block-zero 0.  operator= is inline_ok on both
sides (its source globals 0x8fb928 / 0xef1b90 are per-build addresses;
the assignment target state is covered by the shared plant).  getcwd
is inline_ok both sides (exe CRT wrapper 0x7e9bf7 code hook vs ours'
('import','_getcwd') IAT stub); ICS inline_ok (IAT vs cdecl shim).
The exe's CPtrList ctor 0x7fb239 runs REAL -- its six stores match
ours' inlined six exactly, leaving only the vptr double-store as a
normalized lane.  ours' PDB member offsets asserted against the exe's
register-relative stores.

Verdict expectation: EQUAL(state) -- the vptr lane (+0x128) differs by
construction (0x85dc18 vs 0xc69ee8) and the store sequences differ
(inline archetype copies vs ctor calls); c77e710 precedent.

Precedents: c4297c0 (ours-only CString default-ctor inline_ok stub,
('import', name) IAT stubs), c78a900 (IAT-vs-shim CS stub pairs, PDB
offset asserts), c77e710 (vptr_norm EQUAL(state)).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResCache::CResCache',
    'short': 'CResCache::CResCache',
    'exe': 0x78BF50,
    'ours': ('map', '??0CResCache@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResCache',
    'this_size': 0x168,
    'members': ('m_sDirName', 'workingDirectory', 'm_lEntries',
                'm_criticalSection'),
    'field_mapped': False,
    # the ctor's list-vptr double-store (exe 0x85f9a0 then 0x85dc18) vs
    # ours' single 0xc69ee8 store is a per-image lane by construction
    'vptr_norm': True,
    'extra': {
        'cwd_orig': 0x7E9BF7,   # exe CRT getcwd wrapper (code hook)
        'cwd_ours': ('import', '_getcwd'),
        'opeq_orig': 0x7FCD07,  # CString::operator=
        'opeq_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ics_orig': 0x8472D4,   # InitializeCriticalSection IAT slot
        'ics_ours': ('map',
                     '?InitializeCriticalSection@@YAXPAUCRITICAL_'
                     'SECTION@@@Z'),
        # ours-only: exe inlines the archetype copy
        'csct_ours': ('map', '??0CString@@QAE@XZ'),
        'arch_orig': 0x8C1758,  # exe empty-CString archetype global
    },
    'returns': 'ptr',
}

SETS = {'ctor': dict()}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    if side == 'ours':
        import layout
        oc = layout.our_offsets(pdb, 'CResCache')
        assert oc['m_sDirName'][0] == 0x108, oc
        assert oc['workingDirectory'][0] == 4, oc
        assert oc['m_nCacheSize'][0] == 0x11C, oc
        assert oc['m_nAvailableCacheSize'][0] == 0x120, oc
        assert oc['m_nEntries'][0] == 0x124, oc
        assert oc['m_lEntries'][0] == 0x128, oc

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    def stub(name, addr, spec):
        d = {'name': name}
        d.update(spec)
        d['addr'] = addr
        m.add_stub(d)

    if side == 'orig':
        # empty-CString archetype copies read this global: plant 0 so
        # the two inline stores write 0 (ours' stubbed ctors leave the
        # block-zero 0 -- see Masks)
        m.uc.mem_write(a('arch'), pack('<I', 0))
        stub('getcwd', a('cwd'),
             {'kind': 'code', 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
              'inline_ok': True, 'default': {'ret': 0}})
        stub('CString::operator=', a('opeq'),
             {'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
              'inline_ok': True, 'default': {'ret': 0}})
        stub('InitializeCriticalSection', a('ics'),
             {'kind': 'iat', 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
              'inline_ok': True, 'default': {'ret': 0}})
    else:
        stub('CString::CString()', a('csct'),
             {'kind': 'code', 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
              'arg_masks': [0], 'inline_ok': True,
              'default': {'ret': 0}})
        stub('getcwd', a('cwd'),
             {'kind': 'iat', 'conv': 'cdecl', 'nargs': 2, 'pop': 0,
              'inline_ok': True, 'default': {'ret': 0}})
        stub('CString::operator=', a('opeq'),
             {'kind': 'code', 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
              'inline_ok': True, 'default': {'ret': 0}})
        stub('InitializeCriticalSection', a('ics'),
             {'kind': 'code', 'conv': 'cdecl', 'nargs': 1, 'pop': 0,
              'inline_ok': True, 'default': {'ret': 0}})

    return m
