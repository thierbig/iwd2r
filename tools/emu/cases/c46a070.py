"""0x46A070 CGameArea::~CGameArea() -- CGameArea dtor -- LONG.

The exe dtor is: SEH frame, EnterCriticalSection(&g_pBaldurChitin->
m_pEngineWorld->field_106) (IAT 0x8472cc; chain reads [0x8cf6dc] then
[chitin+0x1c88] then +0x106), the mpSpawner virtual-delete guard
([esi+0xb12]), the m_bAreaLoaded ClearMarshal guard (byte [esi+0x1ef]
-> call 0x470960), DeleteCriticalSection(&this+0x1fc) (IAT 0x8472d0
via `mov edi,[0x8472d0]; call edi`), the list-manipulation counter
decrement ([esi+0x22c] guard, [esi+0x230]=0 when it hits 0),
DeleteCriticalSection(&this+0x214), LeaveCriticalSection, then the
compiler-generated member dtor sweep in reverse ctor order:
0x6a0c80 +0xaee / 0x7fcc1a +0xb0a / CStrings 0x7fb298 at
+0xaee,+0xaaa,+0xa8e,+0xa72,+0xa56,+0xa3a,+0xa1e,+0xa02,+0x9e6,+0x9ca,
+0x9ae,+0x992,+0x1d0 / 0x7a8e20 +0x920,+0x8bc / CVisibilityMap 0x551800
+0x860 / CSearchBitmap 0x547980 +0x76c / CInfinity 0x5cc710 +0x4cc /
CVidBitmap 0x47a7c0 +0x43c / 0x7b2db0 +0x31c,+0x25e, and the epilogue
restores fs:[0].  Ours (src/CGameArea.cpp:132, // 0x46A070,
??1CGameArea@@QAE@XZ) is the same body; ours' compiler emits the same
sweep out-of-line from ours' member dtors.

Planted state: this zero-filled except the counter +0x22c, the list-
manipulation thread id +0x230 and m_bAreaLoaded +0x1ef (all set
per-set) and every exe-swept CString's m_pchData.  The two CString
dtors gate their free paths on DIFFERENT predicates, so the plant is
per-side and shapes each onto its skip path:
- exe VC6 (0x7fb298): reads nRefs at pchData-8 (8-byte CStringData
  header); planted pch = hdr+8 with hdr nRefs = -1 (locked) skips
  InterlockedDecrement and the free entirely -- no stores.
- ours' compat (??1CString@@QAE@XZ -> Release, compat/mfc_string.cpp
  :55-61): IsShared() is `m_pchData == EmptyData()` -- NO nRefs gate;
  planted pch = EmptyData()'s return value (read out of the helper's
  imm32, no ours-side literal) skips std::free, leaving only the
  EmptyData back-store, an image address vptr_norm drops.
So neither side frees; the planted 0xB60 zeros let every guarded
member dtor (CVisibilityMap/CSearchBitmap/CInfinity/CVidBitmap/
CPtrList) fall straight through its null checks.

Deliberate shapes, NOT compared:
- The CS trio (Enter/Leave/DeleteCriticalSection) is stubbed no-op
  inline_ok both sides -- exe through its IAT slots 0x8472cc/0x8472c8/
  0x8472d0, ours through our import table -- kernel state we don't
  model; the CS fields stay at the planted zeros.
- Exe VC6 CString kernel traffic (lstrlenA IAT 0x84713c 'strlen',
  COW interlocked pair 0x847138/0x847140) is bound orig-only
  inline_ok (precedent c465d50: slot 0x84713c's on-disk bound value
  0x4a373c is a wild target); ours' compat CString uses plain
  refcount + CRT strlen and has none of these.
- With the skip-path plants above, the exe dtor leaves the CStrings
  untouched while ours' Release() stores EmptyData() back into the
  member; that store's value is an image address, so vptr_norm drops
  it (ours' compiler-emitted vtable stores in the same sweep are
  dropped the same way).
- The mpSpawner delete path is planted 0 on both sides and therefore
  not exercised: mpSpawner is a virtual call into a spawner object we
  don't build here (the arm's SHAPE is verified at source level: ours'
  CSpawnFile declares `~CSpawnFile() override`, src/CSpawn.h:282, so
  ours' `delete mpSpawner` dispatches through the vtable deleting-dtor
  just like the exe's `push 1; call [edx+4]`, and the source null-
  stores after, src/CGameArea.cpp:141-144).  The guard itself runs and
  its state read (dword +0xb12) is compared through the shared plant.
- The m_bAreaLoaded ClearMarshal arm IS driven by set cnt-1-cm (byte
  +0x1ef = 1) with the callee stubbed no-op SYMMETRICALLY and compared
  (exe 0x470960 entry hook, ours ?ClearMarshal@CGameArea@@QAEXXZ
  through the map): the compared record proves ours' dtor makes the
  call with the same receiver; ClearMarshal's BODY is row 0x470960's
  own case (tools/emu/cases/c470960.py) and stays out of scope here.
- Ours-side operator delete / delete[] map binds are registered as
  void inline_ok insurance for ours' member dtor traffic; on the
  planted state neither side reaches a free.
- CSound::~CSound (exe 0x7A8E20 -- the +0x8bc m_sndAmbientDay /
  +0x920 m_sndAmbientNight members, docs/evidence/427EA0.md): the exe
  dtor reads the MFC module-state global 0x9060ec, which is only set
  up by MFC framework init that never runs under emu -- READ_UNMAPPED.
  Stubbed no-op void inline_ok SYMMETRICALLY on both sides (ours
  ??1CSound@@UAE@XZ through the map), so the CSound internals are
  not compared here; the member fields stay at the planted zeros and
  the sweep CALLS themselves remain visible in the compared flow.
- CGameAreaNotes::~CGameAreaNotes (exe 0x47A7C0, the +0x43c
  m_cGameAreaNotes member, src/CGameArea.h:297 -- earlier drafts of
  the c469b60 fixture misattributed this slot to CVidBitmap; ours'
  CVidBitmap::~CVidBitmap is empty and 0x7B2DB0 is a different slot).
  The dtor body needs g_pBaldurChitin->m_pEngineMap->GetManager()->
  GetPanel(2) plus CUIPanel/CUIControl plumbing (exe calls virtual
  slot 0xcc then 0x4d4000); a faithful plant would need a full
  CScreenMap vtable pocket and panel objects.  Stubbed no-op void
  inline_ok SYMMETRICALLY on both sides (ours
  ??1CGameAreaNotes@@QAE@XZ through the map, 0x53a830) -- its
  internals are not compared here; on the planted zeros its own array
  and list guards fall through on both sides.
"""
import struct

CASE = {
    'name': 'CGameArea::~CGameArea',
    'short': 'CGameArea dtor: CS pair + counter dec + member dtor sweep',
    'exe': 0x46A070,
    'ours': ('map', '??1CGameArea@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0xB60,
    'members': (),
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
        'memmove_ours': ('import', 'memmove'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'del3_ours': ('map', '??3@YAXPAXI@Z'),
        'delv_ours': ('map', '??_V@YAXPAX@Z'),
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'dcs_ours': ('map', '?DeleteCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'snd_orig': 0x7A8E20,
        'snd_ours': ('map', '??1CSound@@UAE@XZ'),
        'notes_orig': 0x47A7C0,
        'notes_ours': ('map', '??1CGameAreaNotes@@QAE@XZ'),
        'empty_ours': ('map', '?EmptyData@?A0x65747f18@@YAPADXZ'),
        'free_ours': ('import', 'free'),
        'cm_orig': 0x470960,
        'cm_ours': ('map', '?ClearMarshal@CGameArea@@QAEXXZ'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'sets': [],
}

# exe-swept CString members (m_pchData at offset 0 of each CString) plus
# the +0xb0a sub-object the exe dtor tears down through 0x7fcc1a.
CSTR_OFFS = (0x1D0, 0x992, 0x9AE, 0x9CA, 0x9E6, 0xA02, 0xA1E, 0xA3A,
             0xA56, 0xA72, 0xA8E, 0xAAA, 0xAEE, 0xB0A)


def _s(cnt, tid=0, cm=0):
    return {'cnt': cnt, 'tid': tid, 'cm': cm}


SETS = {
    'cnt-0': _s(0x00),
    'cnt-1': _s(0x01),
    # tid sets: +0x230 planted NONZERO so the ==0 store is visible --
    # with the zero-fill the store writes 0 over 0 in every set and a
    # build of ours that DROPPED the m_ListManipulationThreadId = 0
    # statement would still come out EQUAL; both sets end at counter 0
    # (cnt-0-tid never decrements, cnt-1-tid decrements 1 -> 0) so the
    # exe's `mov [esi+0x230],0x0` (0x46a114) fires in both and the
    # final state must show the planted id wiped on both sides.
    'cnt-0-tid': _s(0x00, tid=0x534E5101),
    'cnt-1-tid': _s(0x01, tid=0x534E5102),
    # cm set: m_bAreaLoaded = 1 drives the ClearMarshal call
    # (0x46a0d3 -> 0x46a0d6) that the zero-fill arm never reaches.
    'cnt-1-cm': _s(0x01, cm=1),
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'ours':
        ew_off = layout.our_offsets(pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
        assert ew_off == 0x1C88, hex(ew_off)
        cs_off = layout.our_offsets(pdb, 'CScreenWorld')['field_106'][0]
        assert cs_off == 0x106, hex(cs_off)
    else:
        ew_off = 0x1C88  # exe *(chitin+0x1c88) = m_pEngineWorld
        cs_off = 0x106   # exe *(engine+0x106) = field_106 CRITICAL_SECTION

    # -- g_pBaldurChitin -> m_pEngineWorld -> field_106 (the CRITICAL_
    # SECTION the body enters/leaves; content is kernel state, stubbed)
    ch = blk_alloc(0x2000)
    ew = blk_alloc(0x200)
    cs = blk_alloc(0x40)
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', ch))
    m.uc.mem_write(ch + ew_off, struct.pack('<I', ew))
    m.uc.mem_write(ew + cs_off, struct.pack('<I', cs))

    # -- this: zero-filled (every guarded dtor falls through its null
    # checks), counter per-set, every swept CString planted so its dtor
    # skips both sides' free paths (see docstring: exe gates on
    # nRefs==-1, ours' compat gates on m_pchData == EmptyData())
    m.uc.mem_write(this, b'\x00' * CASE['this_size'])
    m.uc.mem_write(this + 0x22C, struct.pack('<I', inp['cnt']))
    m.uc.mem_write(this + 0x230, struct.pack('<I', inp['tid']))
    m.uc.mem_write(this + 0x1EF, struct.pack('<B', inp['cm']))
    if side == 'ours':
        # EmptyData() is a two-instruction helper returning a data
        # address with no map symbol of its own; read the imm32 out of
        # its `mov eax, imm32` so the fixture pins no ours-side literal.
        pch = struct.unpack(
            '<I', m.uc.mem_read(addrs['empty_ours'] + 1, 4))[0]
        assert pch, 'EmptyData immediate unreadable'
    else:
        hdr = blk_alloc(0x20)
        m.uc.mem_write(hdr, struct.pack('<i', -1))
        pch = hdr + 8
    for off in CSTR_OFFS:
        m.uc.mem_write(this + off, struct.pack('<I', pch))

    def stub(name, addr, conv, nargs, pop, kind='iat', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # member-dtor carve-outs, SYMMETRIC (see docstring): exe VC6/MFC
    # internals and deep engine-panel plumbing are not comparable under
    # emu; the sweep CALLS stay visible, the bodies do not.
    stub('CSound::~CSound', addrs['snd_' + side], 'thiscall', 0, 0,
         kind='code', inline_ok=True, default={'ret': 0})
    stub('CGameAreaNotes::~CGameAreaNotes', addrs['notes_' + side],
         'thiscall', 0, 0, kind='code', inline_ok=True,
         default={'ret': 0})
    # ClearMarshal: stubbed no-op but NOT inline_ok -- its compared
    # call record is the proof that ours' dtor makes the call when
    # m_bAreaLoaded != 0 (set cnt-1-cm); unreached in the other sets.
    stub('CGameArea::ClearMarshal', addrs['cm_' + side], 'thiscall', 0,
         0, kind='code', default={'ret': 0})

    if side == 'orig':
        # exe IAT CS trio + VC6 CString kernel internals (orig-only,
        # inline_ok; see docstring; c465d50 precedent for 0x84713c)
        stub('EnterCriticalSection', 0x8472CC, 'stdcall', 1, 4,
             inline_ok=True, default={'ret': 0})  # lint: ok
        stub('LeaveCriticalSection', 0x8472C8, 'stdcall', 1, 4,
             inline_ok=True, default={'ret': 0})  # lint: ok
        stub('DeleteCriticalSection', 0x8472D0, 'stdcall', 1, 4,
             inline_ok=True, default={'ret': 0})  # lint: ok
        stub('lstrlenA', 0x84713C, 'stdcall', 1, 4,
             inline_ok=True, action='strlen')  # lint: ok
        stub('InterlockedIncrement', 0x847138, 'stdcall', 1, 4,
             inline_ok=True, action='interlocked_inc')  # lint: ok
        stub('InterlockedDecrement', 0x847140, 'stdcall', 1, 4,
             inline_ok=True, default={'ret': 1})  # lint: ok
    else:
        # ours: the compiler binds CS calls DIRECTLY to our statically
        # linked platform shims (iwd2r_platform:threads.obj -- no IAT
        # hop), so hook the shim bodies (kind 'code', c787ba0 pattern);
        # CRT memory traffic inline_ok with real writes recorded; void
        # delete insurance binds.
        stub('EnterCriticalSection', addrs['ecs_ours'], 'cdecl', 1, 0,
             kind='code', inline_ok=True, default={'ret': 0})
        stub('LeaveCriticalSection', addrs['lcs_ours'], 'cdecl', 1, 0,
             kind='code', inline_ok=True, default={'ret': 0})
        stub('DeleteCriticalSection', addrs['dcs_ours'], 'cdecl', 1, 0,
             kind='code', inline_ok=True, default={'ret': 0})
        stub('memcpy', addrs['memcpy_ours'], 'cdecl', 3, 0,
             action='copy', inline_ok=True)
        stub('memset', addrs['memset_ours'], 'cdecl', 3, 0,
             action='fill', inline_ok=True)
        stub('memmove', addrs['memmove_ours'], 'cdecl', 3, 0,
             action='copy', inline_ok=True)
        stub('@__security_check_cookie@4', addrs['secchk_ours'],
             'cdecl', 0, 0, kind='code', inline_ok=True, keep_eax=True)
        stub('operator delete', addrs['del3_ours'], 'cdecl', 2, 0,
             kind='code', inline_ok=True, default={'ret': 0})
        stub('operator delete[]', addrs['delv_ours'], 'cdecl', 1, 0,
             kind='code', inline_ok=True, default={'ret': 0})
        # std::free no-op insurance: CString dtors of CStrings embedded
        # INSIDE swept sub-objects (offsets not in the CSTR_OFFS plant)
        # see the zero-fill's m_pchData = 0 and take Release's free
        # path through the unbound free IAT.  A real CGameArea ctor
        # never leaves an embedded CString at pch = 0, so this covers
        # the fixture artifact only; reachable frees are modeled above.
        stub('free', addrs['free_ours'], 'cdecl', 1, 0,
             inline_ok=True, default={'ret': 0})

    return m
