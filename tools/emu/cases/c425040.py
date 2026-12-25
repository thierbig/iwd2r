"""0x425040 CBaldurChitin::SaveOptions.

Everything the ini's [Program Options] gets, by text, from the listing
0x425040..0x42567f: 21 to 26 WritePrivateProfileStringA calls in order.  The
CString helpers are lib_model's, so the numbers are really formatted and the
written text is what is compared; GetIniFileName, SaveBitsPerPixel and GetWnd run
for real.  A window (full-screen byte 0) stores and saves its place from
GetWindowRect; a full screen saves the colour depth instead.  Gamma and
brightness (bytes +0xA9 and +0xA8 of the active engine's CVidMode) are saved only
once CVidMode::bInitialized is set.

Deliberate difference: "Resolution" is CVideo::SCREENWIDTH in the exe
(0x42520b) and the ini's own text in ours (iwd2r::IniResolutionText).  The case
gives both the same number, so that entry proves its place and name only.
"""
import struct

import accessor
import lib_model

CASE = {
    'name': 'CBaldurChitin::SaveOptions',
    'short': 'SaveOptions',
    'exe': 0x425040,
    'ours': ('map', '?SaveOptions@CBaldurChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'ret': 'void',
    'objects': {'this': 'CBaldurChitin', 'game': 'CInfGame', 'engine': 'CWarp', 'mode': 'CVidMode'},
    'size': {'engine': 0x40, 'mode': 0x400},
    'globals': {'gbaldur': 'this'},
    'vtables': {'this': 'vt'},
    'fields': {
        'window': ('this', 0x94, ('cWnd', 'm_hWnd'), 4),
        'full': ('this', 0xE1, ('m_bFullscreen',), 1),
        'x': ('this', 0x108, ('m_ptScreen', 'x'), 4),
        'y': ('this', 0x10C, ('m_ptScreen', 'y'), 4),
        'dbyte': ('this', 0x1A0, ('field_1A0',), 4),
        'font': ('this', 0x2E8, ('m_sFontName',), 4),
        'sixteen': ('this', 0x2F4, ('field_2F4',), 4),
        'pengine': ('this', 0x3C4, ('pActiveEngine',), 4),
        'bpp': ('this', 0x7EA, ('cVideo', 'm_nBpp'), 2),
        'keyfast': ('this', 0x7F2, ('cVideo', 'cVidBlitter', 'm_bSoftSrcKeyBltFast'), 1),
        'bltfast': ('this', 0x7F3, ('cVideo', 'cVidBlitter', 'm_bSoftBltFast'), 1),
        'key': ('this', 0x7F4, ('cVideo', 'cVidBlitter', 'm_bSoftSrcKeyBlt'), 1),
        'blt': ('this', 0x7F5, ('cVideo', 'cVidBlitter', 'm_bSoftBlt'), 1),
        'mirrorblt': ('this', 0x7F6, ('cVideo', 'cVidBlitter', 'm_bSoftMirrorBlt'), 1),
        'accel': ('this', 0x91C, ('cVideo', 'm_bIs3dAccelerated'), 4),
        'back3d': ('this', 0x924, ('cVideo', 'field_13A'), 4),
        'pgame': ('this', 0x1C54, ('m_pObjectGame',), 4),
        'pmode': ('engine', 0x4, ('pVidMode',), 4),
        'bright': ('mode', 0xA8, ('m_nBrightnessCorrection',), 1),
        'gamma': ('mode', 0xA9, ('m_nGammaCorrection',), 1),
        'music': ('game', 0x43EA + 0x18, ('m_cOptions', 'm_nVolumeMusic'), 4),
        'sfx': ('game', 0x43EA + 0x1C, ('m_cOptions', 'm_nVolumeSFX'), 4),
        'voices': ('game', 0x43EA + 0x20, ('m_cOptions', 'm_nVolumeVoices'), 4),
        'ambients': ('game', 0x43EA + 0x24, ('m_cOptions', 'm_nVolumeAmbients'), 4),
        'movie': ('game', 0x43EA + 0x28, ('m_cOptions', 'm_nVolumeMovie'), 4),
        'shadows': ('game', 0x43EA + 0x34, ('m_cOptions', 'm_bTranslucentShadows'), 4),
        'tooltips': ('game', 0x43EA + 0x40, ('m_cOptions', 'm_nTooltips'), 4),
        'subtitles': ('game', 0x43EA + 0x90, ('m_cOptions', 'm_bDisplayMovieSubtitles'), 4),
        'shaded': ('game', 0x43EA + 0xCE, ('m_cOptions', 'm_nShadedSelectionBox'), 4),
    },
    'image': {
        'fps': ('fps', 4),
        'width': ('width', 2),
        'timer': ('timer', 4),
        'nodes': ('nodes', 4),
        'mirror': ('mirror', 4),
        'ready': ('ready', 4),
    },
    'callees': [
        ('WritePrivateProfileStringA', 'wpps', 'win32', ['cstr'] * 4),
        ('GetWindowRect', 'rect', 'win32', ['u32', 'out']),
    ],
    'extra': {
        **lib_model.extra('cstring'),
        'empty_orig': 0x8C1758,
        'vt': 0x847F90,
        'vt_ours': ('map', '??_7CBaldurChitin@@6B@'),
        'gbaldur': 0x8CF6DC,
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'wpps': 0x847308,
        'wpps_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
        'rect': 0x8474E0,
        'rect_ours': ('map', '?GetWindowRect@@YAHPAUHWND__@@PAURECT@@@Z'),
        'fps': 0x8BA318,
        'fps_ours': ('map', '?FPS@CVideo@@2IA'),
        'width': 0x8BA31C,
        'width_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'timer': 0x8B9E48,
        'timer_ours': ('map', '?TIMER_UPDATES_PER_SECOND@CChitin@@2IA'),
        'nodes': 0x8AE1DC,
        'nodes_ours': ('map', '?MAXNODES@CSearchRequest@@2HA'),
        'mirror': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
        'ready': 0x8FB968,
        'ready_ours': ('map', '?bInitialized@CVidMode@@2HA'),
        'initext_ours': ('map', '?IniResolutionText@iwd2r@@YAABV?$basic_string@'
                                'DU?$char_traits@D@std@@V?$allocator@D@2@@std@@XZ'),
        'assign_ours': ('map', '?Assign@CString@@AAEXPBDH@Z'),
    },
}
_build = accessor.builder(CASE)


def build(side, inp, pe, addrs, ctx):
    m = _build(side, inp, pe, addrs, ctx)
    if side == 'ours':
        # The ini's text as a std::string of under 16 characters: the characters
        # themselves, then length and capacity.
        text = b'%d' % inp['width']
        cell = m.lib.big_block(0x20)
        m.uc.mem_write(cell, text.ljust(16, b'\0') + struct.pack('<II', len(text), 15))
        m.add_stub({'name': 'IniResolutionText', 'kind': 'code', 'addr': addrs['initext_ours'],
                    'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'action': lambda _m, _a: (cell, None)})

        def assign(_m, a):
            m.lib.put(a[0], m.lib.chars(a[1])[:a[2]])
            return 0, None
        m.add_stub({'name': 'CString::Assign', 'kind': 'code', 'addr': addrs['assign_ours'],
                    'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'action': assign})
    return m


W = dict(window=0x1234, full=1, x=11, y=12, dbyte=1, font=b'Times New Roman', sixteen=1,
         pengine='&engine', bpp=32, keyfast=1, bltfast=0, key=1, blt=0, mirrorblt=1, accel=1,
         back3d=1, pgame='&game', pmode='&mode', bright=21, gamma=22, music=31, sfx=32, voices=33,
         ambients=34, movie=35, shadows=1, tooltips=36, subtitles=1, shaded=37,
         fps=60, width=1024, timer=30, nodes=32000, mirror=1, ready=1,
         out={'GetWindowRect': (640, 480, 1440, 1080)}, ret={'GetWindowRect': 1})
SETS = {
    'full-screen': dict(W),
    'window': dict(W, full=0),
    # left of and above the main screen
    'window-negative': dict(W, full=0, out={'GetWindowRect': (-1280, -40, 0, 0)}),
    'full-two': dict(W, full=2),
    'no-video-mode': dict(W, ready=0),
    'depth-24': dict(W, bpp=24),
    'depth-16': dict(W, bpp=16),
    'all-off': dict(W, dbyte=0, sixteen=0, accel=0, back3d=0, keyfast=0, bltfast=0, key=0, blt=0,
                    mirrorblt=0, shadows=0, subtitles=0, mirror=0, tooltips=0, shaded=0),
    'other-blits': dict(W, keyfast=0, bltfast=1, key=0, blt=1, mirrorblt=0),
    # flags held as dwords count from any byte; the shadow and mirror numbers go out as they are
    'high-flags': dict(W, dbyte=0x100, sixteen=0x100, accel=0x100, back3d=0x100, subtitles=0x100,
                       shadows=0x100, mirror=-1, shaded=-3, tooltips=-1),
    # one byte each: no sign
    'gamma-high': dict(W, gamma=255, bright=200, music=-1, fps=-1),
}
