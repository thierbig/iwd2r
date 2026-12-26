"""0x79AC20 CVidMode::SetWindowedMode vs ours.

exe decode (0x79AC20..0x79AD1B, static, one HWND arg in esi, bare `ret`
= caller cleans 4):
- style: GetWindowLongA(hwnd, GWL_STYLE=-16) [IAT 0x847420] -> and
  0x7f3dffff (clears WS_POPUP|WS_CAPTION|WS_MINIMIZEBOX 0x80C20000) ->
  or 0xc20000 (WS_CAPTION|WS_MINIMIZEBOX) -> SetWindowLongA [0x847424].
  ours 0x8417A6/0x8417BD identical constants.
- SetRect(&rc@[esp+8], 0, 0, word[0x8BA31C], word[0x8BA31E]) IAT
  0x8474CC.  ours INLINES the rect (movzx word[0xEA5704]/[0xEA5708] ->
  [ebp-0x14] block, win_types.h:344 inline) -- no call on ours' side,
  so the exe-side SetRect stub carries 'inline_ok': True (its record is
  excluded from the compared sequence; the write still plants the rect
  so SetWindowPos #1 sees the same values).
- exstyle/menu: GetWindowLongA(hwnd, GWL_EXSTYLE=-20) [0x847427B-side],
  GetMenu [0x847428] -> neg/sbb/neg -> bMenu, GetWindowLongA(GWL_STYLE)
  again; AdjustWindowRectEx(&rc, style, bMenu, exstyle) [0x84742C] --
  MSVC right-to-left arg build; the stdcall GetMenu pops its own slot
  leaving exstyle as AdjustWindowRectEx's 4th arg (stack balances).
  ours calls the same order through ILT -> win32_stubs shims.
- SetWindowPos #1 (hwnd, 0, 0, 0, rc.right-rc.left, rc.bottom-rc.top,
  SWP_NOACTIVATE|SWP_NOZORDER|SWP_NOMOVE=0x16) [0x847430];
  #2 (hwnd, HWND_NOTOPMOST=-2, 0,0,0,0, 0x13); both sides identical
  push sequences.
- SystemParametersInfoA(SPI_GETWORKAREA=0x30, 0, &work@[esp+0x18], 0)
  [0x84746C]; GetWindowRect(hwnd, &rc) [0x8474E0]; clamps: rc.left =
  max(rc.left, work.left), rc.top = max(rc.top, work.top) -- exe jge
  pairs 0x79ACE5..0x79AD09, ours cmp/cmovl 0x841857..0x841869 (compiler
  traffic, same max semantics); SetWindowPos #3 (hwnd, HWND_TOP=0,
  rc.left', rc.top', 0, 0, 0x15).
All win32 imports are stubbed both sides: exe = iat kind, STDCALL
(callee pops 4n); ours = the project's compat shims via ('map', ...)
(CDECL, caller cleans -- add esp,0x50/0x54).  SetWindowLongA prev-style
return, AdjustWindowRectEx/SetWindowPos TRUE and NO rect inflation
(both sides' shims are constant-return), SystemParametersInfoA plants
the per-set work rect, GetWindowRect plants the per-set window rect
(stack-region writes, dropped from the compared state but read back by
the clamps into the SetWindowPos #3 vector -- that vector IS the
differential payload).  GetWindowLongA is called 3x (style, exstyle,
style) on both sides; a 'rets' per-call sequence [style, exstyle,
style] feeds it in call order.  The video-dimension globals are seeded
per set on both sides (exe word 0x8BA31C/0x8BA31E literals; ours
('map', ?SCREENWIDTH@CVideo@@2GA) / ?SCREENHEIGHT@CVideo@@2GA --
unsigned shorts, movzx-read).
Sets cover clamp-left+top, bMenu != 0 with no clamp, no clamp on a
negative work rect, boundary equality (jge keeps), extreme top clamp,
and a style/exstyle variant propagating the mask result into the
SetWindowLongA argument vector.
"""

from struct import pack

CASE = {
    'name': 'CVidMode::SetWindowedMode',
    'short': 'c79ac20',
    'exe': 0x79AC20,
    'ours': '?SetWindowedMode@CVidMode@@SAXPAUHWND__@@@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x40,     # compare window only (stack locals not compared)
    'members': (),
    'field_mapped': False,
    'extra': {
        # exe IAT slots (USER32 DIRECTORY_ENTRY_IMPORT, pefile)
        'gwl_orig': 0x847420,   # GetWindowLongA
        'swl_orig': 0x847424,   # SetWindowLongA
        'gm_orig': 0x847428,    # GetMenu
        'awr_orig': 0x84742C,   # AdjustWindowRectEx
        'swp_orig': 0x847430,   # SetWindowPos
        'spi_orig': 0x84746C,   # SystemParametersInfoA
        'sr_orig': 0x8474CC,    # SetRect
        'gwr_orig': 0x8474E0,   # GetWindowRect
        # ours: win32_stubs.obj / window.obj compat shims (build map)
        'gwl_ours': ('map', '?GetWindowLongA@@YAHPAUHWND__@@H@Z'),
        'swl_ours': ('map', '?SetWindowLongA@@YAHPAUHWND__@@HH@Z'),
        'gm_ours': ('map', '?GetMenu@@YAPAUHMENU__@@PAUHWND__@@@Z'),
        'awr_ours': ('map', '?AdjustWindowRectEx@@YAHPAURECT@@IHI@Z'),
        'swp_ours': ('map', '?SetWindowPos@@YAHPAUHWND__@@0HHHHI@Z'),
        'spi_ours': ('map', '?SystemParametersInfoA@@YAHIIPAXI@Z'),
        'gwr_ours': ('map', '?GetWindowRect@@YAHPAUHWND__@@PAURECT@@@Z'),
        # ours video-dimension globals (CVideo.obj, build map); exe
        # side literals 0x8BA31C/0x8BA31E below
        'w_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'h_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
        'w_orig': 0x8BA31C,
        'h_orig': 0x8BA31E,
    },
    'returns': 'void',
}

HWND = 0x20040          # unmapped in every emu region; value-only arg


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    win = blk_alloc(0x40)
    cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', win, 0x40,
                [('hWnd', cell, 4, 'val')])
    m.uc.mem_write(cell, pack('<I', HWND))

    # per-set video-dimension globals
    m.uc.mem_write(addrs['w_' + side], pack('<H', inp['w']))
    m.uc.mem_write(addrs['h_' + side], pack('<H', inp['h']))

    st = inp['style']
    ex = inp['exstyle']
    wr = inp['work']        # (l, t, r, b) planted by SystemParametersInfoA
    wc = inp['winrect']     # (l, t, r, b) planted by GetWindowRect

    # GetWindowLongA x3 (GWL_STYLE, GWL_EXSTYLE, GWL_STYLE) -- same call
    # order both sides; per-call 'rets' sequence.
    gwl = {'key': 'gwl', 'name': 'GetWindowLongA', 'nargs': 2,
           'default': {'ret': 0}, 'rets': [st, ex, st]}
    swl = {'key': 'swl', 'name': 'SetWindowLongA', 'nargs': 3,
           'default': {'ret': st}}       # previous style, same constant
    gm = {'key': 'gm', 'name': 'GetMenu', 'nargs': 1,
          'default': {'ret': inp['menu']}}
    awr = {'key': 'awr', 'name': 'AdjustWindowRectEx', 'nargs': 4,
           'default': {'ret': 1}}        # no rect inflation, both sides
    swp = {'key': 'swp', 'name': 'SetWindowPos', 'nargs': 7,
           'default': {'ret': 1}}
    spi = {'key': 'spi', 'name': 'SystemParametersInfoA', 'nargs': 4,
           'default': {'ret': 1,
                       'writes': [(2, [(wr[0], 4), (wr[1], 4),
                                       (wr[2], 4), (wr[3], 4)])]}}
    gwr = {'key': 'gwr', 'name': 'GetWindowRect', 'nargs': 2,
           'default': {'ret': 1,
                       'writes': [(1, [(wc[0], 4), (wc[1], 4),
                                       (wc[2], 4), (wc[3], 4)])]}}
    sr = {'key': 'sr', 'name': 'SetRect', 'nargs': 5,
          'default': {'ret': 1,
                      'writes': [(0, [(0, 4), (0, 4),
                                      (inp['w'], 4), (inp['h'], 4)])]},
          'inline_ok': True}             # ours inlines SetRect (see header)

    for spec in (gwl, swl, gm, awr, swp, spi, sr, gwr):
        if side == 'orig':
            s = dict(spec)
            s.update({'kind': 'iat', 'addr': addrs[spec['key'] + '_orig'],
                      'conv': 'stdcall', 'pop': 4 * spec['nargs']})
            m.add_stub(s)
        else:
            if spec['name'] == 'SetRect':
                continue                 # inlined on ours' side
            s = dict(spec)
            s.update({'kind': 'func', 'addr': addrs[spec['key'] + '_ours'],
                      'conv': 'cdecl', 'pop': 0})
            m.add_stub(s)
    return m


_SETS_BASE = {
    'w': 800,
    'h': 600,
    'style': 0x80880000,    # WS_POPUP|WS_MINIMIZEBOX|WS_MAXIMIZEBOX
    'exstyle': 0x100,       # WS_EX_WINDOWEDGE
    'menu': 0,
    'work': (0, 0, 1024, 768),
    'winrect': (-50, -40, 300, 200),
}

SETS = {
    # both clamps fire: -50 -> work.left 0, -40 -> work.top 0
    'set1-clamp-lt':        dict(_SETS_BASE),
    # bMenu != 0 propagates into AdjustWindowRectEx arg3; no clamp
    'set2-menu':            dict(_SETS_BASE, menu=0x55,
                                 winrect=(10, 20, 300, 200)),
    # negative work rect: left/top already >= work -> kept
    'set3-negwork':         dict(_SETS_BASE, w=640, h=480,
                                 work=(-10, -20, 800, 600),
                                 winrect=(100, 50, 900, 700)),
    # boundary equality: rc.left == work.left -> jge keeps the window
    'set4-boundary':        dict(_SETS_BASE, w=1024, h=768,
                                 work=(0, 0, 800, 600),
                                 winrect=(0, 0, 500, 300)),
    # extreme top (INT_MAX-ish) clamped onto work.top
    'set5-top-clamp':       dict(_SETS_BASE, w=1280, h=720,
                                 work=(0, 0, 1366, 768),
                                 winrect=(-1, 0x7F000000, 3, 4)),
    # style/exstyle variant: mask math lands in the SetWindowLongA
    # vector (0x90A80000 -> and 0x7f3dffff -> or 0xc20000 = 0x10AA0000)
    'set6-style-variant':   dict(_SETS_BASE, w=512, h=384,
                                 style=0x90A80000, exstyle=0x301,
                                 work=(5, 7, 1000, 800),
                                 winrect=(6, 8, 9, 10)),
}
