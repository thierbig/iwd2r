"""CVideo::Initialize3d (0x7BBAF0): full screen (display mode, optional
OpenIcon, window sized to the screen plus its frame) or windowed, then device
context, pixel format, GL context, start state and the current video mode's
ActivateVideoMode3d (virtual, +0x12C).

AdjustWindowRectEx moves all four edges by different amounts, so the size
passed to SetWindowPos shows which edges it subtracts.  The members written
(m_bFullscreen, m_hDC, m_hGLRC) are compared in `this`.  Fixture: gl_fixture.
"""
import gl_fixture as gf

CASE = {
    'name': 'CVideo::Initialize3d',
    'short': 'CVideo::Initialize3d',
    'exe': 0x7BBAF0,
    'ours': ('map', '?Initialize3d@CVideo@@QAEHPAUHWND__@@EH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x168,
    'members': (),
    'field_mapped': False,
    'extra': {
        **gf.SCREEN,
        'mode_orig': 0x7BDCE0,
        'mode_ours': ('map', '?SetDisplayMode@CVidInf@@SAHXZ'),
        'windowed_orig': 0x79AC20,
        'windowed_ours': ('map', '?SetWindowedMode@CVidMode@@SAXPAUHWND__@@@Z'),
        'format_orig': 0x7BBF50,
        'format_ours': ('map', '?SetPixelFormat@CVideo@@QAEHPAUHDC__@@@Z'),
        'env_orig': 0x7BBC20,
        'env_ours': ('map', '?InitializeRenderEnv@CVideo@@QAEXXZ'),
        'create_orig': 0xA0E178,
        'create_ours': ('map', '?wglCreateContext@CChitin3d@@2P6GPAUHGLRC__@@PAUHDC__@@@ZA'),
        'makecur_orig': 0xA0E174,
        'makecur_ours': ('map', '?wglMakeCurrent@CChitin3d@@2P6GHPAUHDC__@@PAUHGLRC__@@@ZA'),
        'OpenIcon_ours': ('map', '?OpenIcon@@YAHPAUHWND__@@@Z'),
        'GetWindowLongA_ours': ('map', '?GetWindowLongA@@YAHPAUHWND__@@H@Z'),
        'GetMenu_ours': ('map', '?GetMenu@@YAPAUHMENU__@@PAUHWND__@@@Z'),
        'AdjustWindowRectEx_ours': ('map', '?AdjustWindowRectEx@@YAHPAURECT@@IHI@Z'),
        'SetWindowPos_ours': ('map', '?SetWindowPos@@YAHPAUHWND__@@0HHHHI@Z'),
        'GetDC_ours': ('map', '?GetDC@@YAPAUHDC__@@PAUHWND__@@@Z'),
    },
    'returns': 'u32',
}

def _init(full, a4=0, mode=1, menu=0, fmt=1, vidmode=True):
    return {'full': full, 'a4': a4, 'mode': mode, 'menu': menu, 'fmt': fmt,
            'vidmode': vidmode}


SETS = {
    'windowed': _init(0),
    'windowed_a4': _init(0, a4=1),
    'fullscreen': _init(1),
    'fullscreen_a4': _init(1, a4=1, menu=0x77),
    'mode_fails': _init(1, a4=1, mode=0),
    'format_fails': _init(0, fmt=0),
    'format_fails_full': _init(1, fmt=0),
    'no_vidmode': _init(1, vidmode=False),
}
HWND, HDC, HGLRC = 0x4444, 0x5150, 0x6160


def build(side, inp, pe, addrs, ctx):
    r = gf.Rig(side, pe, addrs, ctx, 'thiscall', CASE['this_size'],
               [('hWnd', HWND, 'val'), ('bFullscreen', inp['full'], 'val'),
                ('a4', inp['a4'], 'val')])
    r.screen(1024, 768)
    vm = r.block(0x200)
    r.vtable(vm, {0x12C: ('CVidMode::ActivateVideoMode3d', 3,
                          {'arg_masks': [None, None, None, 0xFF]})})
    if inp['vidmode']:
        r.poke(r.this + ctx['off'][side]['m_pCurrentVidMode'], vm)
    r.stub('CVidInf::SetDisplayMode', r.a('mode'), 'cdecl', 0, ret=inp['mode'])
    r.stub('CVidMode::SetWindowedMode', r.a('windowed'), 'cdecl', 1)
    r.stub('CVideo::SetPixelFormat', r.a('format'), 'thiscall', 1, ret=inp['fmt'])
    r.stub('CVideo::InitializeRenderEnv', r.a('env'), 'thiscall', 0)
    r.stub('wglCreateContext', r.a('create'), 'stdcall', 1, HGLRC, kind='iat')
    r.stub('wglMakeCurrent', r.a('makecur'), 'stdcall', 2, 1, kind='iat')

    def window_long(m, raw):                    # another value per index
        return 0x1000 + (raw[1] & 0xFF), list(raw)

    def adjust(m, raw):
        rect = [v - (1 << 32) if v >> 31 else v for v in r.read(raw[0], 4)]
        r.poke(raw[0], rect[0] - 4, rect[1] - 23, rect[2] + 5, rect[3] + 6)
        return 1, [rect] + raw[1:]
    r.setrect_exe()
    r.user32('OpenIcon', 0x847414, 1)
    r.user32('GetWindowLongA', 0x847420, 2, action=window_long)
    r.user32('GetMenu', 0x847428, 1, ret=inp['menu'])
    r.user32('AdjustWindowRectEx', 0x84742C, 4, action=adjust)
    r.user32('SetWindowPos', 0x847430, 7)
    r.user32('GetDC', 0x8474A0, 1, ret=HDC)
    return r.m
