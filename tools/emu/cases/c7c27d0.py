"""0x7C27D0 CImm::sub_7C27D0(HWND, BOOL) [thiscall, void].

The IME result-string handler: CSingleLock over CImm's embedded
CCriticalSection, ImmGetContext, ImmGetCompositionStringA(GCS_RESULTSTR)
size probe, new CHAR[n+1], UTIL_ASSERT, fill + '\\0',
field_130 = buf; when a3: probe GCS_RESULTCLAUSE, on != 0 fill buf2,
field_130 += CString(buf2), field_134 = "", m_sCandidateList = "",
g_pChitin->pActiveEngine->OnKeyDown(1); ImmReleaseContext; unlock.

Stream parity (exe addresses cited):
  - probe/fill GCS constants: exe pushes 0x800 at 0x7c282b AND AGAIN at
    0x7c287f (the fill re-uses GCS_RESULTSTR), 0x1000 at 0x7c28b3.
    ours' fill originally pushed GCS_COMPSTR (FIXED, src/CImm.cpp).
  - zero arm: probe1 == 0 -> exe 0x7c283c..47 writes field_130 = ""
    (push 0x8c5cf8; lea ecx,[ebp+0x130]; call 0x7fcd57) then releases.
    ours' je originally skipped the write silently (FIXED).
  - probe2 == 0 arm clears NOTHING on either side (exe jbe 0x7c2978,
    ours je 0x61a83c) -- only probe1 has the clear.
  - empty-literal assigns: exe image literal 0x8c5cf8 vs ours' image
    literal -- 'vptr_norm' zeroes both; the comparison asks "was
    field_130/134/138 assigned the empty literal", not which image.
  - g_pChitin chain: exe [0x8cf6d8] 0x7c2962, +0x3c4 0x7c296a, vcall
    [eax+0xac] 0x7c2972 (push 1 at 0x7c2967); ours identical offsets
    (0x61a827/0x61a82c/0x61a836).  OnKeyDown is the COMPARED callback.

Fixture seams (structural, not behavioural):
  - exe links CSingleLock out-of-line (ctor 0x7e6cbb, Lock 0x7e6ce2
    vcall [crit_vt+0xC], Unlock via dtor vcall [crit_vt+0x14]); ours
    inlines the guard and vcalls [crit_vt+0x4]/[crit_vt+0x8] directly.
    One fake CCriticalSection vtable serves both slot conventions.
  - the exe's temp CString is empty-init + operator=(char*) (0x7c2911);
    ours constructs CString(char*) -- exe's operator= and ours' ctor
    are inline_ok stubs, so the comparison rides their writes: the buf
    stores into field_130/134/138 (this-relative) and the += copy
    ([this+0x130] = buf2 through operator+= 0x7fcfe6 / ours
    ??YCString@@QAEAAV0@ABV0@@Z, COMPARED 1:1).  Temp-dtor 0x7fcc1a vs
    ours ??1CString@@QAE@XZ also 1:1 compared.
  - Imm* imports: exe thunks 0x7de156/0x7de150/0x7de14a stubbed kind
    'code'; ours has NO imm32.dll!...A import -- the engine's A-name
    calls route through platform win32_stubs wrappers
    (?ImmGetContext@@YAPA... 0x0089e780 / ?ImmGetCompositionStringA@@...
    0x0089e770 / ?ImmReleaseContext@@... 0x0089e7f0, which call the W
    IAT slots) -- stubbed kind 'code' at those map symbols so both
    compared streams stay A-shaped.  Per-set 'rets' script the
    probe/fill sequence; 'rets_writes' plant the payload at
    stack_args[2] (lpBuffer) on the fill calls only (probes pass NULL).
  - operator new/delete: bump_new / inline_ok delete (exe cdecl 0x7fc95b
    + 0x7fc984, ours ??2@YAPAXI@Z + ??_V@YAXPAX@Z unsized: delete[] of
    the CHAR arrays lowers to unsized array delete in our build), so the
    assert arms never fire; UtilAssert runs REAL both sides.
  - CImm::m_cCriticalSection offset: ours read from the PDB and
    asserted against the exe's 0x108 (CSingleLock ctor arg 0x7c27fb).
"""

import struct

CASE = {
    'name': 'CImm::sub_7C27D0',
    'short': 'Imm::sub_7C27D0',
    'exe': 0x7C27D0,
    'ours': ('map', '?sub_7C27D0@CImm@@QAEXPAUHWND__@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CImm',
    'this_size': 0x140,         # exe layout; field_130/134/138 + crit @0x108
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,          # = "" literals normalize per side
    'returns': 'void',
    'extra': {
        'igc_orig': 0x7DE156,   # ImmGetContext thunk
        'igc_ours': ('map', '?ImmGetContext@@YAPAUHIMC__@@PAUHWND__@@@Z'),
        'igcs_orig': 0x7DE150,  # ImmGetCompositionStringA thunk
        'igcs_ours': ('map', '?ImmGetCompositionStringA@@YAHPAUHIMC__@@'
                           'IPAXI@Z'),
        'irc_orig': 0x7DE14A,   # ImmReleaseContext thunk
        'irc_ours': ('map', '?ImmReleaseContext@@YAHPAUHWND__@@'
                            'PAUHIMC__@@@Z'),
        'asg_orig': 0x7FCD57,   # CString::operator=(const char*)
        'asg_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),  # ours-only: temp
        'plus_orig': 0x7FCFE6,  # CString::operator+=(const CString&)
        'plus_ours': ('map', '??YCString@@QAEAAV0@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,  # CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete
        'del_ours': ('map', '??_V@YAXPAX@Z'),   # unsized (array delete)
        'gch_orig': 0x8CF6D8,   # g_pChitin global
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

_EXE_OFFS = {'crit': 0x108}     # CSingleLock ctor arg (exe 0x7c27fb)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x140)     # CImm
    chit = blk_alloc(0x400)     # fake CChitin
    eng = blk_alloc(0xB4)       # fake pActiveEngine
    vt = blk_alloc(0x100)       # its vtable (OnKeyDown slot +0xAC)
    cvt = blk_alloc(0x20)       # fake CCriticalSection vtable
    LOCK_S = STUB_PAGE + 0x300
    UNLOCK_S = STUB_PAGE + 0x310
    ONKEY_S = STUB_PAGE + 0x320

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        o_crit = layout.our_offsets(pdb, 'CImm')['m_cCriticalSection'][0]
        assert o_crit == _EXE_OFFS['crit'], hex(o_crit)
    o_crit = _EXE_OFFS['crit']

    vals = blk_alloc(8)         # 'val' args live in a block; its DWORD is pushed
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x140,
                [('hwnd', vals + 0, 4, 'val'),
                 ('a3', vals + 4, 4, 'val')])
    m.uc.mem_write(vals + 0, pack('<I', inp['himc']))       # hwnd = fake HIMC
    m.uc.mem_write(vals + 4, pack('<I', inp['a3']))         # a3

    # g_pChitin -> pActiveEngine (+0x3C4) -> vptr (+0) -> OnKeyDown (+0xAC)
    m.uc.mem_write(chit + 0x3C4, pack('<I', eng))
    m.uc.mem_write(eng, pack('<I', vt))
    m.uc.mem_write(vt + 0xAC, pack('<I', ONKEY_S))
    m.uc.mem_write(addrs['gch_' + side], pack('<I', chit))
    # embedded CCriticalSection: fake vtable covering ours' slots +4/+8 and
    # the exe CSingleLock convention +0xC/+0x14 (m_pObject at CSingleLock+0)
    m.uc.mem_write(this + o_crit, pack('<I', cvt))
    for k in range(8):
        m.uc.mem_write(cvt + 4 * k, pack('<I', LOCK_S))
    m.uc.mem_write(cvt + 0x08, pack('<I', UNLOCK_S))
    m.uc.mem_write(cvt + 0x14, pack('<I', UNLOCK_S))

    # Imm32 imports.  'rets' scripts probe/fill in call order;
    # 'rets_writes' plants payloads at stack_args[2] (lpBuffer) on the
    # fill calls only -- probes pass NULL.  Conventions differ per side:
    # the exe's imm32 thunks are WINAPI stdcall (callee pops -- the exe's
    # null-path lea ecx,[esp+0x10] at 0x7c298c re-derives the CSingleLock
    # stack slot only if the hwnd arg was callee-popped), ours' map
    # symbols are @@YA cdecl shims (caller pops).
    if side == 'orig':
        igc_pop, igcs_pop, irc_pop = 4, 16, 8
    else:
        igc_pop, igcs_pop, irc_pop = 0, 0, 0
    m.add_stub({'name': 'ImmGetContext', 'kind': 'code',
                'addr': addrs['igc_orig'] if side == 'orig'
                else addrs['igc_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': igc_pop,
                # plain top-level 'ret' is DEAD on action-less stubs
                # (machine.py falls into spec.get('default', {})) -- the
                # first draft returned 0 and null-contexted every set
                'arg_masks': [None], 'default': {'ret': inp['himc']}})
    m.add_stub({'name': 'ImmGetCompositionStringA', 'kind': 'code',
                'addr': addrs['igcs_orig'] if side == 'orig'
                else addrs['igcs_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': igcs_pop,
                # NO arg_masks: the GCS constant (row-4 finding 1) and the
                # fill dwBufLen compare FULL-WIDTH -- masks would silently
                # hide exactly the differences this case pins
                'rets': list(inp['rets']),
                'rets_writes': list(inp['rets_writes'])})
    m.add_stub({'name': 'ImmReleaseContext', 'kind': 'code',
                'addr': addrs['irc_orig'] if side == 'orig'
                else addrs['irc_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': irc_pop,
                'arg_masks': [None, None], 'default': {'ret': 1}})

    # CCriticalSection Lock/Unlock: inline_ok both sides (exe vcalls
    # +0xC/+0x14, ours +4/+8); ret 1 so m_bAcquired drives the unlock.
    m.add_stub({'name': 'CCriticalSection::Lock', 'kind': 'code',
                'addr': LOCK_S, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 1},
                'inline_ok': True})
    m.add_stub({'name': 'CCriticalSection::Unlock', 'kind': 'code',
                'addr': UNLOCK_S, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'inline_ok': True})

    # The compared engine callback (fires only in a3 sets).
    m.add_stub({'name': 'CActiveEngine::OnKeyDown', 'kind': 'code',
                'addr': ONKEY_S, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 1}})

    # CString ops.  assign + ours' ctor inline_ok (stream seam); += and
    # dtor are 1:1 COMPARED calls whose writes carry the copy.
    m.add_stub({'name': 'CString::operator=(char*)', 'kind': 'code',
                'addr': addrs['asg_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': False, 'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'CString::ctor(char*)', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                    'action': 'assign_ecx', 'deref': False,
                    'inline_ok': True})
    m.add_stub({'name': 'CString::operator+=(CString&)', 'kind': 'code',
                'addr': addrs['plus_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx'})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 0})

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [0],
                'action': 'bump_new'})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'cdecl',
                'nargs': 2 if side == 'ours' else 1, 'pop': 0,
                'arg_masks': [0, 0], 'ret': 0, 'inline_ok': True})
    return m


# rets_writes items are (slot, [(value, nbytes), ...]) pairs -- slot 2 =
# lpBuffer.  0x434241/3B = "ABC"; 0x55534552/4B + 0x544C/2B = "RESULT".
_PAYLOAD_ABC = [(2, [(0x434241, 3)])]
_PAYLOAD_RESULT = [(2, [(0x55534552, 4), (0x544C, 2)])]

SETS = {
    # full path: probe1 3 "ABC" -> field_130; a3 -> probe2 6 "RESULT",
    # field_130 += "RESULT", field_134/m_sCandidateList cleared, OnKeyDown
    'result+clause': {
        'a3': 1, 'himc': 0x12345000,
        'rets': [3, 3, 6, 6],
        'rets_writes': [[], _PAYLOAD_ABC, [], _PAYLOAD_RESULT],
    },
    # a3 FALSE: probe2 never called, no += / clears / OnKeyDown
    'result-only': {
        'a3': 0, 'himc': 0x12345000,
        'rets': [3, 3],
        'rets_writes': [[], _PAYLOAD_ABC],
    },
    # probe1 == 0: zero arm field_130 = "" (0x7c283c..47), release, unlock;
    # probe2 skipped on both sides
    'empty-result': {
        'a3': 1, 'himc': 0x12345000,
        'rets': [0],
        'rets_writes': [[]],
    },
    # NULL context: no probe/fill/assign, no ImmReleaseContext call,
    # exactly one Lock + one Unlock per side
    'null-context': {
        'a3': 1, 'himc': 0,
        'rets': [],
        'rets_writes': [],
    },
}
