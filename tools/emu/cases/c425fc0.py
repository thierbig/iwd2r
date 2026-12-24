"""CBaldurChitin::OnMixerInitialize -- differential emulation case (trace).

exe 0x425FC0 (void thiscall) vs ours
('map', '?OnMixerInitialize@CBaldurChitin@@UAEXXZ').  The function counts the
non-"*" rows of music.2da (after C2DArray::Load), copies each song name into a
new[]'d buffer stored into the SONGS static array, resolves the music dir
through CAliasList::ResolveFileName + GetFileAttributesA, hands count+songs to
CSoundMixer::SetMusicSongs, loads SNDCHANN.2da for the per-channel volume
table, sets pan range, configures 21 CSoundChannels (SetType/SetVolumeInit),
re-enters itself on the chapter screen when pActiveEngine == m_pEngineChapter,
and frees the SONGS array.

Load is stubbed with a callable action that plants the grid pointer + width|
height dword through the RECEIVER the call actually passes (raw[0]), so no
exe-side stack layout is pinned; the resref name is zeroed at the argument so
the teardown operator!= guard reads an empty resref on both sides and skips
the CancelRequest block (exe g_pChitin 0x8CF6D8 deref, unreachable).

DELIBERATE DEVIATIONS (shaped, not compared):
- Free loop: ours frees all 100 SONGS slots flat (src/CBaldurChitin.cpp:2290
  NOTE "Original code is slightly different"); the exe walks the array until
  the first NULL slot.  delete[]/operator-delete stubs are inline_ok 'free'
  on both sides, so the free *pattern* is not compared; the SONGS *contents*
  still are (heap writes from bump_new + memcpy).
- delete[] spelling: exemption alloc_dealloc_mismatch in the evidence doc --
  ours calls ??_V@YAXPAX@Z where the exe vector-destructs; both funnel into
  a no-op free stub.  (Docs/evidence 425FC0.md lists three frees at
  0x426545/0x426569/0x42658d which actually sit in the neighbouring
  0x426500 function, not in this body -- prose fix noted for the report.)
- GetBuffer length arg: the sides push different lengths (exe push 1 at
  0x426158); masked (arg_masks [None, 0]) -- the buffer pointer the stub
  returns (ecx_deref) and the copied bytes still carry the semantics.
- SetMusicSongs' SONGS static pointer arg is per-side image (exe 0x8CF478 vs
  ours 0xED63F0): masked; the song COUNT arg and the replayed SONGS bytes
  carry the semantics.
- exe CString_Construct (0x7FCC88) has no resolvable ours counterpart
  ('map?' optional): inline_ok no-op; ours' real CString(LPCSTR) ctor is
  suppressed the same way (it would NewBuffer/malloc a heap chunk -- e.g.
  "hd0:\\music" at src/CBaldurChitin.cpp:2261 -- that the exe lane never
  makes).  The stub returns `this` because ours' call site pushes EAX
  straight as the const CString& argument (0x48f6c6).  The sFileName/
  sMusicPath CStrings converge through op=(CStr&) 'assign_ecx'
  (sFileName) and the ResolveFileName out-plant (sMusicPath.m_pchData =
  empty block).
- ours' compat CString heap is CRT-malloc/free via the api-ms-win-crt-heap
  IAT slots (NewBuffer 0x9087e0 / CString::Release 0x908840), not the C++
  operator new/delete the exe lane uses: ours-only inline_ok IAT stubs
  route both through the same bump arena the nw/del stubs use.
- ours' single-sided memcpy through IAT 0x1040A10 vs the exe's inline
  rep movsd: ours-side inline_ok 'copy' stub writes the same bytes at the
  same bump_new chunk address.

GetAt (ours 0x4699A0 body, exe inline) and the "*" compare helper
(ours 0x907EC0 inline strcmp, exe CRT strcmp) run REAL on both sides.

Stubs: C2DArray::Load (callable, counted), GetAtLong (ret 64 uniform),
SetType/SetVolumeInit (x21 each; receivers are the NULL entries of the
planted CSoundChannel** array -- never dereferenced), SetPanRange (0x400),
SetMusicPath, SetMusicSongs, ResolveFileName
(callable, ret 1, plants the empty-CString m_pchData through both stack
slots so the GetFileAttributesA arg converges), CScreenChapter::
OnMixerInitialize (Bart's lane: stub only, no edits; nargs=0 pop=0),
CString op=(CStr&) (counted assign_ecx deref), GetBuffer (ret ecx_deref),
ReleaseBuffer, operator new/new[] (bump_new), operator delete / delete[]
(inline_ok free), C2DArray dtor + CString dtor (inline_ok), CResRef
op=(LPCSTR)/ctor(LPCSTR) (inline_ok no-op -- their name stores are
superseded by the Load plant), GetFileAttributesA (IAT both sides, ret
FILE_ATTRIBUTE_DIRECTORY).

Live ours offsets: pActiveEngine 0x3C4 asserted via the build PDB
(c425040 precedent); m_pEngineChapter 0x1CA0 and the channel array 0x420
are exe-derived constants planted identically both sides (asserted where
the PDB exposes the member).
"""

CASE = {
    'name': 'c425fc0',
    'short': 'CBaldurChitin::OnMixerInitialize',
    'exe': 0x425FC0,
    'ours': ('map', '?OnMixerInitialize@CBaldurChitin@@UAEXXZ'),  # virtual
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,   # covers m_pEngineChapter 0x1CA0 and channels 0x420
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'load_orig': 0x402B70,  # C2DArray::Load(const CResRef&)
        'load_ours': ('map', '?Load@C2DArray@@QAEXABVCResRef@@@Z'),
        'gal_orig': 0x403440,   # C2DArray::GetAtLong(const CPoint&)
        'gal_ours': ('map', '?GetAtLong@C2DArray@@QBEHABVCPoint@@@Z'),
        'stype_orig': 0x7AAD10,  # CSoundChannel::SetType(int)
        'stype_ours': ('map', '?SetType@CSoundChannel@@QAEXH@Z'),
        'svi_orig': 0x7AAD60,   # CSoundChannel::SetVolumeInit(int)
        'svi_ours': ('map', '?SetVolumeInit@CSoundChannel@@QAEXH@Z'),
        'spr_orig': 0x7ABB40,   # CSoundMixer::SetPanRange(int)
        'spr_ours': ('map', '?SetPanRange@CSoundMixer@@QAEXH@Z'),
        'smp_orig': 0x7AC230,   # CSoundMixer::SetMusicPath(CString&)
        'smp_ours': ('map', '?SetMusicPath@CSoundMixer@@QAEXAAVCString@@@Z'),
        'sms_orig': 0x7AC320,   # CSoundMixer::SetMusicSongs(int, char**)
        'sms_ours': ('map', '?SetMusicSongs@CSoundMixer@@QAEHHPAPAD@Z'),
        'rfn_orig': 0x781AC0,   # CAliasList::ResolveFileName
        'rfn_ours': ('map', '?ResolveFileName@CAliasList@@QAEHABVCString@@AAV2@@Z'),
        'osc_orig': 0x5D4840,   # CScreenChapter::OnMixerInitialize (stub only)
        'osc_ours': ('map', '?OnMixerInitialize@CScreenChapter@@QAEXXZ'),
        'opcr_orig': 0x7FCD07,  # CString::operator=(const CString&)
        'opcr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'csc_orig': 0x7FCC88,   # exe CString_Construct (no ours counterpart)
        'csc_ours': ('map?', '??0CString@@QAE@XZ'),
        # ours' real CString(LPCSTR) ctor body (NewBuffer/malloc) must be
        # suppressed too or CString("hd0:\\music") allocates a heap chunk
        # the exe's stubbed CString_Construct lane never does
        'cscs_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctd_orig': 0x7FCC1A,   # CString::~CString
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'gb_orig': 0x7FCFFE,    # CString::GetBuffer(int)
        'gb_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'rb_orig': 0x7FD04D,    # CString::ReleaseBuffer(int)
        'rb_ours': ('map', '?ReleaseBuffer@CString@@QAEXH@Z'),
        'nw_orig': 0x7FC95B,    # operator new (exe scalar new == new[] for POD)
        'nw_ours': [('map', '??2@YAPAXI@Z'), ('map', '??_U@YAPAXI@Z')],
        'del_orig': 0x7FC984,   # operator delete (0x7E78DE vector loop: real)
        'del_ours': [('map', '??_V@YAXPAX@Z'), ('map', '??_V@YAXPAXI@Z'),
                     ('map', '??3@YAXPAXI@Z')],
        'cad_orig': 0x7B5370,   # C2DArray destructor
        'cad_ours': ('map', '??1C2DArray@@QAE@XZ'),
        'crr_op_orig': 0x78AD40,  # CResRef::operator=(LPCSTR) (2-push sret)
        'crr_op_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        'crr_ct_orig': 0x78A990,  # CResRef::CResRef(LPCSTR)
        'crr_ct_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'gfa_orig': 0x8472F0,   # GetFileAttributesA IAT slot (kind iat)
        'gfa_ours': ('map', '?GetFileAttributesA@@YAIPBD@Z'),  # compat impl
        'gbc_orig': 0x8CF6DC,   # g_pBaldurChitin
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'mcpy_ours': ('import', 'memcpy'),  # ours IAT slot (exe inlines it)
        # ours' compat CString heap: NewBuffer/Release go through the CRT
        # heap imports (exe lane has no such calls)
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
    },
}

SETS = {
    'two_songs': {},
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides -> identical raw addresses.
    this = blk_alloc(CASE['this_size'])
    grid = blk_alloc(12)       # tMusic grid: 3 cells, width 1 x height 3

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    def a(n):
        return addrs[n + ('_orig' if side == 'orig' else '_ours')]

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        assert ch['pActiveEngine'][0] == 0x3C4
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        for name, off in (('m_pEngineChapter', 0x1CA0),
                          ('m_cSoundChannels', 0x420),
                          ('cSoundChannels', 0x420)):
            if name in bc:
                assert bc[name][0] == off, name

    # ---- CStringData preseeds: [ptr-8] = length, ptr = data ----
    hA = m.preseed_heap(24, struct.pack('<I', 5) + b'\0' * 4 + b'music\0',
                        1) + 8
    hB = m.preseed_heap(28, struct.pack('<I', 8) + b'\0' * 4 + b'SNDCHANN\0',
                        1) + 8
    hC = m.preseed_heap(20, struct.pack('<I', 1) + b'\0' * 4 + b'*\0',
                        1) + 8
    hE = m.preseed_heap(16, struct.pack('<I', 0) + b'\0' * 4 + b'\0',
                        1) + 8    # empty CString data (ResolveFileName out)

    # ---- receiver / static plants (identical values both sides) ----
    W = m.uc.mem_write
    W(grid, struct.pack('<III', hA, hB, hC))
    W(this + 0x3C4, struct.pack('<I', this))    # pActiveEngine = this
    W(this + 0x1CA0, struct.pack('<I', this))   # m_pEngineChapter = this
    # m_cSoundChannels is a CSoundChannel** at +0x420 (exe derefs it at
    # 4262b4 before indexing 4262ba); plant a NULL-entry array -- the
    # stubbed SetType/SetVolumeInit never dereference their receiver.
    chs = m.preseed_heap(0x100, b'\0' * 0x100, 1)
    W(this + 0x420, struct.pack('<I', chs))
    W(a('gbc'), struct.pack('<I', this))        # g_pBaldurChitin = this

    # ---- C2DArray::Load: plant grid+dims through the live receiver ----
    load_calls = [0]

    def _load(mch, raw):
        # thiscall raw = [ecx, arg0] (ECX prepended by machine.py).
        recv = raw[0] if len(raw) >= 2 else None
        resref = raw[-1]
        load_calls[0] += 1
        if load_calls[0] == 1:
            # music.2da: grid at +0x18, width|height word pair at +0x20;
            # zero the resref name so the teardown != guard skips.
            mch.uc.mem_write(recv + 0x18, struct.pack('<I', grid))
            mch.uc.mem_write(recv + 0x20, struct.pack('<I', 0x00030001))
            mch.uc.mem_write(resref, b'\0\0\0\0')
        # second Load (SNDCHANN.2da): GetAtLong is stubbed, the grid is
        # never dereferenced -- nothing to plant.
        return 0, []

    # ---- ResolveFileName: plant the empty CString out-param ----
    def _rfn(mch, raw):
        # thiscall raw = [ecx, in (const CString&), out (CString&)];
        # plant the empty m_pchData through both so GetFileAttributesA's
        # path arg converges regardless of which slot each side reads.
        mch.uc.mem_write(raw[-1], struct.pack('<I', hE))
        mch.uc.mem_write(raw[-2], struct.pack('<I', hE))
        return 1, []

    # nargs counts STACK args only: the machine prepends ECX to `raw`
    # itself (machine.py _apply_stub), and pop is the callee-side byte
    # restore (VC6 thiscall pops its stack args; cdecl caller-clean).
    # Call-site push counts verified in /tmp/t219/425fc0.asm.
    m.add_stub({'name': 'C2DArray::Load', 'kind': 'code', 'addr': a('load'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': _load, 'default': {'ret': 0}})
    m.add_stub({'name': 'C2DArray::GetAtLong', 'kind': 'code',
                'addr': a('gal'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 64}})
    m.add_stub({'name': 'CSoundChannel::SetType', 'kind': 'code',
                'addr': a('stype'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundChannel::SetVolumeInit', 'kind': 'code',
                'addr': a('svi'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundMixer::SetPanRange', 'kind': 'code',
                'addr': a('spr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundMixer::SetMusicPath', 'kind': 'code',
                'addr': a('smp'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CSoundMixer::SetMusicSongs', 'kind': 'code',
                'addr': a('sms'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0], 'default': {'ret': 1}})
    m.add_stub({'name': 'CAliasList::ResolveFileName', 'kind': 'code',
                'addr': a('rfn'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': _rfn, 'default': {'ret': 1}})
    m.add_stub({'name': 'CScreenChapter::OnMixerInitialize', 'kind': 'code',
                'addr': a('osc'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(CStr&)', 'kind': 'code',
                'addr': a('opcr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'deref': True})
    # exe 0x7FCC88 = CString_Construct(this, LPCSTR) (1 push at 4261ab);
    # ours maps the 0-arg default ctor -- arity/pop must match each side's
    # own push count or ESP desyncs.  inline_ok both sides: ignored.
    m.add_stub({'name': 'CString_Construct', 'kind': 'code',
                'addr': a('csc'), 'conv': 'thiscall',
                'nargs': 1 if side == 'orig' else 0,
                'pop': 4 if side == 'orig' else 0,
                'arg_masks': [None, 0] if side == 'orig' else [0],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # ours' LPCSTR ctor: same 1-push shape as exe's CString_Construct;
        # inline_ok so the construction asymmetry (exe out-of-line helper
        # vs ours real ctor) is absorbed on both sides.  Must return `this`
        # (ctors return it in EAX) -- ours' call site pushes EAX straight
        # as the const CString& argument instead of a second lea
        # (0x48f6c6 push eax after the 0x48f6b9 ctor call), so a ret-0
        # stub turns ResolveFileName's arg into NULL.
        def _ctor_this(mch, raw):
            return raw[0], None
        m.add_stub({'name': 'CString::CString(LPCSTR)', 'kind': 'code',
                    'addr': a('cscs'), 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None, 0],
                    'action': _ctor_this, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('ctd'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': a('gb'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0], 'ret': 'ecx_deref'})
    m.add_stub({'name': 'CString::ReleaseBuffer', 'kind': 'code',
                'addr': a('rb'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    # multi-site: one stub per address (exe scalar new == new[] for POD;
    # ours splits scalar ??2@ and array ??_U@).  exe's vector-dtor helper
    # 0x7E78DE runs REAL -- it only loops over the stubbed scalar delete.
    for site in (a('nw') if isinstance(a('nw'), list) else [a('nw')]):
        m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': site,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'arg_masks': [None], 'action': 'bump_new'})
    for site in (a('del') if isinstance(a('del'), list) else [a('del')]):
        m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': site,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    # ours' compat CString heap is CRT-malloc, not the C++ operators:
    # NewBuffer 0x9087e0 allocates via the 'malloc' IAT slot and
    # CString::Release 0x908852 frees via 'free' -- leave those IAT
    # slots unstubbed and malloc returns garbage -> write fault.  exe
    # has no such lane (its CString allocs are the nw/del sites above),
    # so ours-only inline plumbing.
    if side == 'ours':
        m.add_stub({'name': 'malloc_ours', 'kind': 'iat',
                    'addr': a('malloc'), 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'action': 'bump_new', 'inline_ok': True})
        m.add_stub({'name': 'free_ours', 'kind': 'iat',
                    'addr': a('free'), 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [None],
                    'action': 'free', 'inline_ok': True})
    m.add_stub({'name': 'C2DArray::~C2DArray', 'kind': 'code',
                'addr': a('cad'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    # 2 pushes = sret (returns CResRef by value) + LPCSTR (425fe9 window).
    m.add_stub({'name': 'CResRef::operator=(LPCSTR)', 'kind': 'code',
                'addr': a('crr_op'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, 0, 0], 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CResRef::CResRef(LPCSTR)', 'kind': 'code',
                'addr': a('crr_ct'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'default': {'ret': 0},
                'inline_ok': True})
    # exe: real kernel32 import (patch the IAT slot; stdcall callee pops
    # 4).  ours: full compat implementation in iwd2r_platform:fs.obj
    # (hook the body directly) -- YA = cdecl, so the CALLER cleans and
    # the stub must pop 0 or ESP desyncs and the next sret call (ours'
    # real CString::Mid) writes through a shifted frame.
    m.add_stub({'name': 'GetFileAttributesA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gfa'), 'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0], 'default': {'ret': 0x10}})
    if side == 'ours':
        # ours-only: memcpy through IAT (exe inlines rep movsd); the copy
        # lands in the same bump_new chunk on both sides and is compared
        # through the heap write log, not here.
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': a('mcpy'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
