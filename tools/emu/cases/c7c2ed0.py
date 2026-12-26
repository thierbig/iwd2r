"""0x7C2ED0 CImm::sub_7C2ED0 -- IME result-string picker.

exe: VC6 sret thiscall (arg0 = hidden CString*, arg1 = hWnd, ret 8, EAX =
sret on every path via mov esi,[esp+0x34] / mov eax,esi @0x7c300c).
NULL ImmGetContext -> copy the "" temp into sret (0x7c2f1a block).
Japanese default UI language (PRIMARYLANGID & 0x3ff == 0x11, GSDL IAT
[0x847314]): ImmGetConversionStatus, NATIVE|KATAKANA -> katakana literal
0x8bda44, else hiragana 0x8bda34, assigned DIRECTLY INTO SRET
(0x7c2f60/0x7c2f75 arms) -- hImc leaks (no ImmReleaseContext).
Chinese (0x11 not taken, cmp ax,4 @0x7c2f87 -> 0x7c2f9f): GetKeyboardLayout
IAT [0x847418] (hKL hardcoded 0, push eax @0x7c2fac), ImmGetDescriptionA
into CHAR[5] (nMaxCount 5 pinned, sz[4]=0 clamp @0x7c2fc1), non-empty ->
operator=(char const*) 0x7fcd57 of the description, empty -> "En" 0x8bda30,
ImmReleaseContext (the ONLY arm that releases), copy ctor temp -> sret.
Any other language: "" literal 0x8c5cf8 assigned directly into sret
(0x7c2f8d arm), no IGCS/GKL/IGD/IRC -- also leaks.

All CString construction/assignment is inline_ok both sides: the exe's
shared literal init/assign body 0x7fcc88 (entry temp "" AND the kata/hira/
unknown into-sret assigns) plus operator=(char const*) 0x7fcd57, vs ours'
ctor/operator= split; vptr_norm normalizes the per-side literal pointers.
The arm choice is pinned by the COMPARED imm32/lang call streams (which
callees fire per set) and the content by rets_writes payloads.

sret is placed INSIDE the this watch (this+0x120, well clear of the
+0x108 CCriticalSection this class carries) so the CString-lowering
writes it receives land in the 'this' region, where vptr_norm zeroes
the per-side image literal pointers (machine.py zap(): only 'this'/'heap'
records are normalized -- an 'arg:sret' block keeps raw per-side
pointers and can never compare).  The placement is a fixture choice,
not a masked difference: the write PATTERN (which offsets, what widths)
still compares, and the arm identity is pinned by the call stream's
arg_cstr tokens -- each literal/assign stub derefs its pushed char*
arg and records 'cstr:<bytes>', so kata vs hira vs "" vs "En" vs the
description all carry distinct tokens and a wrong arm is a real DIFF.
The NULL/Chinese paths' copy ctor is stubbed assign_ecx deref=True so
the temp's pointer still reaches sret (c4ab370 waiver-2 shape).
'returns': 'ptr' compares EAX = the sret slot both sides.
"""

import struct

CASE = {
    'name': 'CImm::sub_7C2ED0',
    'short': 'IME result-string picker',
    'exe': 0x7C2ED0,
    'ours': ('map', '?sub_7C2ED0@CImm@@QAE?AVCString@@PAUHWND__@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CImm',
    'this_size': 0x140,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,          # per-side "" / kata / hira literals
    # the return value is a 4-byte MFC CString (one m_pchData store each,
    # c529490 m_sVisualEffect shape) at sret = this+0x120: compare its
    # CONTENT through the pointer and drop the pointer-field writes —
    # otherwise the per-side allocated buffer address (e.g. ours'
    # operator=("ABCD") stores 0x100FF0D8 vs the exe copy ctor's
    # 0x100FF0E0) is an allocator-noise DIFF at sret+0.
    'strings': [{'orig': 0x120, 'ours': 0x120, 'ours_shape': 'tstring',
                 'orig_span': (0x120, 0x124),
                 'ours_span': (0x120, 0x124)}],
    'returns': 'ptr',
    'extra': {
        'igc_orig': 0x7DE156,   # ImmGetContext thunk
        'igc_ours': ('map', '?ImmGetContext@@YAPAUHIMC__@@PAUHWND__@@@Z'),
        'igcs_orig': 0x7DE174,  # ImmGetConversionStatus thunk
        'igcs_ours': ('map', '?ImmGetConversionStatus@@YAHPAUHIMC__@@PAI1@Z'),
        'igd_orig': 0x7DE17A,   # ImmGetDescriptionA thunk
        'igd_ours': ('map', '?ImmGetDescriptionA@@YAIPAUHKL__@@PADI@Z'),
        'irc_orig': 0x7DE14A,   # ImmReleaseContext thunk
        'irc_ours': ('map', '?ImmReleaseContext@@YAHPAUHWND__@@PAUHIMC__@@@Z'),
        'gsdl_ours': ('map', '?GetSystemDefaultLangID@@YAGXZ'),
        'gkl_ours': ('map', '?GetKeyboardLayout@@YAPAUHKL__@@I@Z'),
        'lit_orig': 0x7FCC88,   # exe literal init/assign (shared body)
        'asg_orig': 0x7FCD57,   # exe operator=(char const*)
        'lit_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'asg_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cpy_orig': 0x7FC98F,   # exe copy ctor (temp -> sret)
        'cpy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,  # CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

# exe IAT slots called through memory indirection (planted in build()).
_IAT_GSDL = 0x847314          # call dword ptr [0x847314] @0x7c2f37
_IAT_GKL = 0x847418           # call dword ptr [0x847418] @0x7c2fb1


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_orig' if side == 'orig' else '_ours')]

    this = blk_alloc(0x140)     # CImm (this function never touches it)
    sret = this + 0x120         # returned CString (arg0, 'ref'): inside the
    # this watch so vptr_norm normalizes the per-side literal pointers the
    # CString-lowering stores write into it (see docstring)
    vals = blk_alloc(4)         # 'val' cell for hWnd
    vals = blk_alloc(4)         # 'val' cell for hWnd
    GSDL_S = STUB_PAGE + 0x330  # exe-side planted langID stub
    GKL_S = STUB_PAGE + 0x340   # exe-side planted keyboard-layout stub

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x140,
                [('sret', sret, 0x10, 'ref'),
                 ('hWnd', vals + 0, 4, 'val')])
    m.uc.mem_write(vals + 0, pack('<I', 0x1234))            # hWnd token

    if side == 'orig':
        m.uc.mem_write(_IAT_GSDL, pack('<I', GSDL_S))
        m.uc.mem_write(_IAT_GKL, pack('<I', GKL_S))

    # imm32/lang imports: the exe's thunks are WINAPI stdcall (callee pops),
    # ours' map symbols are @@YA cdecl shims (caller pops) except
    # GetKeyboardLayout/GetSystemDefaultLangID which are @@YAG stdcall both
    # sides.
    igc_pop, igcs_pop, igd_pop, irc_pop = \
        (4, 12, 12, 8) if side == 'orig' else (0, 0, 0, 0)
    m.add_stub({'name': 'ImmGetContext', 'kind': 'code',
                'addr': a('igc'), 'conv': 'cdecl',
                'nargs': 1, 'pop': igc_pop,
                'arg_masks': [None], 'default': {'ret': inp['himc']}})
    m.add_stub({'name': 'GetSystemDefaultLangID', 'kind': 'code',
                'addr': a('gsdl') if side == 'ours' else GSDL_S,
                'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp['lang']}})
    m.add_stub({'name': 'ImmGetConversionStatus', 'kind': 'code',
                'addr': a('igcs'), 'conv': 'cdecl',
                'nargs': 3, 'pop': igcs_pop,
                # hImc kept (same both sides); the &fdw args are per-side
                # stack slots -- rets_writes targets use RAW stack_args
                'arg_masks': [None, 0, 0],
                'rets': [1],
                'rets_writes': [[(1, [(inp['fdw'], 4)]),
                                 (2, [(inp['sent'], 4)])]]})
    m.add_stub({'name': 'GetKeyboardLayout', 'kind': 'code',
                'addr': a('gkl') if side == 'ours' else GKL_S,
                # exe IAT call @0x7c2fb1 is WINAPI stdcall (callee pops 4);
                # ours' shim ?GetKeyboardLayout@@YAPAUHKL__@@I@Z is cdecl
                # (caller cleans: add esp,4 @0x61acb5 in the built exe) --
                # pop 4 on ours desyncs esp so the zh arm's IGD slot-1 reads
                # nMaxCount (5) as the buffer pointer and rets_writes faults.
                'conv': 'cdecl', 'nargs': 1,
                'pop': (4 if side == 'orig' else 0),
                'arg_masks': [None], 'default': {'ret': inp['hkl']}})
    m.add_stub({'name': 'ImmGetDescriptionA', 'kind': 'code',
                'addr': a('igd'), 'conv': 'cdecl',
                'nargs': 3, 'pop': igd_pop,
                # exe passes hKL=0 hardcoded, ours passes its GKL return --
                # mask arg0; &szDescription is a per-side stack slot;
                # nMaxCount stays FULL-WIDTH: the 5 is exactly what this
                # function pins (sizeof(szDescription))
                'arg_masks': [0, 0, None],
                'rets': [1],
                'rets_writes': [[(1, list(inp['desc']))]]})
    m.add_stub({'name': 'ImmReleaseContext', 'kind': 'code',
                'addr': a('irc'), 'conv': 'cdecl',
                'nargs': 2, 'pop': irc_pop,
                # kept full-width: firing only on the Chinese arm IS the
                # comparison (exe/ours both leak on jp/unknown)
                'arg_masks': [None, None], 'default': {'ret': 1}})

    # CString ops, all inline_ok (stream seam -- exe's shared literal
    # init/assign 0x7fcc88 vs ours' ctor/operator= split, documented in
    # 7C27D0.md).  assign_ecx stores the pushed literal pointer through
    # ECX; vptr_norm normalizes the per-side image pointers once the store
    # lands in the 'this' region.  arg_cstr derefs the pushed char* and
    # records the pointed-to bytes: kata/hira/""/"En"/description carry
    # distinct tokens, so the arm choice compares even though the raw
    # per-side literal addresses never can.
    m.add_stub({'name': 'CString::literal(char const*)', 'kind': 'code',
                'addr': addrs['lit_orig'] if side == 'orig'
                else addrs['lit_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'arg_cstr': [False, True],
                'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                'addr': addrs['asg_orig'] if side == 'orig'
                else addrs['asg_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'arg_cstr': [False, True],
                'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    # copy ctor (NULL/Chinese paths copy temp -> sret): deref=True copies
    # the temp's own pointer dword (its image literal) into the sret slot.
    m.add_stub({'name': 'CString::CString(CString const&)', 'kind': 'code',
                'addr': a('cpy'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': True, 'inline_ok': True})
    # dtor: inline_ok both sides -- ours' MSVC2022 inlines the trivial
    # CString dtor on the NRVO path (one fewer compared call than the exe,
    # whose 0x7FCC1A fires once per set), the same compiler-traffic seam
    # class as the literal/copy-ctor stubs above (documented in 7C2ED0.md).
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    return m


SETS = {
    # NULL IME context: only ImmGetContext fires; "" copied temp -> sret.
    'null-context': dict(himc=0, lang=0x0411, fdw=3, sent=1,
                         hkl=0x04110411, desc=[(0, 1)]),
    # Japanese, NATIVE|KATAKANA -> katakana literal straight into sret,
    # no ImmReleaseContext (leak on both sides).
    'jp-katakana': dict(himc=0xBEEF00, lang=0x0411, fdw=3, sent=1,  # lint: ok fake HIMC handle value, not an address
                        hkl=0x04110411, desc=[(0, 1)]),
    # Japanese, NATIVE only -> hiragana literal.
    'jp-hiragana': dict(himc=0xBEEF00, lang=0x0411, fdw=1, sent=1,  # lint: ok fake HIMC handle value, not an address
                        hkl=0x04110411, desc=[(0, 1)]),
    # Chinese, non-empty keyboard description -> that description, and the
    # ONLY ImmReleaseContext.
    'zh-desc': dict(himc=0xBEEF00, lang=0x0804, fdw=3, sent=1,  # lint: ok fake HIMC handle value, not an address
                    hkl=0x08040804, desc=[(0x44434241, 4), (0, 1)]),
    # Chinese, empty description -> "En" fallback.
    'zh-empty': dict(himc=0xBEEF00, lang=0x0804, fdw=3, sent=1,  # lint: ok fake HIMC handle value, not an address
                     hkl=0x08040804, desc=[(0, 1)]),
    # Any other default UI language: "" into sret, no IGCS/GKL/IGD/IRC.
    'unknown-lang': dict(himc=0xBEEF00, lang=0x0409, fdw=3, sent=1,  # lint: ok fake HIMC handle value, not an address
                         hkl=0x04090409, desc=[(0, 1)]),
}
