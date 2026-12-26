"""CVideo::CleanUp3d (0x7BBA50): unloads the fonts (virtual, +0xC8),
deactivates the current video mode (virtual, +0x6C), drops the GL context and
the device context, and restores the display mode after full screen.  Each
step has its own test and clears its member; the members are compared in
`this`.  Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVideo::CleanUp3d',
    'short': 'CVideo::CleanUp3d',
    'exe': 0x7BBA50,
    'ours': ('map', '?CleanUp3d@CVideo@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x168,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gch_orig': 0x8CF6D8, 'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'makecur_orig': 0xA0E174,
        'makecur_ours': ('map', '?wglMakeCurrent@CChitin3d@@2P6GHPAUHDC__@@PAUHGLRC__@@@ZA'),
        'delctx_orig': 0xA0E180,
        'delctx_ours': ('map', '?wglDeleteContext@CChitin3d@@2P6GHPAUHGLRC__@@@ZA'),
        'ReleaseDC_ours': ('map', '?ReleaseDC@@YAHPAUHWND__@@PAUHDC__@@@Z'),
        'ChangeDisplaySettingsA_ours': ('map', '?ChangeDisplaySettingsA@@YAHPAUDEVMODEA@@I@Z'),
    },
    'returns': 'void',
}

SETS = {
    'all': {'vidmode': True, 'glrc': 0x6160, 'dc': 0x5150, 'full': 1},
    'windowed': {'vidmode': True, 'glrc': 0x6160, 'dc': 0x5150, 'full': 0},
    'no_context': {'vidmode': True, 'glrc': 0, 'dc': 0x5150, 'full': 1},
    'no_dc': {'vidmode': False, 'glrc': 0x6160, 'dc': 0, 'full': 1},
    'nothing': {'vidmode': False, 'glrc': 0, 'dc': 0, 'full': 0},
}
HWND = 0x4444


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', CASE['this_size'], [])
    off = ctx['off'][side]
    gch, vm = r.block(0xA00), r.block(0x200)
    r.poke(r.a('gch'), gch)
    r.poke(gch + r.off(0x94, 'CChitin', 'cWnd', 'm_hWnd'), HWND)
    r.vtable(gch, {0xC8: ('CChitin::UnloadFonts', 0, 0)})
    r.vtable(vm, {0x6C: ('CVidMode::DeactivateVideoMode', 1, 1)})
    r.poke(r.this + off['m_pCurrentVidMode'], vm if inp['vidmode'] else 0)
    r.poke(r.this + off['m_hGLRC'], inp['glrc'])
    r.poke(r.this + off['m_hDC'], inp['dc'])
    r.m.uc.mem_write(r.this + off['m_bFullscreen'], bytes([inp['full']]))
    r.stub('wglMakeCurrent', r.a('makecur'), 'stdcall', 2, 1, kind='iat')
    r.stub('wglDeleteContext', r.a('delctx'), 'stdcall', 1, 1, kind='iat')
    r.user32('ReleaseDC', 0x8474A4, 2, ret=1)
    r.user32('ChangeDisplaySettingsA', 0x847500, 2)
    return r.m
