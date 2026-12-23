"""0x7840E0 CDimm::DestroyKeyTable() -- tear down the key table and the
CResFile* array.

exe 0x7840E0 (thiscall, no args, ret 0; ~132 bytes, complete); ours
src/CDimm.cpp:601 (DestroyKeyTable, void).  Three-step teardown: (1) if
the embedded key table says initialized (`mov eax,[esi+0x24c]` 0x7840e3,
`cmp eax,1` 0x7840ef -- CDimmKeyTable::m_bInitialized at CDimmKeyTable+0,
live-checked ours-side) call CDimmKeyTable::DestroyTable(this) (exe
0x78b190, this = &m_cKeyTable = this+0x24c, arg = the CDimm); (2) if
m_ppResFiles != NULL (exe [esi+0xec] 0x7840fa, live-checked) loop
m_nResFiles ([esi+0xe2], live-checked) entries: per non-NULL entry
`push 1; call [edx+4]` 0x784122 -- the scalar deleting dtor dispatched
through the ENTRY's real vtable, flag 1 = delete -- then zero the slot
(`mov [eax+edi*4-4],0` 0x78412c, done for NULL slots too); then free the
array (call 0x7e9689 0x784145) and zero both fields ([esi+0xec]=0
0x78414d before [esi+0xe2]=0 0x784157, ours same order).  Ours expresses
step 2 as `delete pResFile` / `delete m_ppResFiles` -- same shape.

The virtual delete dispatches through REAL vtables planted in the
fixture entries: exe CResFile vtable 0x85DC04 (stored by the inlined
CResFile ctor at 0x783b5b inside CreateKeyTable; sizeof 0x3a pack(2))
whose slot1 = 0x7898D0, the CResFile scalar deleting dtor (calls the
complete dtor 0x7898f0, frees via 0x7fc984 when flag&1, `ret 4`);
ours' ??_7CResFile@@6B@ resolves through the build map and its slot1
thunks to ??_ECResFile@@UAEPAXI@Z -- BOTH sides put the deleting dtor at
slot+4 (ours' slot layout pre-checked against 0x41445c/0x41e98e ILT ->
0x6eeac0), so slot placement itself is under test, not assumed.  The
dtor stub (one name both sides) keeps the per-entry free inside the
stubbed callee, matching both bodies.

The array free: exe calls CRT free 0x7E9689 (same helper its CreateKeyTable
malloc-failure path uses) and so does ours (imported); the case stubs both
under one name and does not model the allocator further.

Stubbed, forming the compared stream: CDimmKeyTable::DestroyTable on both
sides (void; watched this = this+0x24c and the CDimm* arg), the CResFile
scalar deleting dtor on both sides (thiscall flag 1; the slot it
dispatches through is each side's REAL vtable), and the array free on
both sides.  No UtilAssert in this body.

Sets: 'empty' (not initialized, m_ppResFiles NULL: no calls, no writes),
'init-only' (initialized, no array: only DestroyTable),
'table-only' (not initialized, entries [CResFile*, NULL]: dtor on slot0,
both slots zeroed, array freed, fields zeroed),
'both' (initialized + one CResFile* entry: DestroyTable + dtor + free),
'init-not-true' (m_bInitialized == 2: BOTH sides skip DestroyTable --
exe `cmp eax,1` / ours `== TRUE` are exact compares -- but the table
teardown still runs).

Precedents: c782470/c7823C0 (CDimm this fixture, layout live-checks,
security cookie), c4022e0 (noreturn asserts, unused here), 0x786E90
(image-lane vtable dispatch through a real exe vtable), c785FB0 (void
returns).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'dest': 0x78B190,   # CDimmKeyTable::DestroyTable(CDimm*)
    'dt': 0x7898D0,     # CResFile scalar deleting dtor (vtable slot1)
    'del': 0x7E9689,    # CRT free used to release the CResFile* array
    'vt': 0x85DC04,     # CResFile vtable (ctor store 0x783b5b)
}

OURS = {
    'dest': ('map', '?DestroyTable@CDimmKeyTable@@QAEXPAVCDimm@@@Z'),
    'dt': ('map', '??_ECResFile@@UAEPAXI@Z'),
    'del': ('import', 'free'),      # the CRT's, as the exe
    'vt': ('map', '??_7CResFile@@6B@'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::DestroyKeyTable',
    'short': 'CDimm::DestroyKeyTable',
    'exe': 0x7840E0,
    'ours': 'CDimm::DestroyKeyTable',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_cKeyTable',),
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

    # Live-check ours' offsets against the exe literals: key table base
    # `mov eax,[esi+0x24c]` 0x7840e3, m_ppResFiles [esi+0xec] 0x7840fa,
    # m_nResFiles [esi+0xe2] 0x784104, m_bInitialized at keytable+0
    # (same dword compare).
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        assert di['m_cKeyTable'][0] == 0x24C, di['m_cKeyTable']
        assert di['m_ppResFiles'][0] == 0xEC, di['m_ppResFiles']
        assert di['m_nResFiles'][0] == 0xE2, di['m_nResFiles']
        kt = layout.our_offsets(pdb, 'CDimmKeyTable')
        assert kt['m_bInitialized'][0] == 0, kt['m_bInitialized']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    entries = inp['entries']          # list of bools: True = live CResFile*
    count = len(entries)
    table = None
    if count:
        table = blk_alloc(4 * count)
        for k, live in enumerate(entries):
            obj = None
            if live:
                # Only the vtable dword is ever read (the deleting dtor
                # is stubbed); 0x3A matches the exe's packed sizeof.
                obj = blk_alloc(0x3A)
                m.uc.mem_write(obj, struct.pack('<I', a['vt']))
            m.uc.mem_write(table + 4 * k, struct.pack('<I', obj or 0))
        m.uc.mem_write(this + 0xEC, struct.pack('<I', table))
        m.uc.mem_write(this + 0xE2, struct.pack('<I', count))
    m.uc.mem_write(this + 0x24C, struct.pack('<I', inp['init']))

    hide = {'inline_ok': True}

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched, scripted callees (the compared stream) ---------------
    # DestroyTable(this+0x24c, this): void, watched.
    stub('CDimmKeyTable::DestroyTable', 'dest', 1, 4)
    # CResFile scalar deleting dtor via each side's REAL planted vtable
    # (exe slot1 0x7898d0 / ours' ??_E thunk chain): flag 1, void.
    stub('CResFile::~CResFile', 'dt', 1, 4)
    # The array free (the CRT's free on both sides, imported in ours): one name
    # both sides, the allocator itself is not modeled.
    spec = {'name': 'operator_delete',
            'kind': 'code' if side == 'orig' else 'iat', 'addr': a['del'],
            'conv': 'cdecl', 'nargs': 1, 'pop': 0}
    m.add_stub(spec)

    # --- invisible substrate -------------------------------------------
    if side == 'ours':
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    **hide})

    return m


SETS = {
    # Nothing initialized, no array: zero calls, zero writes.
    'empty': dict(init=0, entries=[]),
    # Initialized, no array: only DestroyTable fires.
    'init-only': dict(init=1, entries=[]),
    # Not initialized, two slots (live CResFile* then NULL): dtor on
    # slot0, both slots zeroed, array freed, fields zeroed.
    'table-only': dict(init=0, entries=[True, False]),
    # Both arms: DestroyTable + dtor + free.
    'both': dict(init=1, entries=[True]),
    # m_bInitialized == 2 skips DestroyTable on BOTH sides (exact
    # compares) while the array teardown still runs.
    'init-not-true': dict(init=2, entries=[True]),
}
