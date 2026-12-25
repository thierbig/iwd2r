"""CBaldurChitin::SaveOptions -- differential emulation case (trace).

exe 0x425040 (void thiscall) vs ours ('map', '?SaveOptions@CBaldurChitin@@QAEXXZ').
The function writes 19..23 INI entries via WritePrivateProfileStringA
(section "Program Options" 0x8A6D64) plus, when fullscreen, a
SaveBitsPerPixel(vtable+0xB0) call, or, when windowed, a
GetWindowRect(hwnd, &rect) + m_ptScreen.x/y store pair.

DELIBERATE DEVIATION (compared, aligned): ours writes the Resolution value
from iwd2r::IniResolutionText() (src/CBaldurChitin.cpp NOTE block), the exe
formats CVideo::SCREENWIDTH (word at 0x8BA31C). The case aligns the two
INPUTS by planting SCREENWIDTH = 800 and ours' function-local static
std::string = SSO "800" (pre-seeded block returned by an ours-only
inline_ok stub of IniResolutionText -- the exe has no such call, and
stubbing skips the thread-safe static guard/TLS path in ours' IniResolution
0x878A40). Both RENDER lanes are dropped in the emu (exe: the Format stub
skips _vsnprintf internals; ours: the Assign stub below skips NewBuffer ->
malloc -- ours' compat CString::NewBuffer allocates through the unbound CRT
IAT slot 0x1040BB8, which no loader fills here). The WPPSA value arg for
this entry therefore compares "" == ""; the digit rendering itself diverges
only when the user scale != 1, which is out of scope here.

Stubs (per side where spelling differs):
- WritePrivateProfileStringA: exe IAT 0x847308 (stdcall pop 16) vs ours
  compat cdecl; all four args are char* and compared by content (arg_cstr),
  which absorbs per-side CString buffer and .rdata literal addresses.
- GetWindowRect: exe IAT 0x8474E0 vs ours compat; action 'store_point'
  writes (left, top) through the callee's rect pointer (stack arg 1), so
  the m_ptScreen stores carry identical bytes; the per-frame rect pointer
  itself is masked (arg_masks [None, 0]).
- CBaldurChitin::GetIniFileName: 'code' on both sides -- exe dispatches it
  21..23x through the receiver vtable (+0xA0) and once through planted
  g_pBaldurChitin; ours uses the same +0xA0 slot (disasm of ours' body
  0x490270: 28x call [eax+0xA0], 1x call [edx+0xB0]). Returns the planted
  ini_str block ("baldur.ini") on both sides; receiver masked.
- CBaldurChitin::SaveBitsPerPixel: 'code' on both sides (exe body 0x425680
  suppressed symmetrically; it would otherwise add its own INI write).
  The USHORT arg is compared at width 0xFFFF (exe pushes the word with a
  garbage high half).
- operator new/delete (exe 0x7FC95B / 0x7FC984 vs ours ??2@YAPAXI@Z /
  ??_V@YAXPAX@Z + 2-arg ??3@YAPAXI@Z) with bump_new/free so the CString
  Format buffers allocate at identical bump addresses; CString dtor stubbed
  on both sides (exe 0x7FCC1A).
- CChitin::GetWnd: real bodies stubbed both sides (c795700 shape), windowed
  arm only, rets [this + 0x78] -- the CChitin::cWnd subobject the real body
  returns ([ecx+0x78]). Both sides then inline GetSafeHwnd as [wnd+0x1c]
  (exe behind its test eax,eax guard, ours unguarded -- same instruction,
  no stub) and read the SAME planted m_hWnd 0x1234 at this+0x94.
- CString::Format seam (c43bf80 precedent): exe helper 0x7FAEE8 dives into
  statically-linked CRT _vsnprintf internals; stubbed both sides (ours
  ?FormatPrintf@CString@@AAAXPBDZZ). fmt literal content-compared ("%d"),
  value slot compared at natural width; the rendered-digits lane is
  dropped -- dest CString keeps its empty rep so WPPSA's value arg
  compares "" == "". inline_ok BOTH sides: at every entry except
  Resolution the exe's Format pairs with ours' FormatPrintf; at the
  Resolution entry only the exe calls it (ours calls Assign below), and
  that one-sided call is the deviation's render lane -- absorbed here, not
  silently elsewhere (every other Format call still pairs 1:1).
- CString::Assign (ours-only, inline_ok): ours' Resolution write does
  sString = IniResolutionText().c_str() -> Assign -> NewBuffer -> malloc
  through unbound IAT 0x1040BB8 (Task 183 unbound-CRT-IAT family). Stubbed
  to nothing, symmetric with the exe's dropped Format lane, so no compat
  allocation runs and the value arg stays "" both sides.

Live-asserted ours offsets (drift detection against the exe constants):
CChitin cWnd 0x78 / m_bFullscreen 0xE1 / m_ptScreen 0x108 / m_sFontName
0x2E8 / pActiveEngine 0x3C4 / field_1A0 / field_2F4 / cVideo 0x7EA;
CVideo m_nBpp 0 / m_bIs3dAccelerated 0x132 / field_13A 0x13A /
m_nBrightnessCorrection 0xA8 / m_nGammaCorrection 0xA9; nested
('cVideo','cVidBlitter') 0x7F2 with the five CVidBlitter bools at +0..+4;
nested ('pActiveEngine','pVidMode') 4; CInfGame m_cOptions 0x43EA;
CGameOptions volumes 0x18..0x28, translucent 0x34, tooltips 0x40,
subtitles 0x90, shaded 0xCE; both sides' REAL vtables carry
GetIniFileName at +0xA0 and SaveBitsPerPixel at +0xB0.

exe asserts (frozen literals): vtable 0x847F90 slots +0xA0 = 0x422DE0 and
+0xB0 = 0x425680; section literal 0x8A6D64 = "Program Options".

Note: the driver TSV lists exe size 263; the exe function body runs to
`ret` at 0x42567F (0x640 bytes) -- SaveOptions proper ends at 0x42567F and
0x425680 begins SaveBitsPerPixel.
"""

CASE = {
    'name': 'c425040',
    'short': 'CBaldurChitin::SaveOptions',
    'exe': 0x425040,
    'ours': ('map', '?SaveOptions@CBaldurChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,   # covers cVideo at +0x7EA and m_pObjectGame at +0x1C54
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'wppa_orig': 0x847308,  # WritePrivateProfileStringA IAT slot
        'wppa_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
        'gwr_orig': 0x8474E0,   # GetWindowRect IAT slot
        'gwr_ours': ('map', '?GetWindowRect@@YAHPAUHWND__@@PAURECT@@@Z'),
        'gif_orig': 0x422DE0,   # CBaldurChitin::GetIniFileName (vtable+0xA0)
        'gif_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'sbpp_orig': 0x425680,  # CBaldurChitin::SaveBitsPerPixel (vtable+0xB0)
        'sbpp_ours': ('map', '?SaveBitsPerPixel@CBaldurChitin@@UAEXG@Z'),
        'ires_ours': ('map', '?IniResolutionText@iwd2r@@YAABV?$basic_string@'
                           'DU?$char_traits@D@std@@V?$allocator@D@2@@std@@XZ'),
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete (1-arg)
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'del2_ours': ('map', '??3@YAXPAXI@Z'),  # ours 2-arg delete
        'ctd_orig': 0x7FCC1A,   # CString::~CString
        'ctd_ours': ('map', '??1CString@@QAE@XZ'),
        'fps_orig': 0x8BA318,   # CVideo::FPS (DWORD)
        'fps_ours': ('map', '?FPS@CVideo@@2IA'),
        'sw_orig': 0x8BA31C,    # CVideo::SCREENWIDTH (WORD)
        'sw_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'tup_orig': 0x8B9E48,   # CChitin::TIMER_UPDATES_PER_SECOND
        'tup_ours': ('map', '?TIMER_UPDATES_PER_SECOND@CChitin@@2IA'),
        'mn_orig': 0x8AE1DC,    # CSearchRequest::MAXNODES
        'mn_ours': ('map', '?MAXNODES@CSearchRequest@@2HA'),
        'mb_orig': 0x8F8E14,    # CGameAnimationType::MIRROR_BAM
        'mb_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
        'bi_orig': 0x8FB968,    # CVidMode::bInitialized
        'bi_ours': ('map', '?bInitialized@CVidMode@@2HA'),
        'gbc_orig': 0x8CF6DC,   # g_pBaldurChitin
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vt_orig': 0x847F90,    # exe CBaldurChitin vtable (live assert)
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'getwnd_orig': 0x78FDE0,  # CChitin::GetWnd (c795700/c79b100 precedent)
        'getwnd_ours': ('map', '?GetWnd@CChitin@@QAEPAVCWnd@@XZ'),
        'fmt_orig': 0x7FAEE8,   # CString::Format helper (c43bf80 seam)
        'fmt_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
        'assign_ours': ('map', '?Assign@CString@@AAEXPBDH@Z'),
    },
}

_BASE = dict(fs=1, binit=1, bpp=32, dbyte=1, sixteen=1, is3d=1, f13a=1,
             blit=[1, 0, 1, 0, 1], trans=1, subs=1, shaded=7, tips=99,
             music=40, sfx=50, voices=60, ambients=30, movie=70,
             fps=60, timer=30, maxnodes=2000, mirror=0, x=640, y=480)

SETS = {
    'clean': dict(_BASE),
    'windowed': {**_BASE, 'fs': 0},
    'noinit': {**_BASE, 'binit': 0},
    'win_noinit': {**_BASE, 'fs': 0, 'binit': 0, 'x': 1280, 'y': 1024},
    'bools': {**_BASE, 'bpp': 16, 'dbyte': 0, 'sixteen': 0, 'is3d': 0,
              'f13a': 0, 'blit': [0, 0, 0, 0, 0], 'trans': 0, 'subs': 0,
              'tips': 0, 'shaded': -3, 'mirror': 1,
              'music': 0, 'sfx': 0, 'voices': 0, 'ambients': 0, 'movie': 0},
    'max': {**_BASE, 'bpp': 24, 'shaded': 2147483647, 'tips': 999999,
            'movie': 255, 'fps': 120, 'timer': 90, 'maxnodes': 99999,
            'x': 1, 'y': -1},
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides -> identical raw addresses.
    this = blk_alloc(CASE['this_size'])
    game = blk_alloc(0x4500)   # CInfGame fixture; m_cOptions at +0x43EA
    vm = blk_alloc(0x100)      # CVidMode fixture
    ini_str = blk_alloc(0x20)
    fontbuf = blk_alloc(0x20)
    warp = blk_alloc(0x10)     # CWarp fixture; pVidMode at +4
    ires = blk_alloc(0x20)     # IniResolutionText static std::string (SSO)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('game', game, 0x4500, 'ref'), ('vm', vm, 0x100, 'ref'),
                 ('warp', warp, 0x10, 'ref')])

    def a(n):
        return addrs[n + ('_orig' if side == 'orig' else '_ours')]

    if side == 'orig':
        # exe's real vtable really is 0x847F90 with GetIniFileName at +0xA0
        # and SaveBitsPerPixel at +0xB0, and the section literal is what the
        # WPPSA stub will compare against.
        assert struct.unpack('<I', m.uc.mem_read(a('vt') + 0xA0,
                                                 4))[0] == a('gif')
        assert struct.unpack('<I', m.uc.mem_read(a('vt') + 0xB0,
                                                 4))[0] == a('sbpp')
        assert m.uc.mem_read(0x8A6D64, 16) == b'Program Options\x00'
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == 0x1C54
        ch = layout.our_offsets(pdb, 'CChitin')
        assert ch['cVideo'][0] == 0x7EA
        assert ch['cWnd'][0] == 0x78
        assert ch['m_bFullscreen'][0] == 0xE1
        assert ch['m_ptScreen'][0] == 0x108
        assert ch['m_sFontName'][0] == 0x2E8
        assert ch['pActiveEngine'][0] == 0x3C4
        assert ch['field_1A0'][0] == 0x1A0
        assert ch['field_2F4'][0] == 0x2F4
        vid = layout.our_offsets(pdb, 'CVideo')
        assert vid['m_nBpp'][0] == 0x0
        assert vid['m_bIs3dAccelerated'][0] == 0x132
        assert vid['field_13A'][0] == 0x13A
        assert layout.nested_offset(pdb, 'CChitin',
                                    ('cVideo', 'field_13A')) == 0x924
        assert layout.nested_offset(pdb, 'CChitin',
                                    ('cVideo', 'cVidBlitter')) == 0x7F2
        vmode = layout.our_offsets(pdb, 'CVidMode')
        assert vmode['m_nBrightnessCorrection'][0] == 0xA8
        assert vmode['m_nGammaCorrection'][0] == 0xA9
        vb = layout.our_offsets(pdb, 'CVidBlitter')
        assert vb['m_bSoftSrcKeyBltFast'][0] == 0x0
        assert vb['m_bSoftBltFast'][0] == 0x1
        assert vb['m_bSoftSrcKeyBlt'][0] == 0x2
        assert vb['m_bSoftBlt'][0] == 0x3
        assert vb['m_bSoftMirrorBlt'][0] == 0x4
        assert layout.our_offsets(pdb, 'CWarp')['pVidMode'][0] == 0x4
        inf = layout.our_offsets(pdb, 'CInfGame')
        assert inf['m_cOptions'][0] == 0x43EA
        go = layout.our_offsets(pdb, 'CGameOptions')
        assert go['m_nVolumeMusic'][0] == 0x18
        assert go['m_nVolumeSFX'][0] == 0x1C
        assert go['m_nVolumeVoices'][0] == 0x20
        assert go['m_nVolumeAmbients'][0] == 0x24
        assert go['m_nVolumeMovie'][0] == 0x28
        assert go['m_bTranslucentShadows'][0] == 0x34
        assert go['m_nTooltips'][0] == 0x40
        assert go['m_bDisplayMovieSubtitles'][0] == 0x90
        assert go['m_nShadedSelectionBox'][0] == 0xCE
        # ours' REAL vtable carries the same two slots as the exe's. MSVC
        # fills ours' slots with ILT jmp thunks, so accept either the body
        # address or a thunk that jumps to it.
        def slot_target(slot):
            tgt = struct.unpack('<I', m.uc.mem_read(a('vt') + slot,
                                                    4))[0]
            if tgt == a('gif' if slot == 0xA0 else 'sbpp'):
                return tgt
            op, rel = struct.unpack('<Bi', m.uc.mem_read(tgt, 5))
            assert op == 0xE9, hex(tgt)
            return tgt + 5 + rel
        assert slot_target(0xA0) == a('gif')
        assert slot_target(0xB0) == a('sbpp')

    # ---- receiver / fixture plants (identical addresses both sides) ----
    W = m.uc.mem_write
    # receiver vtable = the REAL per-side vtable (exe 0x847F90 body
    # addresses; ours ILT jmp thunks, both verified by the asserts above).
    # Planting a synthetic zero page here makes the exe's vtable dispatch
    # read slot 0 and fetch at eip=0.
    W(this + 0x00, struct.pack('<I', a('vt')))
    W(this + 0x94, struct.pack('<I', 0x1234))         # cWnd.m_hWnd (hwnd)
    W(this + 0xE1, bytes([inp['fs']]))                # m_bFullscreen
    W(this + 0x1A0, bytes([inp['dbyte']]))            # field_1A0
    W(this + 0x2E8, struct.pack('<I', fontbuf))       # m_sFontName.m_pchData
    W(this + 0x2F4, bytes([inp['sixteen']]))          # field_2F4
    W(this + 0x3C4, struct.pack('<I', warp))          # pActiveEngine
    W(this + 0x7EA, struct.pack('<H', inp['bpp']))    # cVideo.m_nBpp (WORD)
    W(this + 0x91C, bytes([inp['is3d']]))             # cVideo.m_bIs3dAccelerated
    W(this + 0x924, bytes([inp['f13a']]))             # cVideo.field_13A
    for i, b in enumerate(inp['blit']):
        W(this + 0x7F2 + i, bytes([b]))               # cVidBlitter bools x5
    W(this + 0x1C54, struct.pack('<I', game))         # m_pObjectGame
    W(fontbuf, b'Times New Roman\x00')
    W(warp + 4, struct.pack('<I', vm))                # CWarp::pVidMode
    W(ini_str, b'baldur.ini\x00')
    W(ires, b'800\x00' + b'\x00' * 13 + struct.pack('<QQ', 3, 15))

    go = game + 0x43EA
    W(go + 0x18, struct.pack('<i', inp['music']))
    W(go + 0x1C, struct.pack('<i', inp['sfx']))
    W(go + 0x20, struct.pack('<i', inp['voices']))
    W(go + 0x24, struct.pack('<i', inp['ambients']))
    W(go + 0x28, struct.pack('<i', inp['movie']))
    W(go + 0x34, bytes([inp['trans']]))
    W(go + 0x40, struct.pack('<i', inp['tips']))
    W(go + 0x90, struct.pack('<i', inp['subs']))
    W(go + 0xCE, struct.pack('<i', inp['shaded']))

    # ---- statics (per-side addresses, identical values) ----
    W(a('fps'), struct.pack('<I', inp['fps']))
    W(a('sw'), struct.pack('<H', 800))
    W(a('tup'), struct.pack('<I', inp['timer']))
    W(a('mn'), struct.pack('<I', inp['maxnodes']))
    W(a('mb'), struct.pack('<I', inp['mirror']))
    W(a('bi'), struct.pack('<I', inp['binit']))
    W(a('gbc'), struct.pack('<I', this))

    # ---- stubs ----
    m.add_stub({'name': 'WritePrivateProfileStringA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('wppa'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, True, True],
                'default': {'ret': 1}})
    m.add_stub({'name': 'GetWindowRect',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('gwr'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'arg_masks': [None, 0], 'action': 'store_point',
                'k': 1, 'x': inp['x'], 'y': inp['y'], 'ret': 1})
    m.add_stub({'name': 'GetIniFileName', 'kind': 'code', 'addr': a('gif'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': ini_str}})
    m.add_stub({'name': 'SaveBitsPerPixel', 'kind': 'code',
                'addr': a('sbpp'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [0, 0xFFFF], 'default': {'ret': 0}})
    if side == 'ours':
        # ours-only: IniResolutionText returns the pre-seeded SSO "800"
        # block; inline_ok absorbs the ours-only call in the sequence.
        m.add_stub({'name': 'IniResolutionText', 'kind': 'code',
                    'addr': a('ires'), 'conv': 'cdecl', 'nargs': 0,
                    'pop': 0, 'default': {'ret': ires}, 'inline_ok': True})
    m.add_stub({'name': 'operator_new', 'kind': 'code', 'addr': a('nw'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [None], 'action': 'bump_new'})
    m.add_stub({'name': 'operator_delete', 'kind': 'code', 'addr': a('del'),
                'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free',
                'inline_ok': True})
    m.add_stub({'name': 'CString_dtor', 'kind': 'code', 'addr': a('ctd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}, 'inline_ok': True})
    # CChitin::GetWnd at the real bodies (c795700 shape). SaveOptions uses it
    # only on the windowed arm. rets [this + 0x78] -- the cWnd subobject the
    # real body returns -- so the exe's null guard passes and BOTH sides'
    # inlined GetSafeHwnd ([wnd+0x1c], ours unguarded) read the planted
    # m_hWnd 0x1234 at this+0x94. The hwnd itself is masked at GetWindowRect
    # (arg_masks [None, 0]).
    m.add_stub({'name': 'CChitin::GetWnd', 'kind': 'code', 'addr': a('getwnd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'rets': [this + 0x78]})
    # Format seam (c43bf80 precedent): the exe's CString::Format helper
    # 0x7FAEE8 dives into statically-linked CRT _vsnprintf internals that
    # are unmapped in the emu. Stubbed on both sides -- stack arg0 is the
    # dest& (exe; VC6 varargs-member this-on-stack) / stack-passed this
    # (ours, same address), arg1 the fmt literal (content-compared "%d"
    # both sides), arg2 the value slot (compared at natural width). The
    # rendered-digits lane is dropped: the dest CString keeps its empty
    # rep, so WritePrivateProfileStringA's value arg compares "" == "".
    m.add_stub({'name': 'CString::Format', 'kind': 'code', 'addr': a('fmt'),
                'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                'arg_masks': [0, 0, None],
                'arg_cstr': [False, True, False],
                'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        # ours-only: Assign -> NewBuffer -> malloc(unbound IAT 0x1040BB8) is
        # unreachable in the emu; drop the write lane like the exe's Format
        # stub does (see the deviation note above).
        m.add_stub({'name': 'CString::Assign', 'kind': 'code',
                    'addr': a('assign'), 'conv': 'thiscall', 'nargs': 2,
                    'pop': 8, 'default': {'ret': 0}, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'operator_delete_2arg', 'kind': 'code',
                    'addr': a('del2'), 'conv': 'cdecl', 'nargs': 2,
                    'pop': 0, 'action': 'free', 'inline_ok': True})
    return m
