"""0x7C2680 CImm::sub_7C2680(HWND, LPARAM) [thiscall, void].

The IME composition-string handler: CSingleLock over CImm's embedded
CCriticalSection, ImmGetContext, ImmGetCompositionStringA(GCS_COMPSTR)
size probe, new CHAR[n+1], UTIL_ASSERT, fill + '\\0',
field_134 = buf; when lParam & GCS_COMPATTR: probe GCS_COMPATTR, on
!= 0 fill buf2 + '\\0' and DISCARD it (delete, no member assign on
either side); ImmReleaseContext; unlock.

Stream parity (exe addresses cited):
  - probe/fill GCS constants: exe pushes 8 (GCS_COMPSTR) at 0x7c26db
    (probe) and AGAIN at 0x7c2719 (fill), 0x10 (GCS_COMPATTR) at
    0x7c2746 (probe) and 0x7c277d (fill).  NO arg_masks on the stub --
    the constants compare FULL-WIDTH.
  - probe polarities: probe1 `test ebx,ebx; ja 0x7c26f0` (== 0 falls to
    the release arm 0x7c26e9 -> jmp 0x7c2798), probe2 `test ebx,ebx;
    jbe 0x7c2792` (== 0 skips straight to release) -- both are plain
    `!= 0` tests, matching ours' `!= 0` guards; a NEGATIVE probe length
    enters the alloc arm on BOTH sides.
  - lParam bit test: exe `mov al,[esp+0x34]; test al,0x10; je 0x7c2792`
    at 0x7c2737..40 (the delete arg is still pushed, so +4 onto the
    lParam slot) -- bit 0x10 of lParam, same as ours' lParam &
    GCS_COMPATTR.
  - field_134 assign: exe `lea ecx,[ebp+0x134]` 0x7c2721 + CString
    operator=(char const*) 0x7fcd57 @0x7c272c; ours field_134 =
    lpCompStr through ??4CString@@QAEAAV0@PBD@Z -- inline_ok stubs, the
    comparison rides their writes (the bump_new buffer pointer stores
    this-relative into field_134 identically per side).
  - the COMPATTR buffer is fetched and thrown away: exe fill 0x7c2780,
    `mov byte [esi+ebx],0` 0x7c2786, operator delete 0x7fc984
    @0x7c278a -- NO member assign; ours identical (fill, NUL, delete).
    A divergence here (e.g. ours storing the attrs) would DIFF.
  - assert arms: exe UtilAssert 0x780c00 @0x7c270f (__LINE__ 0x6d = 109)
    / @0x7c2773 (0x7c = 124) fire only if new returned NULL -- bump_new
    never NULLs, so they stay unreached on both sides.
  - release/unlock: IRC 0x7de14a @0x7c2798 on every non-null path,
    CSingleLock Unlock 0x7e6cf7 @0x7c27a1 (explicit) AND @0x7c27b2
    (dtor) on the normal path, dtor-Unlock only on the null-context
    path; ours' explicit lock.Unlock() + inlined-dtor Unlock matches
    2:1.  ret 8 epilogue @0x7c27c9.

Fixture seams (structural, not behavioural):
  - exe links CSingleLock out-of-line (ctor 0x7e6cbb @0x7c26ab, Lock
    0x7e6ce2 @0x7c26be via vcall [crit_vt+0xC], Unlock via dtor vcall
    [crit_vt+0x14]); ours inlines the guard and vcalls [crit_vt+0x4]/
    [crit_vt+0x8] directly.  One fake CCriticalSection vtable serves
    both slot conventions (Task-124 pattern; SEH3 prologue keeps
    EBP = THIS so [ebp+0x108] is the member CCriticalSection).
  - Imm* imports: exe thunks 0x7de156/0x7de150/0x7de14a stubbed kind
    'code'; ours routes through the platform win32_stubs wrappers
    (?ImmGetContext@@ / ?ImmGetCompositionStringA@@ /
    ?ImmReleaseContext@@ map symbols).  Per-side pops: the exe's thunks
    are WINAPI stdcall (callee pops IGC 4 / IGCS 16 / IRC 8), ours' are
    @@YA cdecl shims (caller pops 0).
  - per-set 'rets' scripts the probe/fill sequence in call order;
    'rets_writes' plants payloads at stack_args[2] (lpBuffer) on the
    fill calls only (probes pass NULL).
  - operator new/delete: bump_new / inline_ok delete (exe cdecl
    0x7fc95b + 0x7fc984, ours ??2@YAPAXI@Z + ??_V@YAXPAX@Z: delete[] of
    the CHAR arrays lowers to unsized array delete in our build).
  - CImm::m_cCriticalSection offset: ours read from the PDB and
    asserted against the exe's 0x108.
"""

import struct

CASE = {
    'name': 'CImm::sub_7C2680',
    'short': 'Imm::sub_7C2680',
    'exe': 0x7C2680,
    'ours': ('map', '?sub_7C2680@CImm@@QAEXPAUHWND__@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CImm',
    'this_size': 0x140,         # exe layout; field_134 + crit @0x108
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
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
        'nw_orig': 0x7FC95B,    # operator new
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'del_orig': 0x7FC984,   # operator delete
        'del_ours': ('map', '??_V@YAXPAX@Z'),   # unsized (array delete)
    },
}

_EXE_OFFS = {'crit': 0x108}     # CSingleLock ctor arg (exe 0x7c26a0/ab)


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

    # Imm32 imports.  'rets' scripts probe/fill in call order; NO
    # arg_masks -- the GCS constants (8 probe AND fill, 0x10 probe AND
    # fill) and the fill dwBufLen compare FULL-WIDTH.
    if side == 'orig':
        igc_pop, igcs_pop, irc_pop = 4, 16, 8
    else:
        igc_pop, igcs_pop, irc_pop = 0, 0, 0
    m.add_stub({'name': 'ImmGetContext', 'kind': 'code',
                'addr': addrs['igc_orig'] if side == 'orig'
                else addrs['igc_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': igc_pop,
                'arg_masks': [None], 'default': {'ret': inp['himc']}})
    m.add_stub({'name': 'ImmGetCompositionStringA', 'kind': 'code',
                'addr': addrs['igcs_orig'] if side == 'orig'
                else addrs['igcs_ours'],
                'conv': 'cdecl', 'nargs': 4, 'pop': igcs_pop,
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

    # CString operator=(char const*): exe assigns straight into the
    # member (no temp), ours likewise -- inline_ok, the buffer pointer
    # store rides through into field_134.
    m.add_stub({'name': 'CString::operator=(char*)', 'kind': 'code',
                'addr': addrs['asg_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'assign_ecx', 'deref': False, 'inline_ok': True})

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
# lpBuffer.  0x434241 = "ABC"; 0x02010001 = attr bytes 01 00 01 02.
_PAYLOAD_ABC = [(2, [(0x434241, 3)])]
_PAYLOAD_ATTR = [(2, [(0x02010001, 4)])]

SETS = {
    # full path: probe1 3 "ABC" -> field_134; lParam & 0x10 -> probe2 4
    # attrs "01 00 01 02" filled + freed, NO member assign
    'comp+attr': {
        'himc': 0x12345000, 'lparam': 0x18,
        'rets': [3, 3, 4, 4],
        'rets_writes': [[], _PAYLOAD_ABC, [], _PAYLOAD_ATTR],
    },
    # lParam bit 0x10 clear: probe2 never called, buffer 2 never filled
    'comp-only': {
        'himc': 0x12345000, 'lparam': 0x8,
        'rets': [3, 3],
        'rets_writes': [[], _PAYLOAD_ABC],
    },
    # probe1 == 0: release arm (exe ja 0x7c26e7 -> IRC @0x7c2798), no
    # alloc/fill/assign; probe2 skipped on both sides
    'empty-compstr': {
        'himc': 0x12345000, 'lparam': 0x18,
        'rets': [0],
        'rets_writes': [[]],
    },
    # compstr ok, probe2 == 0: fill1 + assign only, fill2 skipped
    # (exe jbe 0x7c2752 -> release)
    'attr-empty': {
        'himc': 0x12345000, 'lparam': 0x18,
        'rets': [3, 3, 0],
        'rets_writes': [[], _PAYLOAD_ABC, []],
    },
    # NULL context: no probe/fill/assign, no ImmReleaseContext call,
    # exactly one Lock + one (dtor) Unlock per side
    'null-context': {
        'himc': 0, 'lparam': 0x8,
        'rets': [],
        'rets_writes': [],
    },
}
