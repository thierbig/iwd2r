"""
CChitin::InitializeVariables (exe 0x7902C0) -- the ~60-lane field
initializer plus the OS-metrics prologue.  The compared artifact is the
write stream over `this` (fill 0xAA so the zero stores are visible) plus
the call records: 5x GetSystemMetrics, GetDoubleClickTime, 3x
SystemParametersInfoA (pvParam is &field, written by the stub from a
set table), FindWindowA("MouseZ", "Magellan MSWHEEL"), 3x
RegisterWindowMessageA (wheel message strings, compared by arg_cstr
content -- each side passes its own .rdata literal), 2x SendMessageA,
then srand(time(NULL)); rand().

Callee plumbing per side:
- exe: user32 imports via IAT (kind 'iat' writes the magic into the
  slot, so the mov ebp/edi,[slot]; call reg thunks land on the stub),
  stdcall, pop = 4*nargs.  CRT time/srand/rand are direct cdecl calls
  (0x7e9946/0x7e8153/0x7e8160), pop 0 -- the caller's fused
  `add esp,8` does the cleanup.
- ours: the platform shims are C++-mangled cdecl wrappers
  (?GetSystemMetrics@@YAHH@Z family in window.obj, ?iwd2r_time@@YA_JPA_J@Z
  family in msvc_time/msvc_rand.obj), stubbed kind 'code' at the map
  symbol, pop 0 (cdecl caller cleanup).

TIMER_UPDATES_PER_SECOND: exe reads 30 from .data @0x8b9e48; ours' is a
runtime static (?TIMER_UPDATES_PER_SECOND@CChitin@@2IA), planted = 30
via the map symbol.  Without the plant ours would divide by zero in the
dblclick/speed math.

No vtable is planted: the body makes no virtual calls.  The SPI pvParam
records normalize as 'blk+0x1942'-family tokens on both sides (exe
lea [esi+0x1942/0x1946/0x168]; ours identical -- this is the block's
first allocation), so the compare pins the three member offsets without
any ours-side literal.

Store-granularity note: exe (VC6) stores three BOOL bytes at 0xe0/0xe1
individually where ours fuses word [0xe0]=0x0100; expect EQUAL(state)
demotions on that lane, values identical.
"""

import struct

CASE = {
    'name': 'CChitin::InitializeVariables',
    'short': 'field-zeroing prologue + OS metrics/wheel registration; '
             'srand(time(NULL)); rand() tail',
    'exe': 0x7902C0,
    'ours': ('map', '?InitializeVariables@CChitin@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'gsm_orig': 0x8474e4,
        'gdt_orig': 0x84745c,
        'spi_orig': 0x84746c,
        'fwa_orig': 0x847460,
        'rwm_orig': 0x847464,
        'sma_orig': 0x847468,
        'time_orig': 0x7e9946,
        'srand_orig': 0x7e8153,
        'rand_orig': 0x7e8160,
        'gsm_ours': ('map', '?GetSystemMetrics@@YAHH@Z'),
        'gdt_ours': ('map', '?GetDoubleClickTime@@YAIXZ'),
        'spi_ours': ('map', '?SystemParametersInfoA@@YAHIIPAXI@Z'),
        'fwa_ours': ('map', '?FindWindowA@@YAPAUHWND__@@PBD0@Z'),
        'rwm_ours': ('map', '?RegisterWindowMessageA@@YAIPBD@Z'),
        'sma_ours': ('map', '?SendMessageA@@YAHPAUHWND__@@IIH@Z'),
        'time_ours': ('map', '?iwd2r_time@@YA_JPA_J@Z'),
        'srand_ours': ('map', '?iwd2r_srand@@YAXI@Z'),
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'tps_ours': ('map', '?TIMER_UPDATES_PER_SECOND@CChitin@@2IA'),
    },
}

# Indices as pushed by BOTH binaries: 0x10/0x11 screen, 0x24/0x25
# double-click size, 0x17 swap.  platform/win32_api.h:214 pins
# SM_CXFULLSCREEN=16 / SM_CYFULLSCREEN=17 to keep ours pushing the exe's
# values (SDK names would be 48/49 -- deliberate, kept).
SM_BASE = {16: 1024, 17: 768, 36: 8, 37: 8, 23: 0}
SPI_BASE = {0x16: 2, 0xA: 15, 0x68: 6}
REG_BASE = {
    'MSWHEEL_ROLLMSG': 0x8100,
    'MSH_WHEELSUPPORT_MSG': 0x8101,
    'MSH_SCROLL_LINES_MSG': 0x8102,
}
SEND_BASE = {0x8101: 5, 0x8102: 9}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.uc.mem_write(this, bytes([0xAA]) * CASE['this_size'])
    if side == 'ours':
        m.uc.mem_write(addrs['tps_ours'], struct.pack('<I', 30))
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    sm = dict(SM_BASE)
    sm.update(inp.get('sm', {}))
    spi = dict(SPI_BASE)
    spi.update(inp.get('spi', {}))
    spi_ok = inp.get('spi_ok', True)
    dt = inp.get('dt', 750)
    hwnd = inp.get('hwnd', 0x61000300)
    reg = dict(REG_BASE)
    reg.update(inp.get('reg', {}))
    send = dict(SEND_BASE)
    send.update(inp.get('send', {}))

    def a_gsm(mach, raw):
        return sm.get(raw[0], 0x2A), mach._rec_args({'nargs': 1}, raw)

    def a_gdt(mach, raw):
        return dt, mach._rec_args({'nargs': 0}, raw)

    def a_spi(mach, raw):
        ret = 0
        if spi_ok and raw[0] in spi:
            mach.uc.mem_write(raw[2], struct.pack('<I', spi[raw[0]]))
            ret = 1
        return ret, mach._rec_args({'nargs': 4}, raw)

    def a_fwa(mach, raw):
        return hwnd, mach._rec_args({'nargs': 2, 'arg_cstr': [True, True]},
                                    raw)

    def a_rwm(mach, raw):
        name = mach._cstr_at(raw[0])[len('cstr:'):]
        return reg.get(name, 0x8199), \
            mach._rec_args({'nargs': 1, 'arg_cstr': [True]}, raw)

    def a_sma(mach, raw):
        return send.get(raw[1], 0), mach._rec_args({'nargs': 4}, raw)

    def a_time(mach, raw):
        return 0x5F000000, mach._rec_args({'nargs': 1}, raw)

    def a_srand(mach, raw):
        return 0, mach._rec_args({'nargs': 1}, raw)

    def a_rand(mach, raw):
        return 0x12345678, mach._rec_args({'nargs': 0}, raw)

    # (extra key, stub name, nargs, exe conv, exe kind, action, arg_cstr)
    # exe user32 imports hook their IAT slots (kind 'iat'); exe CRT
    # time/srand/rand are direct .text call targets -> kind 'code'.
    api = [
        ('gsm', 'GetSystemMetrics', 1, 'stdcall', 'iat', a_gsm, None),
        ('gdt', 'GetDoubleClickTime', 0, 'stdcall', 'iat', a_gdt, None),
        ('spi', 'SystemParametersInfoA', 4, 'stdcall', 'iat', a_spi, None),
        ('fwa', 'FindWindowA', 2, 'stdcall', 'iat', a_fwa, [True, True]),
        ('rwm', 'RegisterWindowMessageA', 1, 'stdcall', 'iat', a_rwm, [True]),
        ('sma', 'SendMessageA', 4, 'stdcall', 'iat', a_sma, None),
        ('time', 'time', 1, 'cdecl', 'code', a_time, None),
        ('srand', 'srand', 1, 'cdecl', 'code', a_srand, None),
        ('rand', 'rand', 0, 'cdecl', 'code', a_rand, None),
    ]
    for key, name, nargs, conv, kind, act, cstr in api:
        exe = side != 'ours'
        spec = {
            'name': name,
            'addr': addrs[key + ('_orig' if exe else '_ours')],
            'kind': kind if exe else 'code',
            'conv': conv if exe else 'cdecl',
            'nargs': nargs,
            'action': act,
            'pop': (4 * nargs if conv == 'stdcall' else 0) if exe else 0,
        }
        if cstr:
            spec['arg_cstr'] = cstr
        m.add_stub(spec)
    return m


SETS = {
    'defaults': {},
    'dblclick-zero': {'dt': 0},
    'spi-fail': {'spi_ok': False},
    'swap-buttons': {'sm': {23: 1}},
    'wheel-nomagellan': {'hwnd': 0},
    'wheel-nosupport': {'reg': {'MSH_WHEELSUPPORT_MSG': 0}},
}
