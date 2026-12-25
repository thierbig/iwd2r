"""0x78F0E0 CChitin::AsynchronousUpdate(UINT, UINT, DWORD, DWORD, DWORD) -> void.

The AI thread's input step.  Exe, in order: the AI counters (one second is
> 1000 ticks, unsigned); the wheel queue (0x78F1B1, whole notches go to
OnMouseWheel, the rest is queued again); the pointer (0x78F2AE), inside the
window, on its border, or on the desktop's border; Ctrl, Shift, Alt and Caps
Lock; the three buttons with their double-click test (0x78F61C, 0x78F7E1,
0x78F9B5); the virtual keys with their repeat (0x78FB6E); TimerUpdate and
TimerAsynchronousUpdate (0x78FC4D).

The arms ours had wrong until this case:
  0x78F4A5  a wheel turn sends OnMouseMove again though the pointer stood still
  0x78F328  the desktop's last column becomes SCREENWIDTH - 1, 0x78F36F its
            last row SCREENHEIGHT - 1
  0x78F3D3  outside the window m_bPointerUpdated is left alone
  0x78F5F4  Alt held on an engine that does not take it skips the virtual keys

Fixture: the engine is a vtable of recording stubs, so every handler shows up
with its arguments and in order.  The Win32 calls are stubbed on both sides;
the upper half of GetAsyncKeyState's result holds garbage, as only AX counts.
The whole CChitin object, the key table, the key flags and the pointer flag of
the video mode are compared.
"""

import struct

CASE = {
    'name': 'CChitin::AsynchronousUpdate',
    'short': 'AsynchronousUpdate',
    'exe': 0x78F0E0,
    'ours': ('map', '?AsynchronousUpdate@CChitin@@UAEXIIIII@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x1C60,
    'members': (
        'm_bReInitializing', 'm_bFullscreen', 'field_F9', 'field_FE',
        'field_4C', 'm_bExitRSThread', 'm_bEngineActive', 'pActiveEngine',
        'm_nTickCount', 'm_nAIElasped', 'm_nAIPerSec', 'nAUCounter',
        'm_nScreenWidth', 'm_nScreenHeight', 'field_E8', 'm_ptPointer',
        'm_bPointerUpdated', 'm_bInMouseWheelQueue', 'm_nWheelScrollLines',
        'm_mouseLButton', 'm_mouseRButton', 'm_mouseDblClickTime',
        'm_mouseDblClickSize', 'm_lMouseWheel', 'm_csPointerPosition', 'cWnd',
    ),
    'field_mapped': False,
    'extra': {
        'GetTickCount_orig': 0x847300,
        'GetTickCount_ours': ('map', '?GetTickCount@@YAIXZ'),
        'GetCursorPos_orig': 0x8474D4,
        'GetCursorPos_ours': ('map', '?GetCursorPos@@YAHPAUPOINT@@@Z'),
        'ScreenToClient_orig': 0x847470,
        'ScreenToClient_ours': ('map', '?ScreenToClient@@YAHPAUHWND__@@PAUPOINT@@@Z'),
        'GetAsyncKeyState_orig': 0x8474A8,
        'GetAsyncKeyState_ours': ('map', '?GetAsyncKeyState@@YAFH@Z'),
        'PtInRect_orig': 0x8474F8,
        'PtInRect_ours': ('map', '__imp__PtInRect@12'),
        'Enter_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'Leave_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'resume_orig': 0x788250,
        'resume_ours': ('map', '?ResumeServicing@CDimm@@QAEHXZ'),
        'remove_orig': 0x7FBE77,
        'remove_ours': ('map', '?RemoveHead@?$CList@PAXPAX@@QAEPAXXZ'),
        'delete_ours': ('map', '??3@YAXPAXI@Z'),
        'delete1_ours': ('map', '??3@YAXPAX@Z'),
        'tail_orig': 0x7FBE4E,
        'tail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}


MEMBERS = CASE['members']

# CWarp vtable slot: (name, stack arguments).  The slots are the exe's and
# ours keeps them (src/CWarp.h); any other slot ends the run.
ENGINE = {
    0x30: ('CheckSystemKeyCtrl', 0), 0x34: ('SetSystemKeyCtrl', 1),
    0x3C: ('CheckSystemKeyShift', 0), 0x40: ('SetSystemKeyShift', 1),
    0x48: ('CheckSystemKeyMenu', 0), 0x4C: ('SetSystemKeyMenu', 1),
    0x50: ('CheckSystemKeyCapsLock', 0), 0x54: ('SetSystemKeyCapsLock', 1),
    0x60: ('CheckMouseMove', 0), 0x64: ('OnMouseMove', 2),
    0x68: ('CheckMouseLButton', 0), 0x6C: ('OnLButtonDblClk', 2),
    0x70: ('OnLButtonDown', 2), 0x74: ('OnLButtonUp', 2),
    0x78: ('CheckMouseMButton', 0), 0x7C: ('OnMButtonDblClk', 2),
    0x80: ('OnMButtonDown', 2), 0x84: ('OnMButtonUp', 2),
    0x88: ('CheckMouseRButton', 0), 0x8C: ('OnRButtonDblClk', 2),
    0x90: ('OnRButtonDown', 2), 0x94: ('OnRButtonUp', 2),
    0x98: ('CheckMouseWheel', 0), 0x9C: ('OnMouseWheel', 4),
    0xA0: ('GetNumVirtualKeys', 0), 0xA4: ('GetVirtualKeys', 0),
    0xA8: ('GetVirtualKeysFlags', 0), 0xAC: ('OnKeyDown', 1),
    0xC0: ('TimerAsynchronousUpdate', 0), 0xC8: ('TimerUpdate', 0),
}
VK_LBUTTON, VK_RBUTTON, VK_MBUTTON = 1, 2, 4
VK_SHIFT, VK_CONTROL, VK_MENU = 0x10, 0x11, 0x12
HWND = 0x7788


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    engine, vt, mode = blk_alloc(0x20), blk_alloc(0x100), blk_alloc(0x100)
    critvt, keys, flags = blk_alloc(0x20), blk_alloc(0x40), blk_alloc(0x10)
    nodes = [blk_alloc(0x10) for _ in inp['wheel']]
    cells = [blk_alloc(4) for _ in range(5)]
    orig = side == 'orig'
    off = ctx['off'][side]
    hwnd_off, mode_off, inside_off = 0x1C, 4, 0xD8
    if not orig:
        import layout
        hwnd_off = layout.our_offsets(ctx['pdb'], 'CWnd')['m_hWnd'][0]
        mode_off = layout.our_offsets(ctx['pdb'], 'CWarp')['pVidMode'][0]
        inside_off = layout.our_offsets(ctx['pdb'], 'CVidMode')['m_bPointerInside'][0]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(f'a{i}', c, 4, 'val') for i, c in enumerate(cells)])
    uc = m.uc

    def put(name, data):
        m.set_this(off[name], data)

    def put32(name, *v):
        put(name, struct.pack('<%di' % len(v), *v))

    # the object
    put('m_bReInitializing', bytes([inp['reinit']]))
    put('m_bFullscreen', bytes([inp['full']]))
    put('field_F9', bytes([inp['edge']]))
    put('field_FE', struct.pack('<H', inp['caps']))
    put32('field_4C', inp['service'])
    put32('m_bExitRSThread', inp['rs_exit'])
    put32('m_bEngineActive', inp['active'])
    put32('pActiveEngine', engine if inp['engine'] else 0)
    put32('m_nTickCount', 5000)
    put32('m_nAIElasped', 41)
    put32('m_nAIPerSec', 7)
    put32('nAUCounter', 9)
    put32('m_nScreenWidth', 1920)
    put32('m_nScreenHeight', 1080)
    put32('field_E8', 200, 100, 1000, 700)
    put32('m_ptPointer', *inp['last'])
    put32('m_bPointerUpdated', 1)
    put32('m_bInMouseWheelQueue', inp['wheel_busy'])
    put32('m_nWheelScrollLines', 3)
    put32('m_mouseLButton', VK_LBUTTON)
    put32('m_mouseRButton', VK_RBUTTON)
    put32('m_mouseDblClickTime', 15)
    put32('m_mouseDblClickSize', 5, 7)
    for b in 'LRM':
        put32(f'm_bMouse{b}ButtonDown', inp['down'])
        put32(f'm_mouse{b}DblClickPoint', *inp['click_at'])
        put32(f'm_mouse{b}DblClickCount', inp['click_age'])
    uc.mem_write(this + off['cWnd'] + hwnd_off, struct.pack('<I', HWND))
    # the wheel queue: nodes {next, previous, data} behind {vtable, head,
    # tail, count}, the same on both sides
    for i, (node, w) in enumerate(zip(nodes, inp['wheel'])):
        uc.mem_write(node, struct.pack('<3I', nodes[i + 1] if i + 1 < len(nodes) else 0,
                                       nodes[i - 1] if i else 0, w & 0xFFFFFFFF))
    wheel = this + off['m_lMouseWheel']
    if nodes:
        uc.mem_write(wheel + 4, struct.pack('<3I', nodes[0], nodes[-1], len(nodes)))
    # the pointer's critical section: MFC has Lock/Unlock at +0xC/+0x14,
    # compat at +4/+8
    lock, unlock = STUB_PAGE + 0x300, STUB_PAGE + 0x320
    uc.mem_write(critvt + (0xC if orig else 4), struct.pack('<I', lock))
    uc.mem_write(critvt + (0x14 if orig else 8), struct.pack('<I', unlock))
    uc.mem_write(this + off['m_csPointerPosition'], struct.pack('<I', critvt))
    # the engine
    trip = STUB_PAGE + 0x340
    uc.mem_write(vt, struct.pack('<I', trip) * 0x40)
    uc.mem_write(engine, struct.pack('<I', vt))
    uc.mem_write(engine + mode_off, struct.pack('<I', mode if inp['mode'] else 0))
    uc.mem_write(mode + inside_off, struct.pack('<I', 0x55))
    for i, k in enumerate(inp['keys']):
        # CKeyInfo {repeatCount, keyCode, repeatDelay, repeatRate, pad}
        uc.mem_write(keys + 8 * i, struct.pack('<I4B', *k, 0))
    rets = {'GetNumVirtualKeys': 0xABCD0000 | len(inp['keys']),
            'GetVirtualKeys': keys, 'GetVirtualKeysFlags': flags}
    for slot, (name, nargs) in ENGINE.items():
        at = STUB_PAGE + 0x400 + slot
        uc.mem_write(vt + slot, struct.pack('<I', at))
        if name.startswith('Check'):
            ret = int(name not in inp['refuse'])
        else:
            ret = rets.get(name, 0)
        spec = {'name': 'CWarp::' + name, 'kind': 'code', 'addr': at,
                'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                'default': {'ret': ret}}
        if name == 'OnKeyDown':
            spec['arg_masks'] = [None, 0xFFFF]     # a SHORT
        m.add_stub(spec)
    m.add_stub({'name': 'another engine slot', 'kind': 'code', 'addr': trip,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'noreturn': True})
    # inline_ok: the lock bookkeeping itself is fixture scaffolding — the exe
    # locks through the MFC CCriticalSection wrapper, ours through the compat
    # EnterCriticalSection/LeaveCriticalSection shim — so the entries drop
    # from the compared call stream on both sides instead of desyncing it
    m.add_stub({'name': 'Lock', 'kind': 'code', 'addr': lock,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'default': {'ret': 1},
                'inline_ok': True})
    m.add_stub({'name': 'Unlock', 'kind': 'code', 'addr': unlock,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'default': {'ret': 1},
                'inline_ok': True})

    # the platform calls: imports in the exe, cdecl functions in ours
    def platform(name, nargs, action):
        m.add_stub({'name': name, 'kind': 'iat' if orig else 'code',
                    'addr': addrs[f'{name}_{side}'], 'conv': 'cdecl',
                    'nargs': nargs, 'pop': 4 * nargs if orig else 0,
                    'action': action})

    def cursor(mach, raw):
        mach.uc.mem_write(raw[0], struct.pack('<2i', *inp['cursor']))
        return 1, []

    def to_client(mach, raw):
        x, y = struct.unpack('<2i', mach.uc.mem_read(raw[1], 8))
        mach.uc.mem_write(raw[1], struct.pack('<2i', x - 200, y - 100))
        return 1, [raw[0], x, y]

    def in_rect(mach, raw):
        r = struct.unpack('<4i', mach.uc.mem_read(raw[0], 16))
        x, y = struct.unpack('<2i', struct.pack('<2I', *raw[1:3]))
        return int(r[0] <= x < r[2] and r[1] <= y < r[3]), None

    platform('GetTickCount', 0, lambda mach, raw: (inp['tick'], []))
    platform('GetCursorPos', 1, cursor)
    platform('ScreenToClient', 2, to_client)
    platform('GetAsyncKeyState', 1, lambda mach, raw: (
        0x12340000 | inp['state'].get(raw[0], 0), [raw[0]]))
    # both sides reach PtInRect as a user32 import: the exe calls through its
    # IAT (0x8474F8), ours calls through __imp__PtInRect@12 (ours 0x4a28ec
    # `call dword ptr [slot]` — the compat CRect::PtInRect wrapper is a thin
    # dllimport shim, not an inline body as this case first assumed); stub
    # this side's slot with the same model, inline_ok absorbs the wrapper
    # asymmetry (RequestTile precedent)
    m.add_stub({'name': 'PtInRect', 'kind': 'iat',
                'addr': addrs['PtInRect_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 12, 'action': in_rect,
                'inline_ok': True})
    if not orig:
        # ours' compat CRITICAL_SECTION wraps a std::mutex, whose CRT lock
        # cannot run in the emu (the exe locks through the MFC wrapper, which
        # the fake Lock/Unlock vtable above already stubs); record nothing —
        # the CS bookkeeping is not compared
        for nm in ('Enter', 'Leave'):
            m.add_stub({'name': nm + 'CriticalSection', 'kind': 'code',
                        'addr': addrs[nm + '_ours'], 'conv': 'cdecl',
                        'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                        'inline_ok': True})
        # ours' wheel drain takes the turn off m_lMouseWheel with the compat
        # CList::RemoveHead inlined at the call site (it never reaches the
        # RemoveHead address stubbed below), and that inline copy frees the
        # node through the statically linked CRT delete — the exe's list keeps
        # freed nodes for reuse, so this call is ours-side only; swallow it
        # (the planted blocks are not real heap: CRT free would walk garbage)
        # and drop it from the compared stream
        for nm, nargs in (('delete_ours', 2), ('delete1_ours', 1)):
            m.add_stub({'name': 'operator delete', 'kind': 'code',
                        'addr': addrs[nm], 'conv': 'cdecl',
                        'nargs': nargs, 'pop': 0, 'inline_ok': True})
    m.add_stub({'name': 'CDimm::ResumeServicing', 'kind': 'code',
                'addr': addrs['resume_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})

    def remove_head(mach, raw):
        # the exe's list keeps freed nodes for reuse and ours deletes them:
        # unlink the head without the bookkeeping
        head, _tail, count = struct.unpack('<3I', mach.uc.mem_read(raw[0] + 4, 12))
        nxt, _prev, data = struct.unpack('<3I', mach.uc.mem_read(head, 12))
        new = [(4, nxt), (0xC, count - 1)] + ([] if nxt else [(8, 0)])
        for o, v in new:
            mach.uc.mem_write(raw[0] + o, struct.pack('<I', v))
            mach._rec_write(raw[0] + o, 4, v)
        return data, None
    m.add_stub({'name': 'RemoveHead', 'kind': 'code',
                'addr': addrs['remove_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': remove_head})
    m.add_stub({'name': 'AddTail', 'kind': 'code',
                'addr': addrs['tail_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4})

    m.at_end.append(lambda: ['the keys and their flags', [
        bytes(uc.mem_read(keys, 0x40)), bytes(uc.mem_read(flags, 0x10))]])
    m.at_end.append(lambda: ['pointer inside', struct.unpack(
        '<I', uc.mem_read(mode + inside_off, 4))[0]])
    return m


# The window's client area is (200,100)-(1000,700) on a 1920x1080 desktop.
_BASE = dict(reinit=0, full=0, edge=0, caps=0, service=0, rs_exit=0, active=1,
             engine=1, mode=1, last=(300, 200), cursor=(500, 300), wheel=(),
             wheel_busy=0, down=0, click_at=(300, 200), click_age=100,
             refuse=(), state={}, keys=(), tick=5500)
_UP, _WAS, _DOWN, _NEW = 0, 1, 0x8000, 0x8001


def _buttons(s):
    return {VK_LBUTTON: s, VK_RBUTTON: s, VK_MBUTTON: s}


def _wheel(*deltas):
    return tuple((d & 0xFFFF) << 16 | (0x10 + i) for i, d in enumerate(deltas))


_NOKEYS = ('CheckSystemKeyCtrl', 'CheckSystemKeyShift', 'CheckSystemKeyMenu',
           'CheckSystemKeyCapsLock')
_NOBUTTONS = ('CheckMouseLButton', 'CheckMouseRButton', 'CheckMouseMButton')
# (repeatCount, keyCode, repeatDelay, repeatRate)
_KEYS = ((0, 0x41, 10, 3), (5, 0x42, 10, 3), (9, 0x43, 10, 3),
         (11, 0x44, 10, 3), (12, 0x45, 10, 3), (4, 0x46, 0, 1))


SETS = {k: dict(_BASE, **v) for k, v in {
    # gates
    'reinitializing': dict(reinit=1),
    'not-active': dict(active=0),
    'no-engine': dict(engine=0),
    'servicing': dict(service=1, active=0),
    'servicing-exit': dict(service=1, rs_exit=1, active=0),
    'second-at-1000': dict(tick=6000, active=0),
    'second-at-1001': dict(tick=6001, active=0),
    'tick-wrapped': dict(tick=100, active=0),
    # the pointer inside the window
    'still': dict(),
    'moved': dict(last=(1, 2)),
    'moved-refused': dict(last=(1, 2), refuse=('CheckMouseMove',)),
    'moved-no-mode': dict(last=(1, 2), mode=0),
    'border-left': dict(edge=1, cursor=(200, 300)),
    'border-right': dict(edge=1, cursor=(999, 300)),
    'border-top': dict(edge=1, cursor=(500, 100)),
    'border-bottom': dict(edge=1, cursor=(500, 699)),
    'border-off': dict(edge=0, cursor=(200, 300)),
    'border-full': dict(edge=1, full=1, cursor=(200, 300)),
    'full-outside-rect': dict(full=1, cursor=(1100, 750)),
    # the pointer outside the window
    'out-no-edge': dict(cursor=(0, 540)),
    'out-middle': dict(edge=1, cursor=(1500, 800)),
    'out-middle-again': dict(edge=1, cursor=(1500, 800), last=(-1, -1)),
    'out-left': dict(edge=1, cursor=(0, 540)),
    'out-right': dict(edge=1, cursor=(1919, 540)),
    'out-right-again': dict(edge=1, cursor=(1919, 540), last=(799, 299)),
    'out-top': dict(edge=1, cursor=(960, 0)),
    'out-bottom': dict(edge=1, cursor=(960, 1079)),
    'out-corner': dict(edge=1, cursor=(1919, 1079)),
    'out-corner-left': dict(edge=1, cursor=(0, 1079)),
    'out-no-mode': dict(edge=1, cursor=(1919, 540), mode=0),
    'out-refused': dict(edge=1, cursor=(0, 0), refuse=('CheckMouseMove',)),
    # the wheel
    'wheel-forward': dict(wheel=_wheel(120)),
    'wheel-back': dict(wheel=_wheel(-240)),
    'wheel-sum': dict(wheel=_wheel(120, 120, -40)),
    'wheel-rest': dict(wheel=_wheel(100)),
    'wheel-rest-back': dict(wheel=_wheel(-100, -60)),
    'wheel-cancels': dict(wheel=_wheel(120, -120)),
    'wheel-refused': dict(wheel=_wheel(120), refuse=('CheckMouseWheel',)),
    'wheel-busy': dict(wheel=_wheel(120), wheel_busy=1),
    'wheel-moved': dict(wheel=_wheel(120), last=(1, 2)),
    'wheel-outside': dict(wheel=_wheel(120), cursor=(1500, 800), last=(-1, -1)),
    'wheel-no-move': dict(wheel=_wheel(120), refuse=('CheckMouseMove',)),
    # the system keys
    'keys-held': dict(state={VK_CONTROL: _DOWN, VK_SHIFT: _WAS, VK_MENU: _DOWN}, caps=1),
    'keys-refused': dict(state={VK_CONTROL: _DOWN, VK_SHIFT: _DOWN}, refuse=_NOKEYS, caps=1),
    'caps-other-bit': dict(caps=0xFFFE),
    'alt-refused': dict(state={VK_MENU: _DOWN, 0x41: _NEW, **_buttons(_NEW)},
                        refuse=('CheckSystemKeyMenu',), keys=_KEYS),
    'alt-taken': dict(state={VK_MENU: _DOWN, 0x41: _NEW, **_buttons(_NEW)}, keys=_KEYS),
    'alt-up-refused': dict(state={0x41: _NEW, **_buttons(_NEW)},
                           refuse=('CheckSystemKeyMenu',), keys=_KEYS),
    # the buttons
    'press': dict(state=_buttons(_NEW)),
    'press-outside': dict(state=_buttons(_NEW), cursor=(1500, 800)),
    'press-refused': dict(state=_buttons(_NEW), refuse=_NOBUTTONS),
    'press-double': dict(state=_buttons(_NEW), click_age=3),
    'press-double-13': dict(state=_buttons(_NEW), click_age=13),
    'press-double-14': dict(state=_buttons(_NEW), click_age=14),
    'press-near': dict(state=_buttons(_NEW), click_age=3, click_at=(302, 203)),
    'press-far-x': dict(state=_buttons(_NEW), click_age=3, click_at=(303, 200)),
    'press-far-x-left': dict(state=_buttons(_NEW), click_age=3, click_at=(297, 200)),
    'press-far-y': dict(state=_buttons(_NEW), click_age=3, click_at=(300, 204)),
    'press-far-y-up': dict(state=_buttons(_NEW), click_age=3, click_at=(300, 196)),
    'tap': dict(state=_buttons(_WAS)),
    'tap-double': dict(state=_buttons(_WAS), click_age=3),
    'tap-far': dict(state=_buttons(_WAS), click_age=3, click_at=(0, 0)),
    'hold': dict(state=_buttons(_DOWN), down=1),
    'release': dict(state=_buttons(_UP), down=1),
    'release-tapped': dict(state=_buttons(_WAS), down=1),
    # the virtual keys
    'vk-none': dict(keys=_KEYS),
    'vk-new': dict(keys=_KEYS, state={k: _NEW for k in range(0x41, 0x47)}),
    'vk-tapped': dict(keys=_KEYS, state={k: _WAS for k in range(0x41, 0x47)}),
    'vk-held': dict(keys=_KEYS, state={k: _DOWN for k in range(0x41, 0x47)}),
    'vk-off-screen': dict(keys=_KEYS, cursor=(1500, 800), state={0x41: _NEW, 0x44: _NEW}),
}.items()}
