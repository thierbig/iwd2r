"""0x786DF0 CDimm::GetResObject(cResRef, nResType, bWarningIfMissing) --
key-table lookup + lazy CRes allocation.

exe 0x786DF0 (thiscall, 3 args, ret 0xc; complete); ours
src/CDimm.cpp:1629 (GetResObject, CRes*).  Walk (listing-verified):
FindKey on the embedded key table (`add ecx,0x24c` 0x786e01, call
CDimmKeyTable::FindKey 0x78b410 at 0x786e07 with the CResRef& passed
through); NULL -> `xor eax,eax; ret 0xc` 0x786e49.  Hit: if the entry's
pRes ([entry+8] 0x786e12) is set, only the refcount increments
(`inc word [entry+0x10]` 0x786e3d).  Otherwise the exe fetches the
Chitin singleton (`mov ecx,[0x8cf6d8]` 0x786e19) and allocates through
its vtable slot 15 (`call [eax+0x3c]` 0x786e22, arg nResType) --
0x8cf6d8 is g_pChitin: the only image dword 0x423210 lives at
0x847f90+0x3c, the CBaldurChitin vtable whose slot-15 target is
CBaldurChitin::AllocResObject (c423210 dissects that body), and ours'
?g_pChitin@@3PAVCChitin@@A is the same singleton.  The new CRes* is
stored into [entry+8] 0x786e27 BEFORE the NULL check (a failed alloc
poisons the slot and returns 0 on both sides), then CRes::SetID
0x77e630 0x786e32 with [entry+0xc], the back-link [CRes+0x10] = entry
0x786e3a (CRes::m_pDimmKeyTableEntry, live-checked ours-side), and the
refcount increment.

The vcall dispatches through REAL vtables planted in the fixture
singleton: exe CBaldurChitin vtable 0x847F90 (slot15 = 0x423210);
ours' ??_7CBaldurChitin@@6B@ resolves through the build map, slot15
pre-checked as the 0x42037e ILT thunk -> 0x48c4d0
(?AllocResObject@CBaldurChitin@@UAEPAVCRes@@H@Z) -- BOTH sides put
AllocResObject at slot 15, so slot placement itself is under test, not
assumed.  The real AllocResObject news a concrete CRes subclass with
ctor traffic (not runnable on a raw image -- c423210 stubs the same
ctor), so the case stubs it with the bump allocator: both sides get an
identical zeroed block whose only traffic is the recorded +0x10
back-link write.  CRes::SetID is non-virtual on both sides (exe direct
0x77e630; ours QAEX, not UAE) -- stubbed void.

Stubbed, forming the compared stream: CDimmKeyTable::FindKey on both
sides (returns the fixture entry, or NULL for the miss set), the
slot-15 AllocResObject, and CRes::SetID.  No UtilAssert in this body.

Sets: 'miss' (FindKey returns NULL: one call, return 0), 'cached'
(entry already holds a CRes*: refcount 5 -> 6, return it, no alloc),
'alloc-ok' (alloc 1022-path: SetID + back-link + refcount 0 -> 1),
'alloc-ok-alt' (different nResType/warning/nID through the same path),
'alloc-fail' (AllocResObject returns 0: slot poisoned with 0, no
SetID, refcount untouched, return 0).

Precedents: c782470/c7840E0 (CDimm this fixture, layout live-checks,
security cookie), c423210 (AllocResObject arm + bump_new stub),
0x786E90 (image-lane vtable dispatch through a real exe vtable).
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'fk': 0x78B410,     # CDimmKeyTable::FindKey(cResRef&, type, warn)
    'alloc': 0x423210,  # CBaldurChitin::AllocResObject (vtable slot15)
    'sid': 0x77E630,    # CRes::SetID
    'gp': 0x8CF6D8,     # g_pChitin singleton pointer (image .data)
    'vt': 0x847F90,     # CBaldurChitin vtable (slot15 = AllocResObject)
}

OURS = {
    'entcs': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'levcs': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'fk': ('map', '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@ABVCResRef@@HH@Z'),
    'alloc': ('map', '?AllocResObject@CBaldurChitin@@UAEPAVCRes@@H@Z'),
    'sid': ('map', '?SetID@CRes@@QAEXI@Z'),
    'gp': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'vt': ('map', '??_7CBaldurChitin@@6B@'),
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CDimm::GetResObject',
    'short': 'CDimm::GetResObject',
    'exe': 0x786DF0,
    'ours': 'CDimm::GetResObject',
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_cKeyTable',),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    # Live-check ours' offsets against the exe literals: key table base
    # `add ecx,0x24c` 0x786e01; the entry shape (resRef 8 bytes, pRes
    # +8 `mov eax,[esi+8]` 0x786e12, nID +0xc 0x786e2c, refcount word
    # +0x10 `inc word` 0x786e3d); the CRes back-link at +0x10
    # `mov [edx+0x10],esi` 0x786e3a.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        di = layout.our_offsets(pdb, 'CDimm')
        assert di['m_cKeyTable'][0] == 0x24C, di['m_cKeyTable']
        en = layout.our_offsets(pdb, 'CDimmKeyTableEntry')
        assert en['pRes'][0] == 8, en['pRes']
        assert en['nID'][0] == 0xC, en['nID']
        assert en['field_10'][0] == 0x10, en['field_10']
        cr = layout.our_offsets(pdb, 'CRes')
        assert cr['m_pDimmKeyTableEntry'][0] == 0x10, cr['m_pDimmKeyTableEntry']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    ref = blk_alloc(8)
    nt = blk_alloc(4)
    wt = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('cResRef', ref, 8, 'ref'), ('nResType', nt, 4, 'val'),
                 ('bWarningIfMissing', wt, 4, 'val')])
    m.uc.mem_write(ref, b'IWD2DATA')
    m.set_arg('nResType', 0, struct.pack('<i', inp['nType']))
    m.set_arg('bWarningIfMissing', 0, struct.pack('<I', inp['warn']))
    m.uc.mem_write(this + 0x24C, struct.pack('<I', 1))

    # Fixture entry (0x18: CResRef + pRes + nID + short + short + int).
    entry = 0
    if inp['hit']:
        entry = blk_alloc(0x18)
        m.uc.mem_write(entry + 0xC, struct.pack('<i', inp['nID']))
        m.uc.mem_write(entry + 0x10, struct.pack('<h', inp['count']))
        if inp['cached']:
            res = blk_alloc(0x18)
            m.uc.mem_write(entry + 8, struct.pack('<I', res))

    # The Chitin singleton: a planted object whose only read dword is
    # its vtable; the global pointer itself is an image-lane preset on
    # both sides.
    obj = blk_alloc(0x10)
    m.uc.mem_write(obj, struct.pack('<I', a['vt']))
    m.uc.mem_write(a['gp'], struct.pack('<I', obj))

    hide = {'inline_ok': True}

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched, scripted callees (the compared stream) ---------------
    # FindKey(this+0x24c, &cResRef, nResType, bWarn): returns the
    # fixture entry, or NULL for the miss set.
    stub('CDimmKeyTable::FindKey', 'fk', 3, 12,
         **({'ret': entry} if entry else {'ret': 0}))
    # Slot-15 AllocResObject: bump allocator returning an identical
    # zeroed block on both sides; the fail set pins the poisoned-slot
    # arm instead.
    if inp.get('alloc_fail'):
        stub('CBaldurChitin::AllocResObject', 'alloc', 1, 4, ret=0)
    else:
        stub('CBaldurChitin::AllocResObject', 'alloc', 1, 4,
             action='bump_new')
    # CRes::SetID(nID): void, non-virtual on both sides, watched.
    stub('CRes::SetID', 'sid', 1, 4)

    # --- invisible substrate -------------------------------------------
    if side == 'ours':
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    **hide})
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
    # FindKey misses: one call, return 0, nothing else.
    'miss': dict(hit=False, cached=False, count=0, nType=1022, warn=1,
                 nID=0, alloc_fail=False),
    # Entry already holds a CRes*: refcount 5 -> 6, return it, no
    # allocation traffic.
    'cached': dict(hit=True, cached=True, count=5, nType=1022, warn=1,
                   nID=0x2A, alloc_fail=False),
    # Lazy alloc through the singleton's slot 15: SetID, back-link,
    # refcount 0 -> 1.
    'alloc-ok': dict(hit=True, cached=False, count=0, nType=1022,
                     warn=1, nID=0x2A, alloc_fail=False),
    # Same path, different type/warning/id: recorded args differ.
    'alloc-ok-alt': dict(hit=True, cached=False, count=0, nType=1017,
                         warn=0, nID=0x2B, alloc_fail=False),
    # AllocResObject returns 0: [entry+8] poisoned with 0, no SetID,
    # refcount untouched, return 0.
    'alloc-fail': dict(hit=True, cached=False, count=0, nType=1022,
                       warn=1, nID=0x2A, alloc_fail=True),
}
