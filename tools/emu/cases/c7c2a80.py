"""0x7C2A80 CImm::HandleCandidateList(HWND, LPARAM) [thiscall, void].

The IME candidate-list handler: CSingleLock over CImm's embedded
CCriticalSection, m_dwState &= ~2 + m_sCandidateList = "", ImmGetContext,
bit-scan loop over lParam (index = first set bit), probe
ImmGetCandidateListA(hImc, index, NULL, 0), new CHAR[n], UTIL_ASSERT,
fill ImmGetCandidateListA(hImc, index, lpStr, n) -- NOTE the exe passes
the PROBED LENGTH as dwBufLen -- ParseCandidateList -> m_sCandidateList
(operator=(const CString&) on the returned temp), temp dtor, delete,
m_dwState |= 2, ImmReleaseContext, unlock.

Stream parity (exe addresses cited):
  - fill dwBufLen: exe reloads the probed nLength from [esp+0x30]
    (stored at 0x7c2b1b, reloaded + pushed at 0x7c2b4c..50) -- ours
    originally forwarded lParam here (FIXED, src/CImm.cpp).  The IGCL
    stub compares hImc/dwIndex/dwBufLen full-width, so the wrong
    dwBufLen is the finding this case pins.
  - no-bits path: the scan exhausts to index 32 -> exe 0x7c2b08 jumps
    straight to the release/unlock tail (no probe, no |= 2); probe==0
    path: release at 0x7c2b1f..23 without the parse/assign/|= 2.
  - null context: exe 0x7c2ae1 jumps to Unlock-only (0x7c2bb5), no
    ImmReleaseContext.
  - m_sCandidateList = "" clear: exe push 0x8c5cf8 / lea ecx,[esi+0x138]
    / call 0x7fcd57 at 0x7c2ac6..d2; ours operator=(char*) inline_ok
    (vptr_norm zeroes the "" literal per side).

Fixture seams (structural, not behavioural):
  - exe links CSingleLock out-of-line (ctor 0x7e6cbb, Lock 0x7e6ce2
    vcall [crit_vt+0xC], Unlock via dtor vcall [crit_vt+0x14]); ours
    inlines the guard and vcalls [crit_vt+0x4]/[crit_vt+0x8] directly.
    One fake CCriticalSection vtable serves both slot conventions.
  - ParseCandidateList returns CString BY VALUE: VC6 hands the callee a
    hidden sret stack arg and returns it in EAX (exe ret 8 at 0x7c2cb6).
    The stub uses 'ret': 'arg0' (stack_args[0] = the sret slot) on both
    sides so the operator=(const CString&) src and the temp dtor compare
    1:1 with the exe's shapes; the body is stubbed kind 'code' COMPARED.
  - operator=(const CString&) (exe 0x7fcd07) is a COMPARED stub whose
    assign_ecx write carries dst = temp-ptr; the copy content itself is
    unobservable by design (c4ab370 fixture mode).
  - Imm* imports: exe thunks 0x7de156/0x7de162/0x7de14a stubbed kind
    'code'; ours routes through platform win32_stubs wrappers (@@YA
    cdecl shims, 0x0089e770..0x0089e7f0 band) -- stubbed kind 'code' at
    those map symbols so both compared streams stay A-shaped.  Per-set
    'rets' script the probe/fill pair.  Conventions differ per side:
    the exe's imm32 thunks are WINAPI stdcall (callee pops: IGC 4 /
    IGCL 16 / IRC 8), ours' shims are cdecl (caller pops).  lpCandList
    (stack arg 2) is masked -- pointer identity is a bump-allocator
    artifact; the semantics ride dwIndex/dwBufLen.
  - operator new/delete: bump_new / inline_ok delete (exe cdecl 0x7fc95b
    + 0x7fc984, ours ??2@YAPAXI@Z + ??_V@YAXPAX@Z unsized: delete[] of
    the CHAR arrays lowers to unsized array delete in our build), so the
    assert arms never fire; UtilAssert runs REAL both sides.
  - CImm::m_cCriticalSection offset: ours read from the PDB and
    asserted against the exe's 0x108 (CSingleLock ctor arg 0x7c2aa8).
"""

import struct

CASE = {
    'name': 'CImm::HandleCandidateList',
    'short': 'Imm::HandleCandidateList',
    'exe': 0x7C2A80,
    'ours': ('map', '?HandleCandidateList@CImm@@QAEXPAUHWND__@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CImm',
    'this_size': 0x140,         # exe layout; m_sCandidateList + crit @0x108
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,          # "" literals normalize per side
    'returns': 'void',
    'extra': {
        'igc_orig': 0x7DE156,   # ImmGetContext thunk
        'igc_ours': ('map', '?ImmGetContext@@YAPAUHIMC__@@PAUHWND__@@@Z'),
        'igcl_orig': 0x7DE162,  # ImmGetCandidateListA thunk
        'igcl_ours': ('map', '?ImmGetCandidateListA@@YAIPAUHIMC__@@'
                            'IPAUCANDIDATELIST@@I@Z'),
        'irc_orig': 0x7DE14A,   # ImmReleaseContext thunk
        'irc_ours': ('map', '?ImmReleaseContext@@YAHPAUHWND__@@'
                            'PAUHIMC__@@@Z'),
        'asg_orig': 0x7FCD57,   # CString::operator=(const char*)
        'asg_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'asgc_orig': 0x7FCD07,  # CString::operator=(const CString&)
        'asgc_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'parse_orig': 0x7C2BD0,  # CImm::ParseCandidateList
        'parse_ours': ('map', '?ParseCandidateList@CImm@@QAE?AVCString@@'
                             'PAUCANDIDATELIST@@@Z'),
        'dtor_orig': 0x7FCC1A,  # CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete
        'del_ours': ('map', '??_V@YAXPAX@Z'),   # unsized (array delete)
    },
}

_EXE_OFFS = {'crit': 0x108}     # CSingleLock ctor arg (exe 0x7c2aa8)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x140)     # CImm
    cvt = blk_alloc(0x20)       # fake CCriticalSection vtable
    LOCK_S = STUB_PAGE + 0x300
    UNLOCK_S = STUB_PAGE + 0x310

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
                 ('lparam', vals + 4, 4, 'val')])
    m.uc.mem_write(vals + 0, pack('<I', inp['himc']))       # hwnd = fake HIMC
    m.uc.mem_write(vals + 4, pack('<I', inp['lparam']))

    # embedded CCriticalSection: fake vtable covering ours' slots +4/+8 and
    # the exe CSingleLock convention +0xC/+0x14 (m_pObject at CSingleLock+0)
    m.uc.mem_write(this + o_crit, pack('<I', cvt))
    for k in range(8):
        m.uc.mem_write(cvt + 4 * k, pack('<I', LOCK_S))
    m.uc.mem_write(cvt + 0x08, pack('<I', UNLOCK_S))
    m.uc.mem_write(cvt + 0x14, pack('<I', UNLOCK_S))

    # Imm32 imports.  'rets' scripts the probe/fill pair in call order.
    # Conventions differ per side: the exe's imm32 thunks are WINAPI
    # stdcall (callee pops -- IGCL pops all 16 bytes of its 4 args), ours'
    # map symbols are @@YA cdecl shims (caller pops).  lpCandList (arg 2)
    # is masked: pointer identity is a bump-allocator artifact, the
    # compared semantics are hImc / dwIndex / dwBufLen.
    if side == 'orig':
        igc_pop, igcl_pop, irc_pop = 4, 16, 8
    else:
        igc_pop, igcl_pop, irc_pop = 0, 0, 0
    m.add_stub({'name': 'ImmGetContext', 'kind': 'code',
                'addr': addrs['igc_orig'] if side == 'orig'
                else addrs['igc_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': igc_pop,
                'arg_masks': [None], 'default': {'ret': inp['himc']}})
    m.add_stub({'name': 'ImmGetCandidateListA', 'kind': 'code',
                'addr': addrs['igcl_orig'] if side == 'orig'
                else addrs['igcl_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': igcl_pop,
                'arg_masks': [None, None, 0, None],
                'rets': list(inp['rets'])})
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
                'ret': 0, 'inline_ok': True})

    # ParseCandidateList: CString-by-value sret stub, COMPARED.  'ret':
    # 'arg0' returns stack_args[0] = the hidden sret slot in EAX, the VC6
    # by-value-return convention, so the caller's operator=(const
    # CString&) src and the temp dtor stream match the exe's shapes.
    m.add_stub({'name': 'CImm::ParseCandidateList', 'kind': 'code',
                'addr': addrs['parse_orig'] if side == 'orig'
                else addrs['parse_ours'],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'ret': 'arg0'})

    # CString ops.  operator=(char*) (the "" clear) inline_ok; the
    # assignment from the ParseCandidateList temp is COMPARED with its
    # assign_ecx write carrying dst = temp-ptr; temp dtor COMPARED.
    m.add_stub({'name': 'CString::operator=(char*)', 'kind': 'code',
                'addr': addrs['asg_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': addrs['asgc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': False})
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


SETS = {
    # bit 0 set: probe 4 -> new/fill(dwBufLen=n)/ParseCandidateList/
    # assign/dtor/delete/|= 2/release/unlock
    'bit0-full': {'lparam': 0x1, 'himc': 0x12345000, 'rets': [4, 4]},
    # bit 3 set: larger probed nLength exercises the same path
    'bit3-full': {'lparam': 0x8, 'himc': 0x12345000, 'rets': [0x30, 0x30]},
    # no bits: scan exhausts to 32 -> release/unlock only, no probe
    'no-bits': {'lparam': 0, 'himc': 0x12345000, 'rets': []},
    # probe == 0: release at 0x7c2b1f without parse/assign/|= 2
    'probe-zero': {'lparam': 0x2, 'himc': 0x12345000, 'rets': [0]},
    # NULL context: Unlock only (exe 0x7c2ae1 -> 0x7c2bb5), no release
    'null-context': {'lparam': 0x1, 'himc': 0, 'rets': []},
}
