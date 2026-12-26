"""0x7B6A40 CVidBlitter::Reset(void) [thiscall].

Re-initializes the software blitter around an engine hand-off.  Exe flow
(this=edi):

  0x7b6a4a  ecx=[0x8cf6d8] (g_pChitin); edx=[ecx+0x3c4] (pActiveEngine)
  0x7b6a55  if edx: call [edx+0x18]      CWarp::EngineDeactivated (vtable slot)
  0x7b6a5e  byte [g_pChitin+0xe0] = 1    m_bReInitializing = TRUE
  0x7b6a6b  esi=[g_pChitin+0x948]        cVideo.m_pCurrentVidMode saved
  0x7b6a76  call 0x795230                CVideo::CleanUp (this=cVideo)
  0x7b6a81  [g_pChitin+0x948] = esi      restore
  0x7b6a8f  dl=[g_pChitin+0xe1]          m_bFullscreen
  0x7b6a97  call 0x78fde0                CChitin::GetWnd -> CWnd*; hWnd=[eax+0x1c]
  0x7b6ab6  call 0x7952c0                CVideo::Initialize(hWnd, m_bFullscreen)
  0x7b6ad3  if !eax: call 0x780c00       UtilAssert(342, file, "FALSE", msg)
  0x7b6ae9  then call [eax+0x9c]         g_pChitin->ShutDown(-1,0,0)  DEAD:
            UtilAssert itself calls ShutDown(line,file,text) at 0x780c67 and
            jmps to the abort path at 0x7e9bb9, so nothing after the
            `call 0x780c00` runs; ours' UTIL_ASSERT_MSG (src/CUtil.h:32)
            omits the dead tail and ours' CUtil::UtilAssert
            (src/CUtil.cpp:43) already does SuspendThreads+ShutDown+abort.
            Both sides stub UtilAssert noreturn=True: the run ends AT the
            call and run_case compares the two terminations.
  0x7b6af5  call 0x790570                CChitin::Resume
  0x7b6b0c  if edx: call [edx+0x14]      CWarp::EngineActivated (vtable slot)
  0x7b6b0f  byte [this+0xe6] = 0

Ours: src/CVidBlitter.cpp:91-119, branch-for-branch identical; compiled
GetSafeHwnd may be a call to CWnd::GetSafeHwnd or an inline read of
cWnd.m_hWnd -- both are fed the same hwnd plant, and both sides' window
probes are one-sided (exe GetWnd vs ours GetSafeHwnd) so inline_ok=True.

The engine virtuals are dispatched through a planted fake CWarp vtable
(c424bd0 idiom): slot values are scratch intercept addresses inside the
same vtable block, stubs named per virtual.  Pinning: both sides must
dispatch through EXACTLY offsets 0x14/0x18 of the planted table -- any
other slot reads a zero and faults, so the slot indices are verified, not
assumed.  Which real function each slot holds is pinned by the listing
(ours' src/CWarp.h:56-57 annotates /* 0014 */ EngineActivated,
/* 0018 */ EngineDeactivated, matching the exe) -- the stub intercept
addresses are scratch, not the real callee entry points.

Fixture: g_pChitin variable -> chitin block; chitin fields pActiveEngine
0x3c4, m_bReInitializing 0xe0, m_bFullscreen 0xe1, cVideo.m_pCurrentVidMode
0x948; ours' offsets asserted from the PDB (no ours-side literals).  The
vidmode save/restore is observed by prefilling a sentinel that the stubbed
CleanUp does not clear, so both sides' restore writes land in the write
sequence.  __LINE__/__FILE__ are non-portable compile facts (exe 342 /
ChVidSoftBlt.cpp vs ours' own file) -- masked to 0 in the UtilAssert
termination record; the assertion condition "FALSE" and the message text
are compared as C strings.
"""

CASE = {
    'name': 'CVidBlitter::Reset',
    'short': 'blitter-reset',
    'exe': 0x7B6A40,
    'ours': ('map', '?Reset@CVidBlitter@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': False,
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cleanup': 0x795230,
        'cleanup_ours': ('map', '?CleanUp@CVideo@@QAEXXZ'),
        'init': 0x7952C0,
        'init_ours': ('map', '?Initialize@CVideo@@QAEHPAUHWND__@@E@Z'),
        'getwnd': 0x78FDE0,
        'getwnd_ours': ('map', '?GetSafeHwnd@CWnd@@QBEPAUHWND__@@XZ'),
        'resume': 0x790570,
        'resume_ours': ('map', '?Resume@CChitin@@QAEXXZ'),
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CChitin')
        assert oo['pActiveEngine'][0] == 0x3C4
        assert oo['m_bReInitializing'][0] == 0xE0
        assert oo['m_bFullscreen'][0] == 0xE1
        off_eng = oo['pActiveEngine'][0]
        off_reinit = oo['m_bReInitializing'][0]
        off_fs = oo['m_bFullscreen'][0]
        off_vidmode = nested_offset(pdb, 'CChitin', ('cVideo', 'm_pCurrentVidMode'))
        assert off_vidmode == 0x948
        off_cwnd = oo['cWnd'][0]
        off_hwnd = nested_offset(pdb, 'CChitin', ('cWnd', 'm_hWnd'))
        assert off_hwnd == off_cwnd + 0x1C
    else:
        off_eng = 0x3C4
        off_reinit = 0xE0
        off_fs = 0xE1
        off_vidmode = 0x948
        off_hwnd = None  # exe reads [wnd+0x1c] of the GetWnd result
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    chi = blk_alloc(0x1000)
    wnd = blk_alloc(0x40)
    engine = blk_alloc(0x40)
    vtbl = blk_alloc(0x30)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(a('chitin'), struct.pack('<I', chi))
    if inp['engine']:
        m.uc.mem_write(chi + off_eng, struct.pack('<I', engine))
        m.uc.mem_write(engine, struct.pack('<I', vtbl))
        # slots 0x14/0x18 hold scratch intercept addresses inside the same
        # block; any other slot read would dispatch to zero and fault.
        m.uc.mem_write(vtbl + 0x14, struct.pack('<I', vtbl + 0x28))
        m.uc.mem_write(vtbl + 0x18, struct.pack('<I', vtbl + 0x2C))
    m.uc.mem_write(chi + off_reinit, struct.pack('<B', 0))
    m.uc.mem_write(chi + off_fs, struct.pack('<B', inp['fs']))
    m.uc.mem_write(chi + off_vidmode, struct.pack('<I', inp['vidmode']))
    m.uc.mem_write(wnd + 0x1C, struct.pack('<I', inp['hwnd']))
    if off_hwnd is not None:
        m.uc.mem_write(chi + off_hwnd, struct.pack('<I', inp['hwnd']))
    m.add_stub({'name': 'CWarp::EngineActivated', 'kind': 'code',
                'addr': vtbl + 0x28, 'conv': 'thiscall', 'nargs': 0})
    m.add_stub({'name': 'CWarp::EngineDeactivated', 'kind': 'code',
                'addr': vtbl + 0x2C, 'conv': 'thiscall', 'nargs': 0})
    m.add_stub({'name': 'CVideo::CleanUp', 'kind': 'code',
                'addr': a('cleanup'), 'conv': 'thiscall', 'nargs': 0})
    m.add_stub({'name': 'CVideo::Initialize', 'kind': 'code',
                'addr': a('init'), 'conv': 'thiscall', 'nargs': 2,
                'ret': inp['init_ret']})
    m.add_stub({'name': 'CChitin::GetWnd' if side == 'orig' else 'CWnd::GetSafeHwnd',
                'kind': 'code', 'addr': a('getwnd'), 'conv': 'thiscall',
                'nargs': 0, 'ret': wnd if side == 'orig' else inp['hwnd'],
                'inline_ok': True})
    m.add_stub({'name': 'CChitin::Resume', 'kind': 'code',
                'addr': a('resume'), 'conv': 'thiscall', 'nargs': 0})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': a('assert'), 'conv': 'cdecl', 'nargs': 4, 'pop': 16,
                'noreturn': True,
                'arg_masks': [0, 0, None, None],
                'arg_cstr': [False, False, True, True]})
    return m


SETS = {
    'set1-ok-engine':    dict(engine=1, fs=1, hwnd=0x00ABCD00, vidmode=0x11110000, init_ret=1),  # lint: ok HWND sentinel value, not an address
    'set2-no-engine':    dict(engine=0, fs=1, hwnd=0x00ABCD00, vidmode=0x11110000, init_ret=1),  # lint: ok HWND sentinel value, not an address
    'set3-init-fail':    dict(engine=1, fs=0, hwnd=0x00ABCD01, vidmode=0x22220000, init_ret=0),  # lint: ok HWND sentinel value, not an address
    'set4-hwnd-null':    dict(engine=1, fs=0, hwnd=0x00000000, vidmode=0x11110000, init_ret=1),
    'set5-fs0-vidmode':  dict(engine=1, fs=0, hwnd=0x00ABCD02, vidmode=0x33330000, init_ret=1),  # lint: ok HWND sentinel value, not an address
}
