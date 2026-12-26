"""0x787CE0 CDimm::ReleaseResObject(CRes*) -- drop a key-table entry's
cached CRes when its refcount reaches zero.

exe 0x787CE0 (thiscall, one arg, `ret 4`; complete); ours
src/CDimm.cpp:2078 (ReleaseResObject).  Walk (listing-verified):
NULL arg exits (0x787ce6-0x787ce8); pRes->m_pDimmKeyTableEntry
([edi+0x10] 0x787cea, CRes live-checked ours-side == 0x10) NULL exits
(0x787ced-0x787cef); `dec word [esi+0x10]` 0x787cf1 decrements the
entry refcount; `cmp/ja` 0x787cf5-0x787cfa keeps the entry when the
count is STILL > 0 (unsigned, so 2 -> 1 falls through into the
teardown arm too).  UNSIGNED GUARD / FINDING: `cmp word
[esi+0x10],0` 0x787cf5 + `ja` 0x787cfa is an unsigned compare, so a
dec-underflow 0 -> 0xFFFF leaves the function SILENTLY (no Dump, no
delete); ours' `short field_10` (src/CDimmKeyTable.h) made the same
input run the full teardown arm via the signed `<= 0` at
src/CDimm.cpp:2084.  Fixed ours-side: field_10 is now `unsigned
short` (same size/offset, layout-neutral); 'release-underflow' pins
it.  Teardown: CDimm::Dump(pRes,1,0) thiscall 0x785c10
at 0x787d07 (ecx = this; verified `ret 0xc` at 0x785e08), entry
refcount forced to 0 0x787d01, pRes back-link NULLed 0x787d0c
(`mov [edi+0x10],0`), then entry->pRes ([esi+8] 0x787d13) deleted
through its vtable slot 1 (`push 1; call [eax+4]` 0x787d1c-0x787d1e =
MSVC scalar deleting dtor, stdcall, arg flags=1) and NULLed
0x787d21.

The vcall dispatches through a REAL vtable planted in the fixture
entry->pRes object: exe CResFile vtable 0x85DC04 (slot1 verified in
the image = 0x7898D0, the CResFile scalar deleting dtor --
c7840E0's identical pair); ours ??_7CResFile@@6B@ through the build
map with ??_ECResFile@@UAEPAXI@Z at its slot 1 (same pair row 12
resolved live) -- slot placement itself is under test, not assumed.
The real deleting dtor tears down concrete resource internals not
present on a raw image, so it is stubbed watched (stdcall, pops its
flag arg) with the same name both sides; Dump likewise stubbed
watched thiscall pop=0xc (its real body walks the live Chitin lists,
0x785c2b g_pChitin+0x2fc, out of fixture reach).

Sets: 'release-last' (refcount 1 -> 0: Dump + force-0 + back-link
NULL + slot-1 delete + entry->pRes NULL), 'release-held' (5 -> 4: dec
only), 'release-to-one' (2 -> 1: ja NOT taken, full teardown arm),
'release-null-entry' (pRes->entry NULL: no traffic), 'release-null-res'
(NULL arg: no traffic), 'release-inner-null' (entry holds no CRes:
Dump + NULLs but no vcall), 'release-underflow' (refcount 0 ->
0xFFFF: the unsigned `ja` exits silently -- the ours-side signedness
finding above).

Precedents: c7840E0 (same deleting-dtor vtable pair, CDimm fixture,
layout live-checks, ours-only security cookie), c786DF0 (CDimm key
table fixture shapes).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'dump': 0x785C10,   # CDimm::Dump(CRes*, int, int) thiscall ret 0xc
    'vt': 0x85DC04,     # CResFile vtable (slot1 = deleting dtor)
    'ddt': 0x7898D0,    # CResFile::~CResFile scalar deleting dtor
}

OURS = {
    'entcs': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'levcs': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'dump': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
    'vt': ('map', '??_7CResFile@@6B@'),
    'ddt': ('map', '??_ECResFile@@UAEPAXI@Z'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::ReleaseResObject',
    'short': 'CDimm::ReleaseResObject',
    'exe': 0x787CE0,
    'ours': 'CDimm::ReleaseResObject',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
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
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # Live-check ours' offsets against the exe literals: the entry
    # back-link `[edi+0x10]` 0x787cea and entry->pRes `[esi+8]`
    # 0x787d13, entry refcount word `[esi+0x10]` 0x787cf1.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        en = layout.our_offsets(pdb, 'CDimmKeyTableEntry')
        assert en['pRes'][0] == 8, en['pRes']
        assert en['field_10'][0] == 0x10, en['field_10']
        cr = layout.our_offsets(pdb, 'CRes')
        assert cr['m_pDimmKeyTableEntry'][0] == 0x10, \
            cr['m_pDimmKeyTableEntry']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    # The CRes* argument: pushed by the caller (ret 4 pops it).
    pr = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('pRes', pr, 4, 'val')])

    # Fixture CRes (back-link at +0x10) and key-table entry (pRes at
    # +8, refcount word at +0x10); the entry's cached CRes carries a
    # real per-side vtable for the slot-1 deleting-dtor vcall.
    res = blk_alloc(0x50)
    m.set_arg('pRes', 0, struct.pack('<I', res if not inp['null_res'] else 0))
    entry = 0
    if not inp['null_res']:
        if not inp['null_entry']:
            entry = blk_alloc(0x18)
            m.uc.mem_write(res + 0x10, struct.pack('<I', entry))
            m.uc.mem_write(entry + 0x10,
                           struct.pack('<H', inp['count']))
            if inp['inner']:
                inner = blk_alloc(0x50)
                m.uc.mem_write(inner, struct.pack('<I', a['vt']))
                m.uc.mem_write(entry + 8, struct.pack('<I', inner))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched callees (the compared stream) --------------------------
    # CDimm::Dump(pRes, 1, 0) on the teardown arm; return discarded.
    stub('CDimm::Dump', 'dump', 3, 12)
    # Slot-1 scalar deleting dtor of entry->pRes: stdcall, pops its
    # delete-flags arg; watched (real bodies out of fixture reach).
    m.add_stub({'name': 'CResFile::~CResFile (deleting dtor)',
                'kind': 'code', 'addr': a['ddt'], 'conv': 'stdcall',
                'nargs': 1, 'pop': 4})

    # --- invisible substrate -------------------------------------------
    if side == 'ours':
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    'inline_ok': True})
    # DEVIATION: ours takes the key table's lock. Ours only, so the calls are
    # stubbed but not compared.
    if side == 'ours':
        for name, key in (('EnterCriticalSection', 'entcs'),
                          ('LeaveCriticalSection', 'levcs')):
            m.add_stub({'name': name, 'kind': 'code', 'addr': a[key],
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'default': {'ret': 0}, 'inline_ok': True})

    return m


SETS = {
    # Refcount 1 -> 0: Dump + force-0 + back-link NULL + slot-1 delete
    # + entry->pRes NULL.
    'release-last': dict(count=1, inner=True, null_res=False,
                         null_entry=False),
    # 5 -> 4: still held, dec only.
    'release-held': dict(count=5, inner=True, null_res=False,
                         null_entry=False),
    # 2 -> 1: the unsigned `ja` does NOT fire on 1 -- full teardown arm.
    'release-to-one': dict(count=2, inner=True, null_res=False,
                           null_entry=False),
    # pRes has no key-table entry: straight exit, no traffic.
    'release-null-entry': dict(count=0, inner=False, null_res=False,
                               null_entry=True),
    # NULL argument: straight exit, no traffic.
    'release-null-res': dict(count=0, inner=False, null_res=True,
                             null_entry=False),
    # Teardown with no cached CRes: Dump + NULLs, no vcall.
    'release-inner-null': dict(count=1, inner=False, null_res=False,
                               null_entry=False),
    # 0 -> 0xFFFF dec-underflow: the exe's unsigned `ja` 0x787cfa
    # exits silently; ours must not run the teardown arm either.
    'release-underflow': dict(count=0, inner=True, null_res=False,
                              null_entry=False),
}
