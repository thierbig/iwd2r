"""0x424D90 CBaldurChitin::LoadOptions -- INI option loader (void thiscall).

Reads 14 values from [Program Options] via GetPrivateProfileIntA against
GetIniFileName() and scatters them: m_cOptions fields through the inlined
GetOptions pointer (exe: mov edi,[esi+0x1c54]; add edi,0x43ea at
0x424d97-0x424d9d; ours calls the real out-of-line GetOptions, both give
game+0x43EA), CVidMode gamma/brightness bytes through
cVideo.m_pVidModes[0], cVideo.field_13A, the CVidCell::TRANSLUCENT_SHADOWS_ON
and CGameAnimationType::MIRROR_BAM image statics, and g_pChitin->field_1C4C.

Method: GetIniFileName is stubbed BOTH sides at its real entry (exe vtable
slot +0xA0 = 0x422DE0, asserted live against the 0x847F90 vtable; ours map
symbol) returning a shared planted "baldur.ini" block, so the exe's 14
vtable dispatches and ours' 14 virtual calls record identically.
GetPrivateProfileIntA is stubbed per side (exe kind 'iat' over the 0x847310
IAT slot -- LoadOptions caches it in ebx at 0x424da9 and calls ebx 14
times; ours kind 'code' over the compat direct cdecl body) with
arg_cstr on section/key/filename (exe .rdata literals vs ours' literals,
content-compared) and a 14-value ret script per set.  CInfGame::
ApplyVolumeSliders is stubbed both sides (exe 0x5C0EA0 stdcall, byte TRUE).

Clamp shapes exercised per set: tooltips unsigned >99 (cmp 0x63 / jbe at
0x424de7) with the INT_MAX keep; volumes unsigned >100 (cmp ebp=0x64 / jbe,
movie re-clamps to 0x55 not 100); gamma/brightness signed full-int
(test/jl + cmp 5 / 0x28 / jle, byte store at the end); shaded full-dword
!=0 && !=1 (test/cmp 1, store at 0x424f95).  ours needed three fixes to
match (UINT tooltips compare, int gamma/brightness locals -- see below);
the volume clamps were already unsigned through the DWORD fields.

Blocks (identical allocation order both sides, bump discipline): receiver
chitin page (this), the CInfGame fixture and CVidMode fixture registered
as arg blocks ('game'/'vm' -- their runtime writes replay into
final-state), a vtable page and the ini filename block as raw 'other'
blocks (never written at runtime).  Plants: this+0 = vtable page,
this+0x1C54 = game (ours offset asserted live), this+0x938 = vm (ours
nested offset cVideo+0x7EA / m_pVidModes+0x14E asserted live -- exe
0x7EA+0x13A = 0x924 for the field_13A store and 0x7EA+0x14E = 0x938),
g_pBaldurChitin/g_pChitin = this, MIRROR_BAM = 7 (exe reads it as the
call-6 default at 0x424e8e).

Verdicts: EQUAL(state) -- the two static stores (exe 0x8BAC8C at
0x424ddd / 0x8F8E14 at 0x424ea2) are per-image writes, so the write
sequences differ on the image lane while final state, calls and the void
return compare byte-for-byte; the CASE 'image' watches prove both statics
land byte-identical.
"""

CASE = {
    'name': 'c424d90',
    'short': 'CBaldurChitin::LoadOptions',
    'exe': 0x424D90,
    'ours': ('map', '?LoadOptions@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x1D00,   # covers the field_13A store at +0x924 and the
                           # single-media store at +0x1C4C
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'image': [
        {'name': 'TRANSLUCENT_SHADOWS_ON', 'orig': 0x8BAC8C,
         'ours': ('map', '?TRANSLUCENT_SHADOWS_ON@CVidCell@@2HA'), 'size': 4},
        {'name': 'MIRROR_BAM', 'orig': 0x8F8E14,
         'ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'), 'size': 4},
    ],
    'extra': {
        'gppi_orig': 0x847310,   # GPPI IAT slot (ebx-cached by the exe)
        'gppi_ours': ('map', '?GetPrivateProfileIntA@@YAIPBD0H0@Z'),
        'gif_orig': 0x422DE0,    # CBaldurChitin::GetIniFileName (vtable+0xA0)
        'gif_ours': ('map', '?GetIniFileName@CBaldurChitin@@UAEPBDXZ'),
        'avs_orig': 0x5C0EA0,    # CInfGame::ApplyVolumeSliders
        'avs_ours': ('map', '?ApplyVolumeSliders@CInfGame@@QAEXE@Z'),
        'gbc_orig': 0x8CF6DC,    # g_pBaldurChitin
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gch_orig': 0x8CF6D8,    # g_pChitin
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'tso_orig': 0x8BAC8C,
        'tso_ours': ('map', '?TRANSLUCENT_SHADOWS_ON@CVidCell@@2HA'),
        'mb_orig': 0x8F8E14,
        'mb_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
        'vt_orig': 0x847F90,     # exe CBaldurChitin vtable (live assert)
    },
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
    vpage = blk_alloc(0x100)   # synthetic vtable (slot +0xA0 used)
    ini_str = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('game', game, 0x4500, 'ref'), ('vm', vm, 0x100, 'ref')])

    if side == 'orig':
        # exe vtable slot +0xA0 really is GetIniFileName, and the section
        # literal really is "Program Options".
        assert struct.unpack('<I', m.uc.mem_read(addrs['vt_orig'] + 0xA0,
                                                 4))[0] == addrs['gif_orig']
        assert m.uc.mem_read(0x8A6D64, 16) == b'Program Options\x00'
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == 0x1C54
        ch = layout.our_offsets(pdb, 'CChitin')
        assert ch['cVideo'][0] == 0x7EA
        assert ch['field_1C4C'][0] == 0x1C4C
        vid = layout.our_offsets(pdb, 'CVideo')
        assert vid['field_13A'][0] == 0x13A
        assert vid['m_pVidModes'][0] == 0x14E
        assert layout.nested_offset(pdb, 'CChitin',
                                    ('cVideo', 'field_13A')) == 0x924
        assert layout.nested_offset(pdb, 'CChitin',
                                    ('cVideo', 'm_pVidModes')) == 0x938
        assert layout.our_offsets(pdb, 'CInfGame')['m_cOptions'][0] == 0x43EA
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
        vmode = layout.our_offsets(pdb, 'CVidMode')
        assert vmode['m_nBrightnessCorrection'][0] == 0xA8
        assert vmode['m_nGammaCorrection'][0] == 0xA9

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(this + 0, struct.pack('<I', vpage))
    m.uc.mem_write(this + 0x1C54, struct.pack('<I', game))
    m.uc.mem_write(this + 0x938, struct.pack('<I', vm))
    m.uc.mem_write(vpage + 0xA0, struct.pack('<I', addrs['gif_' + side]))
    m.uc.mem_write(addrs['gbc_' + side], struct.pack('<I', this))
    m.uc.mem_write(addrs['gch_' + side], struct.pack('<I', this))
    m.uc.mem_write(addrs['tso_' + side], struct.pack('<I', 0))
    m.uc.mem_write(addrs['mb_' + side], struct.pack('<I', 7))
    m.uc.mem_write(ini_str, b'baldur.ini\x00')

    # -- stubs -------------------------------------------------------------
    m.add_stub({
        'name': 'GetPrivateProfileIntA',
        # exe: kind 'iat' over the slot (stdcall pops 16); ours: the compat
        # direct cdecl body (caller cleans).
        'kind': 'iat' if side == 'orig' else 'code',
        'addr': addrs['gppi_' + side],
        'conv': 'stdcall' if side == 'orig' else 'cdecl',
        'nargs': 4, 'pop': 16 if side == 'orig' else 0,
        # section / key by content, default int numeric, filename by content
        'arg_cstr': [True, True, False, True],
        'rets': list(inp['gppi']),
    })
    m.add_stub({
        'name': 'CBaldurChitin::GetIniFileName', 'kind': 'code',
        'addr': addrs['gif_' + side], 'conv': 'thiscall',
        'nargs': 0, 'pop': 0, 'arg_masks': [0],
        'default': {'ret': ini_str},
    })
    m.add_stub({
        'name': 'CInfGame::ApplyVolumeSliders', 'kind': 'code',
        'addr': addrs['avs_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
        'default': {'ret': 0},
    })
    return m


# GPPI rets in call order: tooltips, translucent, gamma, brightness,
# compat-3d, mirror-bam, movie, music, voices, ambients, sfx, shaded,
# subtitles, single-media.
SETS = {
    # everything in range, no clamp taken
    'clean': {'gppi': [30, 1, 3, 20, 1, 0, 80, 90, 100, 70, 60, 1, 1, 0]},
    # every clamp taken: tooltips 200->30, gamma 9->0, brightness 200->0,
    # movie 200->85, music/voices/ambients 150/255/101->100, shaded 2->0
    'clamped': {'gppi': [200, 0, 9, 200, 0, 1, 200, 150, 255, 101, 99, 2, 0, 1]},
    # all zeros
    'zeros': {'gppi': [0] * 14},
    # boundaries kept: tooltips INT_MAX keep, gamma 5 keep, brightness 40
    # keep, movie 101->85, sfx 101->100, compat/mirror/subtitles/single
    # unclamped 0x7fffffff
    'bounds': {'gppi': [0x7fffffff, 1, 5, 40, 0x7fffffff, 0x7fffffff,
                        101, 100, 100, 100, 101, 1, 0x7fffffff, 0x7fffffff]},
    # wide/odd values through the clamps: negative tooltips -> 30 (unsigned
    # compare), 261/296 -> gamma/brightness 0 (full-int compare),
    # movie 0xffffffff -> 85 and music 0x80000000 -> 100 (unsigned),
    # shaded 0x80000000 -> 0
    'weird': {'gppi': [0xffffffff, 0x7fffffff, 0x105, 0x128, 0xffffffff,
                       0x80000000, 0xffffffff, 0x80000000, 0x7fffffff,
                       100, 0x64, 0x80000000, 0xfffffffb, 0x12345678]},
}
