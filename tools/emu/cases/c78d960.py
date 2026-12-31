"""emu case 0x78D960 CChitin::WndProc (ours ?WndProc@@YGHPAUHWND__@@IIH@Z).

static LRESULT CALLBACK WndProc(HWND, UINT, WPARAM, LPARAM) -- stdcall,
ret 0x10 (exe 0x78D9B8/0x78DC0E); the SDL-era Win32 message pump behind
wc.lpfnWndProc (src/CChitin.cpp:1146).

exe listing 0x78D960..: prologue loads g_pChitin [0x8CF6D8] and runs the
mouse-wheel pre-arm BEFORE the switch: (dword [chitin+0x16C] != 0 &&
Msg == dword [chitin+0x170]) 0x78D969..0x78D983 -> queue guard
[chitin+0x148] 0x78D98B -> CPtrList::AddTail(wParam) 0x78D9A4 (callee
thunk 0x7FBE4E) -> return 0.  The same arm is re-entered by the literal
`sub eax,0x20a; je 0x78D985` 0x78DE60 -- the exe tests
`|| Msg == WM_MOUSEWHEEL` exactly like ours.  Then a jump-table switch
(table 0x78DFE0, byte index [esi-2] + [0x78DFFC]) over 2..0x11, chains
for 0x1C..0x105 and >=0x107.

ours (src/CChitin.cpp:60) implements the same shapes: wheel pre-arm
(field_16C/field_170/m_bInMouseWheelQueue/m_lMouseWheel at the exe's
0x16C/0x170/0x148/0x14C -- static_assert-pinned), the case arms driven
below, the `Msg == m_nQueryCancelAutoPlayMsgID -> return 1` tail check
(exe 0x78DF81 `cmp esi,[ecx+0x17c]; jne 0x78DAA8` else fall into the
shared ret-1 at 0x78DF8D), and `return DefWindowProcA(...)` on the
tail.  LONG-ported NOTE
in src/CChitin.cpp lists the deliberately-unposted exe branches
(WM_KEYDOWN 0x78DCCC-0x78DD2F, WM_SYSKEYUP 0x78DD5C-0x78DD7E,
WM_SYSCHAR 0x78D9CB-0x78D9D7, WM_IME_KEYDOWN 0x78DE39-0x78DE5E,
WM_SYSCOMMAND 0x78DEBF-0x78DEC8, WM_USER+3..+6 0x78DED6-0x78DFDF) --
MP/DirectPlay/SDL-subset removals under ADR 0002, none driven here.

Fixture:
- g_pChitin points at a zero-filled 0x2000 block; [chitin] carries a
  synthetic vtable (vt = chit+0x1000) whose slot 0x9C (CChitin.h:105)
  is the ShutDown TERMINATOR -- kind-'iat' magic planted into the
  planted table, noreturn=True; the destroy set halts at the call on
  both sides and run_case's terminated-compare is the check (exe
  0x78D9xx destroy arm `virtual [eax+0x9C] ShutDown(-1,0,0)`; ours
  identical vtable dispatch).  Every other set never dispatches.
- The user32 seams are hooked where each side calls them: the exe at
  its vanilla USER32 IAT slot literals (kind 'iat' -- load-time extra
  resolution runs every spec against OURS' PE, so exe import slots
  must be literals; arms reach them via `mov edi,[slot]/call edi`
  0x78DA0B or `call dword ptr [slot]` 0x78DBE0..0x78DC1E), ours at
  the cdecl iwd2r_platform:window.obj wrappers the engine calls
  (kind 'code', map-resolved -- NOT ours' user32 imports: those sit
  below the wrappers, which touch TLS and fault the emu).  Same arg
  list per seam, so call streams compare under one name; the exe
  imports the A-suffix API and ours' wrapper is also named LoadCursorA
  with IDC_ARROW == 0x7F00 either way (exe literal 0x7F00 at 0x78DC11;
  ours MAKEINTRESOURCE), so args compare without masking.  Per-side
  conv/pop (exe stdcall callee-pops, ours cdecl caller-pops) keeps
  ESP in sync.
- WM_PAINT pump seam (the parity fix in src/CChitin.cpp): the exe arm
  0x78DBD9..0x78DC05 calls GetUpdateRect(hWnd,NULL,FALSE) (IAT
  0x847484) and only when it is non-empty pumps BeginPaint/EndPaint on
  a STACK PAINTSTRUCT (IAT 0x847488/0x84748C), returning 1 either way.
  ours was `return 1` with no pump -- now the same shape; the
  PAINTSTRUCT pointer is each side's own stack cell, so that arg is
  masked 0 and hWnd is compared full.  GetUpdateRect's ret is the
  stub-driven branch: paint-pump (ret 1 -> 3 calls) vs paint-idle
  (ret 0 -> no calls), both ret 1.
- CPtrList::AddTail: exe hooked at the wheel arm's callee 0x7FBE4E,
  ours at the map symbol for CPtrList::AddTail(void*) -- thiscall,
  receiver = chitin+0x14C both sides (m_lMouseWheel, static_assert
  pinned), arg = the planted wParam.  Return value is discarded by
  both arms (both then clear the queue flag and return 0).
- AskCloseConfirmation (thiscall member, exe call sites 0x78DB24 and
  0x78DB9A -> 0x78EEF0; ours ?AskCloseConfirmation@CChitin@@QAEHXZ) is
  the stub-driven FLIP: close-idyes rets IDYES (6) -> both arms pass
  the switch and DestroyWindow(cWnd.m_hWnd) fires; queryend-idno rets
  2 (IDCANCEL) -> no DestroyWindow, plain return 0.  DestroyWindow's
  arg is the union-planted hwnd cell: exe DAT_008cf6d8[0x25] =
  chitin+0x94 (cWnd at CChitin+0x78, m_hWnd at CWnd+0x1C); ours the
  same cell via layout.nested_offset('CChitin',('cWnd','m_hWnd')).
  The close/queryend early-out guards (cDimm.m_bCDSwitchActivated /
  cDimm.field_296 / cProgressBar.m_bProgressBarActivated, exe
  chitin+0x7D6/+0x7D8/+0x1986 chars -- 0x78DAEE `mov al,[ecx+0x7d8]`
  in the WM_CLOSE arm: cDimm sits at CChitin+0x542 and field_296 at
  cDimm+0x296, so it reads chitin+0x7D8, the same cell ours reaches
  via layout (static_assert 0x542 + 0x296)) read as zero on the fresh
  block on both sides, so both fall through to the dialog seam.
- Mouse-wheel set union-plants the registered-message pair at the exe's
  frozen offsets (field_16C=1, field_170=Msg) and ours' live nested
  offsets, driving the shared pre-arm for real; the queue flag
  [chitin+0x148] reads 0 on both sides so the AddTail path is taken.
- qcap / ime sets union-plant m_nQueryCancelAutoPlayMsgID (exe frozen
  0x17C / ours nested ('m_nQueryCancelAutoPlayMsgID',)) and field_1A4
  (exe 0x1A4 / ours nested ('field_1A4',)) the same way.
- DefWindowProc seam: exe hooked at USER32 IAT 0x84747C (the default
  arm 0x78DAA8 `call [0x84747C]`), ours at the iwd2r_platform wrapper
  ?DefWindowProcA@@YAHPAUHWND__@@IIH@Z (kind 'code') -- 4 args, stub
  ret 0x1234 so eaten(1) vs passed(0x1234) tails differ loudly.

Undriven arms (documented, not emulated): WM_MOVE/WM_SIZE geometry
(GetSystemMetrics/GetClientRect/ClientToScreen/RedrawScreen +
byte_8FB950/OnAltTab), WM_CLOSE/WM_QUERYENDSESSION early-out guards,
WM_SETCURSOR's GetFocus sub-arm, WM_ACTIVATEAPP's OnAltTab virtual
dispatch, WM_DISPLAYCHANGE's OnDisplayChange, the cImm calls behind
the 0x1A4 gate (0x7C2640 WM_IME_COMPOSITION 0x10F / 0x7C29C0
WM_IME_NOTIFY 0x282 -- the gate itself is now driven by the
langchange sets), WM_KEYDOWN's GetKeyState /
CImm::OnComposition, WM_SYSKEYDOWN's Alt+Enter OnAltEnter dispatch,
and the ADR-0002-removed branches listed in the NOTE -- each needs
seams (real geometry, CImm, vtable slots 0xE4/0xE8) beyond this
case's scope; their shapes are covered by the read-only evidence.

SETS (stub-driven control flow under test):
- erasebkgnd      WM_ERASEBKGND (0x14) -> return 1, no calls, both sides.
- langchange-ime  WM_INPUTLANGCHANGE (0x51, chain-2 table 0x78E02C[0x35]),
                  chitin+0x1A4 set -> shared IME gate 0x78DF3F falls
                  through -> return 0, no calls, both sides.
- langchange-noime same with chitin+0x1A4 == 0 -> gate je 0x78DAA8 ->
                  DefWindowProc seam on both sides (ours reaches the
                  seam only since the field_1A4 gate src fix; pre-fix
                  ours returned 0 -- DIFF kept as evidence in the fix
                  commit).
- qcap-eat        registered-id Msg 0xC0A1 == planted chitin+0x17C
                  (m_nQueryCancelAutoPlayMsgID; WinMain 0x7926D1
                  RegisterWindowMessageA("QueryCancelAutoPlay") via IAT
                  0x847464, stored 0x7926D7) -> exe default arm 0x78DF81
                  cmp matches, falls into 0x78DF8D -> return 1 with NO
                  DefWindowProc call, both sides.
- qcap-miss       Msg 0xC0A2 != planted 0xC0A1 -> jne 0x78DAA8 ->
                  DefWindowProc seam, both sides (one off the
                  registered id must NOT be eaten: exact-match proof).
- (the old msg=0x106 set is gone: 0x106 is WM_SYSCHAR, exe 0x78D9CB
  unconditional ret 0 -- a deliberately-unported NOTE branch; that
  set compared EQUAL only because ours' real DefWindowProcA wrapper
  happened to return 0.  With the seam stubbed at 0x1234 it would
  DIFF on the documented deviation, so it has no place in SETS.)
- syskeydown-f10  WM_SYSKEYDOWN wParam VK_F10 (0x79) -> return 0, no
                  calls (the VK_RETURN/OnAltEnter arm stays undriven).
- killfocus       WM_KILLFOCUS (8) -> LoadCursor(NULL,0x7F00) ->
                  SetCursor(that) -> return 0 on both sides.
- mousewheel      field_16C=1, Msg == field_170 == WM_MOUSEWHEEL ->
                  queue flag -> AddTail(wParam) -> return 0.
- destroy         WM_DESTROY (2), field_F8 == 0 -> TERMINATOR
                  ShutDown(-1, NULL, NULL) on both sides (terminated
                  compare; neither side reaches its return).
- close-idyes     WM_CLOSE (0x10), AskCloseConfirmation ret 6 ->
                  DestroyWindow(hwnd cell 0x2300) -> return 0.
- queryend-idno   WM_QUERYENDSESSION (0x11), AskCloseConfirmation ret 2
                  -> return 0 with NO DestroyWindow (the ==IDYES-only
                  compare; close also accepts IDOK(1), queryend does
                  not -- ours' `== IDYES` matches the exe arm).
- paint-pump      WM_PAINT, GetUpdateRect ret 1 -> BeginPaint/EndPaint
                  -> return 1 (exe 0x78DBE0..0x78DBFC; ours after the
                  src/CChitin.cpp parity fix).
- paint-idle      WM_PAINT, GetUpdateRect ret 0 -> no pump calls,
                  return 1.
"""

import struct

EXE_G_CHITIN = 0x8CF6D8          # g_pChitin
EXE_ADDTAIL = 0x7FBE4E           # CPtrList::AddTail(void*) callee (0x78D9A4)
EXE_ASKCLOSE = 0x78EEF0          # CChitin::AskCloseConfirmation (0x78DB24/9A)
EXE_HWND_OFF = 0x94              # DAT_008cf6d8[0x25] = cWnd.m_hWnd
EXE_FIELD_16C = 0x16C            # registered-message enable flag
EXE_FIELD_170 = 0x170            # registered mouse-wheel message id
EXE_FIELD_17C = 0x17C            # m_nQueryCancelAutoPlayMsgID (WinMain 0x7926D7)
EXE_FIELD_1A4 = 0x1A4            # IME-enable flag behind the 0x78DF3F gate

CASE = {
    'name': 'CChitin::WndProc',
    'short': 'CChitin::WndProc',
    'exe': 0x78D960,
    'ours': ('map', '?WndProc@@YGHPAUHWND__@@IIH@Z'),
    'convention': 'stdcall',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'gchitin': EXE_G_CHITIN,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'addtail': EXE_ADDTAIL,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
        'askclose': EXE_ASKCLOSE,
        'askclose_ours': ('map', '?AskCloseConfirmation@CChitin@@QAEHXZ'),
        # user32 seams: exe side = vanilla IAT slot VAs (load-time resolve
        # runs every extra spec against OURS' PE, so exe import slots must
        # be literals); ours side = the cdecl iwd2r_platform wrappers
        # (window.obj) the engine actually calls -- not ours' user32
        # imports, which sit below those wrappers (they touch TLS and
        # fault the emu).
        'loadcursor': 0x847490,                    # exe IAT LoadCursorA
        'loadcursor_ours': ('map',
                            '?LoadCursorA@@YAPAUHCURSOR__@@PAUHINSTANCE__@@PBD@Z'),
        'setcursor': 0x847494,                     # exe IAT SetCursor
        'setcursor_ours': ('map', '?SetCursor@@YAPAUHCURSOR__@@PAU1@@Z'),
        'getupdaterect': 0x847484,                 # exe IAT GetUpdateRect
        'getupdaterect_ours': ('map',
                               '?GetUpdateRect@@YAHPAUHWND__@@PAURECT@@H@Z'),
        'beginpaint': 0x847488,                    # exe IAT BeginPaint
        'beginpaint_ours': ('map',
                            '?BeginPaint@@YAPAUHDC__@@PAUHWND__@@PAUPAINTSTRUCT@@@Z'),
        'endpaint': 0x84748c,                      # exe IAT EndPaint
        'endpaint_ours': ('map',
                          '?EndPaint@@YAHPAUHWND__@@PBUPAINTSTRUCT@@@Z'),
        'destroywindow': 0x847480,                 # exe IAT DestroyWindow
        'destroywindow_ours': ('map', '?DestroyWindow@@YAHPAUHWND__@@@Z'),
        'defwindowproc': 0x84747c,                 # exe IAT DefWindowProcA
        'defwindowproc_ours': ('map', '?DefWindowProcA@@YAHPAUHWND__@@IIH@Z'),
    },
}

# Ours locks the list of wheel turns (MouseWheelLock); the exe has only the flag.
CASE.setdefault('extra', {}).update({
    'own0_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    'own1_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
})
_OWN = (('EnterCriticalSection', 'own0_ours', 1, 0),
        ('LeaveCriticalSection', 'own1_ours', 1, 0),)

SETS = {
    'erasebkgnd': dict(msg=0x14, wp=0, lp=0, upd=0),
    'langchange-ime': dict(msg=0x51, wp=0, lp=0, upd=0, ime=1),
    'langchange-noime': dict(msg=0x51, wp=0, lp=0, upd=0, ime=0),
    'qcap-eat': dict(msg=0xC0A1, wp=0, lp=0, upd=0, qcap=0xC0A1),
    'qcap-miss': dict(msg=0xC0A2, wp=0, lp=0, upd=0, qcap=0xC0A1),
    'syskeydown-f10': dict(msg=0x104, wp=0x79, lp=0xC0000001, upd=0),
    'killfocus': dict(msg=0x8, wp=0, lp=0, upd=0),
    'mousewheel': dict(msg=0x20A, wp=0x7788, lp=0x00120001, upd=0,
                       wheel=True),
    'destroy': dict(msg=0x2, wp=0, lp=0, upd=0),
    'close-idyes': dict(msg=0x10, wp=0, lp=0, upd=0, confirm=6),
    'queryend-idno': dict(msg=0x11, wp=0, lp=0, upd=0, confirm=2),
    'paint-pump': dict(msg=0xF, wp=0, lp=0, upd=1),
    'paint-idle': dict(msg=0xF, wp=0, lp=0, upd=0),
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    def a(n):
        if side == 'orig' or n + '_ours' not in addrs:
            return addrs[n]
        return addrs[n + '_ours']

    pack = struct.pack
    BLK_PTR[0] = BLK_LO                 # same block addresses both sides
    chit = blk_alloc(0x2000)            # CChitin pointee (fields to +0x1986)
    vt = chit + 0x1000                  # synthetic CChitin vtable
    b_h = blk_alloc(4)
    b_m = blk_alloc(4)
    b_w = blk_alloc(4)
    b_l = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'stdcall', 0, 0,
                [('hWnd', b_h, 4, 'val'), ('Msg', b_m, 4, 'val'),
                 ('wParam', b_w, 4, 'val'), ('lParam', b_l, 4, 'val')])

    # --- args ---
    m.set_arg('hWnd', 0, pack('<I', 0x2300))
    m.set_arg('Msg', 0, pack('<I', inp['msg']))
    m.set_arg('wParam', 0, pack('<I', inp['wp']))
    m.set_arg('lParam', 0, pack('<I', inp['lp']))

    # --- planted graph ---
    m.uc.mem_write(a('gchitin'), pack('<I', chit))
    m.uc.mem_write(chit, pack('<I', vt))            # [chitin] = vtable
    # cWnd.m_hWnd: exe frozen cell (DAT_008cf6d8[0x25]) / ours nested path
    hwnd_off = EXE_HWND_OFF if side == 'orig' else layout.nested_offset(
        ctx['pdb'], 'CChitin', ('cWnd', 'm_hWnd'))
    m.uc.mem_write(chit + hwnd_off, pack('<I', 0x2300))
    if inp.get('wheel'):
        # registered-message pair: exe frozen offsets / ours live offsets
        m.uc.mem_write(chit + (EXE_FIELD_16C if side == 'orig' else
                               layout.nested_offset(ctx['pdb'], 'CChitin',
                                                    ('field_16C',))),
                       pack('<i', 1))
        m.uc.mem_write(chit + (EXE_FIELD_170 if side == 'orig' else
                               layout.nested_offset(ctx['pdb'], 'CChitin',
                                                    ('field_170',))),
                       pack('<I', inp['msg']))
    if inp.get('qcap'):
        # registered QueryCancelAutoPlay id: exe frozen 0x17C / ours nested
        m.uc.mem_write(chit + (EXE_FIELD_17C if side == 'orig' else
                               layout.nested_offset(ctx['pdb'], 'CChitin',
                                                    ('m_nQueryCancelAutoPlayMsgID',))),
                       pack('<I', inp['qcap']))
    if inp.get('ime'):
        # IME-enable flag behind the shared 0x78DF3F gate
        m.uc.mem_write(chit + (EXE_FIELD_1A4 if side == 'orig' else
                               layout.nested_offset(ctx['pdb'], 'CChitin',
                                                    ('field_1A4',))),
                       pack('<i', inp['ime']))

    # --- stubs ---
    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # user32 seams: exe = stdcall USER32 imports hooked at their IAT
    # slot literals (kind 'iat'); ours = cdecl iwd2r_platform wrappers
    # hooked at their map bodies (kind 'code') -- same arg list, so the
    # stream names/args compare; IDC_ARROW == 0x7F00 both sides
    def seam(name, addr, nargs, **kw):
        if side == 'orig':
            stub(name, addr, 'stdcall', nargs, 4 * nargs, kind='iat', **kw)
        else:
            stub(name, addr, 'cdecl', nargs, 0, **kw)

    seam('LoadCursor', a('loadcursor'), 2, default={'ret': 0x62000000})
    seam('SetCursor', a('setcursor'), 1, default={'ret': 0x62000001})
    # paint pump seam: GetUpdateRect's ret is the stub-driven branch
    # (paint-pump 1 -> pump runs, paint-idle 0 -> skipped)
    seam('GetUpdateRect', a('getupdaterect'), 3, rets=[inp['upd']])
    # PAINTSTRUCT is a per-side stack cell -> mask that arg, hWnd full
    seam('BeginPaint', a('beginpaint'), 2,
         arg_masks=[None, 0], default={'ret': 0x62000010})
    seam('EndPaint', a('endpaint'), 2,
         arg_masks=[None, 0], default={'ret': 1})
    seam('DestroyWindow', a('destroywindow'), 1, default={'ret': 1})
    # default-arm tail seam: exe default arm 0x78DAA8 calls [0x84747C],
    # ours the iwd2r_platform wrapper; stub ret 0x1234 makes eaten(1) vs
    # passed(0x1234) loud
    seam('DefWindowProc', a('defwindowproc'), 4, default={'ret': 0x1234})

    # wheel-queue seam: receiver chitin+0x14C both sides, arg = wParam;
    # return value discarded by both arms
    stub('CPtrList::AddTail', a('addtail'), 'thiscall', 1, 4,
         default={'ret': 0})

    # FLIP: close-idyes rets IDYES(6) -> DestroyWindow fires;
    # queryend-idno rets 2 -> no DestroyWindow, plain return 0
    stub('AskCloseConfirmation', a('askclose'), 'thiscall', 0, 0,
         rets=[inp.get('confirm', 0)])

    # TERMINATOR: synthetic vtable slot 0x9C (exe destroy arm, ours the
    # same dispatch); noreturn halts both sides at the call and the
    # terminated-compare (ShutDown(-1, NULL, NULL)) is the check
    stub('CChitin::ShutDown', vt + 0x9C, 'thiscall', 3, 12,
         kind='iat', noreturn=True)

    if side == 'ours':
        for name, key, nargs, ret in _OWN:
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'cdecl', 'nargs': nargs, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': ret}})
    return m
