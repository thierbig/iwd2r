"""0x7C2E10 CImm::sub_7C2E10 -- IME native-mode teardown (blur path).

exe: 58-instruction thiscall(HWND), ret 4.  ImmGetContext (thunk
0x7de156) -> hImc in edi; NULL jumps straight to the epilogue 0x7c2ec1
WITHOUT releasing the context or resetting any field.  Non-NULL:
ImmGetConversionStatus (0x7de174) fills the caller's fdw slots, the
conversion dword is NATIVE-masked at BYTE width (and al,0xfe @0x7c2e42
-- value-identical to ours' dword &= ~IME_CMODE_NATIVE), then
ImmSetConversionStatus (0x7de168) pushes it back with the untouched
sentence dword -- these three values are the case's core compare (full
width: the mask result is observable in the stub args).  Language
dispatch: GetSystemDefaultLangID through IAT [0x847314] @0x7c2e50,
and eax,0x3ff, cmp 4 (Chinese: straight to the layout tail) vs cmp
0x11 (Japanese: ImmSetOpenStatus(hImc,FALSE) 0x7de16e first, then
falls into the same tail); anything else skips both.  Shared tail:
m_hKeyboardLayout [this+0x104] non-NULL -> ActivateKeyboardLayout
through IAT [0x847354] @0x7c2e7a with flags 8 (KLF_REORDER), always
ImmReleaseContext (0x7de14a), then the reset block: push "" literal
0x8c5cf8 / lea ecx,[this+0x138] / field_128=0 @0x7c2e92 INTERLEAVED
before operator=(char const*) 0x7fcd57 (the committed fix -- ours'
0x7c2cc0-shaped code used to leave it set), then [this+0x134] and
[this+0x130] in that order.

ours (map 0x629430 ?sub_7C2E10@CImm@@QAEXPAUHWND__@@@Z): same shape
from src/CImm.cpp:306 -- the field_128 order fix is already applied,
the switch arms match (Chinese skips ImmSetOpenStatus), and the
reset order is field_128, m_sCandidateList, field_134, field_130.
CImm offsets are exe-documented in OUR header (src/CImm.h /* 0104 */
m_hKeyboardLayout, /* 0128 */ field_128, 0130/0134/0138 CStrings),
the same class the proven c7c2ed0 pins with literals.

All imports stubbed both sides under one compared name: exe calls
jmp-thunks 0x7de1xx (kind code, stdcall pops) vs ours' cdecl
win32_stubs shims (map symbols, pop 0) -- the c7c2ed0 seam.  The two
IAT-indirect calls are planted per side: GetSystemDefaultLangID ->
STUB_PAGE+0x330 written into IAT 0x847314, ActivateKeyboardLayout ->
STUB_PAGE+0x340 into IAT 0x847354 (exe only; ours reaches its shim
by symbol).  operator=(char const*) is the c7c2ed0 stub verbatim:
arg_cstr records the "" token, assign_ecx stores the per-side literal
into the receiver (this+0x13x, inside the this watch so vptr_norm
equalizes the per-side literal pointers).  The three receivers compare
by address; the pre-seeded stale heap pointers at 0x130/0x134/0x138
make every assign visible in the final state (NULL-hImc set keeps
them -- that difference is the path proof).

'returns' is void: eax on the exe path is whatever the last
operator=/ImmReleaseContext left (per-side different by design).
"""

import struct

CASE = {
    'name': 'CImm::sub_7C2E10',
    'short': 'IME native-mode teardown',
    'exe': 0x7C2E10,
    'ours': ('map', '?sub_7C2E10@CImm@@QAEXPAUHWND__@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CImm',
    'this_size': 0x140,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,          # per-side "" literal pointers (0x8c5cf8)
    'returns': 'void',
    'extra': {
        'igc_orig': 0x7DE156,   # ImmGetContext thunk
        'igc_ours': ('map', '?ImmGetContext@@YAPAUHIMC__@@PAUHWND__@@@Z'),
        'igcs_orig': 0x7DE174,  # ImmGetConversionStatus thunk
        'igcs_ours': ('map', '?ImmGetConversionStatus@@YAHPAUHIMC__@@PAI1@Z'),
        'isc_orig': 0x7DE168,   # ImmSetConversionStatus thunk
        'isc_ours': ('map', '?ImmSetConversionStatus@@YAHPAUHIMC__@@II@Z'),
        'isos_orig': 0x7DE16E,  # ImmSetOpenStatus thunk
        'isos_ours': ('map', '?ImmSetOpenStatus@@YAHPAUHIMC__@@H@Z'),
        'irc_orig': 0x7DE14A,   # ImmReleaseContext thunk
        'irc_ours': ('map', '?ImmReleaseContext@@YAHPAUHWND__@@PAUHIMC__@@@Z'),
        'gsdl_ours': ('map', '?GetSystemDefaultLangID@@YAGXZ'),
        'akl_ours': ('map', '?ActivateKeyboardLayout@@YAPAUHKL__@@PAU1@I@Z'),
        'asg_orig': 0x7FCD57,   # exe operator=(char const*)
        'asg_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
    },
}

# exe IAT slots called through memory indirection (planted in build()).
_IAT_GSDL = 0x847314          # call dword ptr [0x847314] @0x7c2e50
_IAT_AKL = 0x847354           # call dword ptr [0x847354] @0x7c2e7a


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_orig' if side == 'orig' else '_ours')]

    this = blk_alloc(0x140)     # CImm
    vals = blk_alloc(8)
    GSDL_S = STUB_PAGE + 0x330  # exe-side planted langID stub
    AKL_S = STUB_PAGE + 0x340   # exe-side planted keyboard-layout stub

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x140,
                [('hWnd', vals + 0, 4, 'val')])
    m.uc.mem_write(vals + 0, pack('<I', 0x1234))            # hWnd token

    if side == 'orig':
        m.uc.mem_write(_IAT_GSDL, pack('<I', GSDL_S))
        m.uc.mem_write(_IAT_AKL, pack('<I', AKL_S))

    # Stale CString content the reset block overwrites: a heap blob
    # planted at an identical address both sides (BLK_PTR[0] = BLK_LO),
    # pointed to by all three CStrings.  The NULL-hImc set keeps these;
    # every other set flips them to the (normalized) "" literal.
    blob = m.preseed_heap(16, b'\x07\x00\x00\x00\x0f\x00\x00\x00' + b'old', 0)
    for slot in (0x130, 0x134, 0x138):
        m.set_this(slot, pack('<I', blob))
    # field_128 set, so the 0x7c2e92-style reset store is observable.
    m.set_this(0x128, pack('<I', 0x77))
    # m_hKeyboardLayout: inp['hkl_member'] (0 exercises both NULL skips).
    m.set_this(0x104, pack('<I', inp['hkl_member']))

    # imm32 imports: exe thunks are WINAPI stdcall (callee pops), ours'
    # map shims are cdecl (caller pops) -- pop N orig / 0 ours.
    igc_pop, igcs_pop, isc_pop, isos_pop, irc_pop = \
        (4, 12, 12, 8, 8) if side == 'orig' else (0, 0, 0, 0, 0)
    m.add_stub({'name': 'ImmGetContext', 'kind': 'code',
                'addr': a('igc'), 'conv': 'cdecl',
                'nargs': 1, 'pop': igc_pop,
                'arg_masks': [None], 'default': {'ret': inp['himc']}})
    m.add_stub({'name': 'ImmGetConversionStatus', 'kind': 'code',
                'addr': a('igcs'), 'conv': 'cdecl',
                'nargs': 3, 'pop': igcs_pop,
                # hImc kept (same both sides); the &fdw args are per-side
                # stack slots -- rets_writes targets use RAW stack args
                'arg_masks': [None, 0, 0],
                'rets': [1],
                'rets_writes': [[(1, [(inp['fdw'], 4)]),
                                 (2, [(inp['sent'], 4)])]]})
    m.add_stub({'name': 'ImmSetConversionStatus', 'kind': 'code',
                'addr': a('isc'), 'conv': 'cdecl',
                'nargs': 3, 'pop': isc_pop,
                # FULL-WIDTH: (hImc, fdwConversion & ~NATIVE, fdwSentence)
                # read back from the planted slots -- the mask is the
                # compare.  fdw=0x1 -> 0 pins it hard.
                'arg_masks': [None, None, None],
                'default': {'ret': 1}})
    m.add_stub({'name': 'ImmSetOpenStatus', 'kind': 'code',
                'addr': a('isos'), 'conv': 'cdecl',
                'nargs': 2, 'pop': isos_pop,
                # firing ONLY on the Japanese arm is the arm compare
                'arg_masks': [None, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'ImmReleaseContext', 'kind': 'code',
                'addr': a('irc'), 'conv': 'cdecl',
                'nargs': 2, 'pop': irc_pop,
                # NOT fired on the NULL-hImc path (exe 0x7c2e24 skips it)
                'arg_masks': [None, None], 'default': {'ret': 1}})
    m.add_stub({'name': 'GetSystemDefaultLangID', 'kind': 'code',
                'addr': a('gsdl') if side == 'ours' else GSDL_S,
                'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp['lang']}})
    m.add_stub({'name': 'ActivateKeyboardLayout', 'kind': 'code',
                'addr': a('akl') if side == 'ours' else AKL_S,
                # exe IAT call @0x7c2e7a is WINAPI stdcall (callee pops
                # 8); ours' shim is cdecl (caller cleans) -- same seam as
                # c7c2ed0's GetKeyboardLayout stub.
                'conv': 'cdecl', 'nargs': 2,
                'pop': (8 if side == 'orig' else 0),
                # (hKL from [this+0x104] -- same seed both sides, flags 8
                # = KLF_REORDER pinned full width)
                'arg_masks': [None, None],
                'default': {'ret': inp['hkl_member']}})

    # CString::operator=(char const*) -- c7c2ed0 verbatim: arg_cstr
    # records the "" token, assign_ecx stores the per-side literal into
    # the receiver; receivers this+0x138/0x134/0x130 compare by address,
    # vptr_norm equalizes the stored per-side literal pointers.
    m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                'addr': a('asg'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'arg_cstr': [False, True],
                'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    return m


SETS = {
    's01-null-himc': {
        'himc': 0, 'lang': 0x0411, 'hkl_member': 0x0E001104,
        'fdw': 0x00000019, 'sent': 0x00000008,
    },
    's02-jp-layout': {
        'himc': 0x40102030, 'lang': 0x0411, 'hkl_member': 0x0E001104,
        'fdw': 0x00000019, 'sent': 0x00000008,
    },
    's03-jp-null-layout': {
        'himc': 0x40102030, 'lang': 0x0411, 'hkl_member': 0,
        'fdw': 0x00000019, 'sent': 0x00000008,
    },
    's04-zh-layout': {
        'himc': 0x40102030, 'lang': 0x0804, 'hkl_member': 0x08040804,
        'fdw': 0x00000021, 'sent': 0x00000004,
    },
    's05-zh-null-layout': {
        'himc': 0x40102030, 'lang': 0x0804, 'hkl_member': 0,
        'fdw': 0x00000021, 'sent': 0x00000004,
    },
    's06-en-other-lang': {
        'himc': 0x40102030, 'lang': 0x0409, 'hkl_member': 0x04090409,
        'fdw': 0x00000019, 'sent': 0x00000008,
    },
    's07-fdw-native-only': {
        'himc': 0x40102030, 'lang': 0x0411, 'hkl_member': 0xE0010411,
        'fdw': 0x00000001, 'sent': 0xFFFFFFFF,
    },
}
