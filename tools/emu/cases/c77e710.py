"""0x77E710 CResWave::~CResWave -- CRes teardown: restore the CResWave
vtable, zero m_nResSizeActual, Dump through the live Chitin's cDimm,
then tear down the CCriticalSection member at CRes+0x20.

exe 0x77E710 (thiscall, base virtual dtor, `ret`; complete).  Walk
(listing-verified): SEH frame (0x77e710-0x77e71e, TIB lane dropped);
`mov [esi],0x85da70` 0x77e72d restores the CResWave vtable;
`mov dword [esi+0x1c],0` 0x77e733 clears m_nResSizeActual (CRes,
live-checked ours-side == 0x1c); g_pChitin `[0x8cf6d8]` 0x77e73a;
CDimm::Dump(this,1,0) thiscall 0x785c10 at 0x77e752 (ecx =
chitin+0x542, `ret 0xc` verified at 0x785e08) -- fixture plants a fake
chitin blk into BOTH sides' own g_pChitin slot (c4282c0 idiom).  The
member teardown at CRes+0x20 (CCriticalSection, 32 bytes): the exe
INLINES ~CCriticalSection's body -- `mov [esi],0x848218` 0x77e762
(CCriticalSection vtable), DeleteCriticalSection(&this+0x28) through
IAT 0x8472d0 0x77e769 -- then calls ~CSyncObject 0x7e6c89 at
0x77e771: `mov [esi],0x85fc44` (CSyncObject vtable) and, only when the
HANDLE at +4 is non-NULL, CloseHandle through IAT 0x847320 and
`and [esi+4],0`.

Compat divergence BY DESIGN (compat/mfc_sync.h, NOT driven here): ours'
CCriticalSection keeps only {vptr, heap std::recursive_mutex* at +4,
24 reserved bytes at +8}; its dtor deletes the heap mutex (sized
operator delete ??3@YAXPAXI@Z, a NULL pointer skipping the free) and
ours' `~CSyncObject() = default` never touches CloseHandle -- the exe's
CRITICAL_SECTION delete and the HANDLE close have no ours-side call at
all.  Both leaves are therefore stubbed inline_ok (excluded from the
strict calls lane): exe-side DeleteCriticalSection/CloseHandle IAT
stubs, ours-side sized-operator-delete.  With the +4 slot NULL (all
sets) neither side even fires its leaf, and the compared stream is
identical: Dump call + the vtable stores (normalized via vptr_norm --
exe stores 0x85da70 at [this] / 0x848218 at [this+0x20] /
0x85fc44 at [this+0x20], ours' compiled chain stores its own
??_7CResWave@@6B@ / ??_7CRes@@6B@ / ??_7CCriticalSection@@6B@
immediates, three at [this+0] because ours' two-entry MSVC dtor
(??1CResWave stores the vtable then jmps the shared body at
0x40e098, disasm-verified) re-stores per level where the exe
inlines ~CRes wholesale).  Store COUNT differs (exe 4 writes, ours
5), so the verdict is EQUAL(state): final states equal after
normalization, sequences differ -- the Task 124 dtor-row precedent.

Sets: 'plain' (zeroed CResWave, chitin planted), 'dirty-size'
(m_nResSizeActual 0x1234 -> the zero store is real), 'dirty-sect'
(CRITICAL_SECTION footprint at +0x28 filled 0x11 -- DeleteCriticalSection's
arg token unchanged), 'chitin-null' (g_pChitin NULL: Dump gets raw
ecx 0x542 on both sides).

Precedents: c787CE0 (dtor stub shapes, watched Dump, ours-only
security cookie), c4282c0 (fake-chitin g_pChitin plant), machine.py
run_case vptr_norm (own-image-span store values zeroed in
this/heap lanes -- "was a vptr stored, and at which offset").
"""

import struct
from pathlib import Path

# Frozen exe-side addresses (listing-verified; the exe image never
# changes).  Ours resolves live through the build map by symbol.
EXE = {
    'dump': 0x785C10,    # CDimm::Dump(CRes*, int, int) thiscall ret 0xc
    'dcs': 0x8472D0,     # DeleteCriticalSection IAT slot
    'ch': 0x847320,      # CloseHandle IAT slot (~CSyncObject, only if handle)
    'gchitin': 0x8CF6D8,  # g_pChitin
    'cvt': 0x85DA70,     # CResWave vtable
    'csvt': 0x848218,    # CCriticalSection vtable (inlined member dtor)
    'svt': 0x85FC44,     # CSyncObject vtable (~CSyncObject 0x7e6c89)
}

OURS = {
    'dump': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
    'gchitin': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'cvt': ('map', '??_7CResWave@@6B@'),
    'csvt': ('map', '??_7CCriticalSection@@6B@'),
    'svt': ('map', '??_7CSyncObject@@6B@'),
    'del': ('map', '??3@YAXPAXI@Z'),  # sized operator delete (mutex free)
    'sec': ('map', '@__security_check_cookie@4'),
}

CASE = {
    'name': 'CResWave::~CResWave',
    'short': 'CResWave::~CResWave',
    'exe': 0x77E710,
    'ours': 'CResWave::~CResWave',
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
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

    # Live-check ours against the exe literals: m_nResSizeActual
    # `[esi+0x1c]` 0x77e733 and the cDimm member offset `lea
    # ecx,[eax+0x542]` 0x77e744.
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cr = layout.our_offsets(pdb, 'CRes')
        assert cr['m_nResSizeActual'][0] == 0x1C, cr['m_nResSizeActual']
        cc = layout.our_offsets(pdb, 'CChitin')
        assert cc['cDimm'][0] == 0x542, cc['cDimm']

    this = blk_alloc(0x68)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, 0x68, [])

    # Fake chitin blk planted into each side's own g_pChitin slot
    # (pre-start, unrecorded -- c4282c0 idiom); Dump's stub never
    # dereferences it.
    chitin = blk_alloc(0x2000)
    m.uc.mem_write(a['gchitin'],
                   struct.pack('<I', 0 if inp['chitin_null'] else chitin))

    if inp['dirty_size']:
        m.set_this(0x1C, struct.pack('<I', 0x1234))
    if inp['dirty_sect']:
        m.set_this(0x28, b'\x11' * 24)  # CRITICAL_SECTION footprint

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # --- watched callees (the compared stream) --------------------------
    # CDimm::Dump(this, 1, 0); return discarded (its real body walks
    # live Chitin lists, out of fixture reach).
    stub('CDimm::Dump', 'dump', 3, 12)

    # --- invisible substrate (one-sided compat leaves, inline_ok) ------
    if side == 'orig':
        # Exe-only: the inlined ~CCriticalSection's section delete and
        # ~CSyncObject's handle close.  With a NULL HANDLE at +4 the
        # CloseHandle branch is not even taken.
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': a['dcs'], 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 1}, 'inline_ok': True})
        m.add_stub({'name': 'CloseHandle', 'kind': 'iat',
                    'addr': a['ch'], 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'default': {'ret': 1}, 'inline_ok': True})
    else:
        # Ours-only: ~CCriticalSection frees the heap recursive_mutex
        # through sized operator delete; the fixture's NULL m_pvMutex
        # skips it entirely, and its real free() stays unvisited.
        m.add_stub({'name': 'operator delete (sized)', 'kind': 'code',
                    'addr': a['del'], 'conv': 'cdecl', 'nargs': 2,
                    'pop': 8, 'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': a['sec'], 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': 0}, 'keep_eax': True,
                    'inline_ok': True})

    return m


SETS = {
    # Zeroed CResWave, chitin planted: vtable restore + zero store +
    # Dump + member teardown stores.
    'plain': dict(dirty_size=False, dirty_sect=False, chitin_null=False),
    # m_nResSizeActual pre-dirty: the `[esi+0x1c]=0` store is proven.
    'dirty-size': dict(dirty_size=True, dirty_sect=False,
                       chitin_null=False),
    # CRITICAL_SECTION footprint dirty: DeleteCriticalSection's arg
    # (this+0x28) token unchanged, nothing reads the bytes.
    'dirty-sect': dict(dirty_size=False, dirty_sect=True,
                       chitin_null=False),
    # g_pChitin NULL: the Dump call carries raw ecx 0x542 on both sides.
    'chitin-null': dict(dirty_size=False, dirty_sect=False,
                        chitin_null=True),
}
