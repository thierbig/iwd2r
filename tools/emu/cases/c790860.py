"""Differential emu case: CChitin::SelectEngine (exe 0x790860).

Engine handoff: NULL arg -> immediate ret 4; otherwise
EnterCriticalSection(field_3AC), m_bEngineActive = 0, then on the old
engine: EngineDeactivated, and with a pVidMode: stash it as pPrevVidMode
+ DeactivateVideoMode(pNew->pVidMode); drain the mouse-wheel queue under
the m_bInMouseWheelQueue once-guard (RemoveAll); refresh the three
dbl-click counters from m_mouseDblClickTime and probe
GetAsyncKeyState(mouseL/mouseR/VK_MBUTTON); copy the new engine's key
array re-probing GAS per m_keyCode into m_repeatCount; swap
pLastEngine/pActiveEngine; ActivateVideoMode(pPrevVidMode, cWnd.m_hWnd,
m_bFullscreen); cVidBlitter.Init(); EngineActivated; m_bEngineActive = 1;
LeaveCriticalSection.

Sets: full swap with 2 keys (GAS 0x8000 -> repeatCount set); no old
engine, 0 keys (straight to the swap, pPrevVidMode stays NULL -- exe
0x790870 zero-inits the stack slot before every branch); old engine with
NULL pVidMode (Deactivate arm skipped, pPrevVidMode stays NULL); latched
once-guard (RemoveAll skipped, guard stays 1); NULL arg0 (NO
EnterCriticalSection, nothing stored); negative key count 0xFFFF as
SHORT + GAS ret 0 (count loop skipped by both `jle`/`nKeys > 0`, only
the 3 mouse probes fire, repeatCount never written).

Disclosed deviations, none stepped around:
- ours' CObList::RemoveAll is header-inline (compat/mfc_list.h) while
  the exe calls out-of-line 0x7FB278: the wheel list is seeded EMPTY so
  ours' inlined walk does nothing observable, and the exe-side stub
  carries inline_ok (0x7FB278's block walk is NULL-tolerant, c481eb0
  precedent).  The observable is the once-guard's store/undo pair,
  compared via the m_bInMouseWheelQueue member.
- EnterCriticalSection/LeaveCriticalSection: the CRITICAL_SECTION is a
  kernel object, its contents are never compared (arg masked); the call
  stream itself (order + count, incl. their ABSENCE on the NULL-arg
  arm) is the observable.  exe stdcall imports pop 4, ours' cdecl
  wrappers pop 0 (c7912f0 pattern).
- ActivateVideoMode's 3rd arg is MASKED: the exe pushes bl with dirty
  upper bits (leftover arg0 pointer above the m_bFullscreen byte loaded
  at 0x790973), ours pushes a zero-extended BOOL -- the dirt is a
  compiler artifact of the exe's ebx reuse, not ported semantics, and
  no set can make the two agree without inventing it.  Args 1/2
  (pPrevVidMode fixture-or-NULL, the seeded m_hWnd) are compared raw.
- GetAsyncKeyState returns one shared inp value for the whole pass
  (mouse probes + key re-probes), so m_repeatCount lands as (gas != 0)
  for both entries; the ARGUMENTS are compared unmasked, so the probe
  order (mouseL, mouseR, VK_MBUTTON literal 4, then each m_keyCode) is
  still pinned.
- CVidBlitter::Init is recorded unmasked on both sides (exe direct
  0x7B6960; ours QAE via ILT thunk): ecx is cVideo.cVidBlitter on both
  sides, so the record doubles as a live nested-offset check against
  the exe's 0x7F2.
- Engine fixtures carry synthetic vtables (kind='iat' stubs at
  vt+slot, c790fe0 pattern); slot numbers match on both sides by the
  CWarp.h/CVidMode.h vtable comments (0x14/0x18, 0x5C/0x6C, 0xA0/0xA4).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x790860 listing /tmp/t110/exe790860.txt)
EXE_ACTIVEFLAG_OFF = 0x48     # m_bEngineActive store 0x790892
EXE_GUARD_OFF = 0x148         # m_bInMouseWheelQueue
EXE_ACTIVE_OFF = 0x3C4        # pActiveEngine
EXE_CS_OFF = 0x3AC            # field_3AC (CRITICAL_SECTION)
EXE_MOUSEL_OFF = 0x04
EXE_MOUR_OFF = 0x08
EXE_DBLTIME_OFF = 0x3C
EXE_HWND_OFF = 0x94           # cWnd.m_hWnd (cWnd at 0x78 + 0x1C)
EXE_FS_OFF = 0xE1             # m_bFullscreen byte
HWND = 0xAB1234               # seeded m_hWnd pin # lint: ok fixture handle value, not an address
DBLTIME = 0x2A                # seeded m_mouseDblClickTime pin

CASE = {
    'name': 'CChitin::SelectEngine',
    'short': 'SelectEngine: CS bracket + m_bEngineActive=0, old-engine '
             'teardown (EngineDeactivated / DeactivateVideoMode / '
             'wheel-queue once-guard / 3 dbl-click counters + GAS '
             'probes / key-array re-probe), pLastEngine+pActiveEngine '
             'swap, ActivateVideoMode, cVidBlitter.Init, '
             'EngineActivated, m_bEngineActive=1; NULL-arg arm enters '
             'nothing',
    'exe': 0x790860,
    'ours': ('map', '?SelectEngine@CChitin@@UAEXPAVCWarp@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': ('m_bEngineActive', 'm_mouseLDblClickCount',
                'm_mouseRDblClickCount', 'm_mouseMDblClickCount',
                'm_bInMouseWheelQueue', 'pActiveEngine'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'void',
    'extra': {
        'enter_orig': 0x8472CC,
        'enter_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'leave_orig': 0x8472C8,
        'leave_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'gas_orig': 0x8474A8,
        'gas_ours': ('map', '?GetAsyncKeyState@@YAFH@Z'),
        'removeall_orig': 0x7FB278,          # exe CObList::RemoveAll
        'init_orig': 0x7B6960,               # exe CVidBlitter::Init
        'init_ours': ('map', '?Init@CVidBlitter@@QAEXXZ'),
    },
}

W = dict(old=1, vidold=1, guard=0, nkeys=2, gas=0x8000, argnull=0)
SETS = {
    's1-full-swap-keys2': dict(W),
    's2-no-old-no-keys':  dict(W, old=0, nkeys=0),
    's3-old-no-vidmode':  dict(W, vidold=0),
    's4-guard-latched':   dict(W, guard=1),
    's5-null-engine':     dict(W, argnull=1),
    's6-neg-count-gas0':  dict(W, nkeys=0xFFFF, gas=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    this = blk_alloc(CASE['this_size'])
    arg0 = blk_alloc(0x40)                 # CWarp fixture (value may be NULL)
    old = blk_alloc(0x40)                  # pActiveEngine fixture
    vid_old, vid_new = blk_alloc(0x20), blk_alloc(0x20)
    keys = blk_alloc(0x20)                 # 2 x CKeyInfo {u32,BYTE,BYTE,BYTE}
    vt, vt_old, vt_vid_old = blk_alloc(0x100), blk_alloc(0x100), blk_alloc(0x100)
    vt_arg, vt_vid_new = blk_alloc(0x100), blk_alloc(0x100)
    argval = blk_alloc(4)                  # push slot: 'val' reads [argval]; the
    #   fixture itself (arg0) needs +0 for its vptr seed, so the pushed
    #   pointer lives in its own 4-byte block (a 'val' push of arg0 itself
    #   would push [arg0] = the vtable pointer, not the fixture address)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pNewEngine', argval, 4, 'val')])
    m.set_arg('pNewEngine', 0, pack('<I', 0 if inp['argnull'] else arg0))

    # planted reads: exe offsets are frozen listing literals; ours resolve
    # live from the build PDB (names per src/CChitin.h)
    if side == 'orig':
        actflag, guard = EXE_ACTIVEFLAG_OFF, EXE_GUARD_OFF
        active, cs = EXE_ACTIVE_OFF, EXE_CS_OFF
        mousel, mour, dbltime = EXE_MOUSEL_OFF, EXE_MOUR_OFF, EXE_DBLTIME_OFF
        hwnd, fs = EXE_HWND_OFF, EXE_FS_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        wnd = layout.our_offsets(pdb, 'CWnd')
        actflag = ch['m_bEngineActive'][0]
        guard = ch['m_bInMouseWheelQueue'][0]
        active = ch['pActiveEngine'][0]
        cs = ch['field_3AC'][0]
        mousel = ch['m_mouseLButton'][0]
        mour = ch['m_mouseRButton'][0]
        dbltime = ch['m_mouseDblClickTime'][0]
        hwnd = ch['cWnd'][0] + wnd['m_hWnd'][0]
        fs = ch['m_bFullscreen'][0]

    m.uc.mem_write(this, pack('<I', vt))     # vptr unused: no virtuals on this
    m.uc.mem_write(this + actflag, pack('<I', 1))
    m.uc.mem_write(this + guard, pack('<I', inp['guard']))
    m.uc.mem_write(this + active, pack('<I', old if inp['old'] else 0))
    m.uc.mem_write(this + mousel, pack('<I', 0x41))
    m.uc.mem_write(this + mour, pack('<I', 0x42))
    m.uc.mem_write(this + dbltime, pack('<I', DBLTIME))
    m.uc.mem_write(this + hwnd, pack('<I', HWND))
    m.uc.mem_write(this + fs, bytes([1]))
    # engine fixtures: vptrs + pVidMode; pLastEngine stays 0 both sides
    m.uc.mem_write(old, pack('<I', vt_old))
    m.uc.mem_write(old + 4, pack('<I', vid_old if inp['vidold'] else 0))
    m.uc.mem_write(arg0, pack('<I', vt_arg))
    m.uc.mem_write(arg0 + 4, pack('<I', vid_new))
    m.uc.mem_write(vid_old, pack('<I', vt_vid_old))
    m.uc.mem_write(vid_new, pack('<I', vt_vid_new))
    # CKeyInfo[2]: m_repeatCount seed (overwritten when the loop runs)
    # + m_keyCode probe bytes
    m.uc.mem_write(keys, pack('<IIII', 0xAAAAAAAA, 0x41, 0xAAAAAAAA, 0x42))

    # synthetic CWarp/CVidMode vtables, identical address both sides
    m.add_stub({'name': 'CWarp::EngineDeactivated', 'kind': 'iat',
                'addr': vt_old + 0x18, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0})
    m.add_stub({'name': 'CVidMode::DeactivateVideoMode', 'kind': 'iat',
                'addr': vt_vid_old + 0x6C, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4})
    m.add_stub({'name': 'CWarp::GetNumVirtualKeys', 'kind': 'iat',
                'addr': vt_arg + 0xA0, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': inp['nkeys']}})
    m.add_stub({'name': 'CWarp::GetVirtualKeys', 'kind': 'iat',
                'addr': vt_arg + 0xA4, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': keys}})
    m.add_stub({'name': 'CVidMode::ActivateVideoMode', 'kind': 'iat',
                'addr': vt_vid_new + 0x5C, 'conv': 'thiscall', 'nargs': 3,
                'pop': 12, 'arg_masks': [None, None, None, 0]})
    m.add_stub({'name': 'CWarp::EngineActivated', 'kind': 'iat',
                'addr': vt_arg + 0x14, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0})

    # ---- exe/ours paired stubs, identical NAME per side ----
    # Not compared: ours also locks the list of wheel turns.
    m.add_stub({'name': 'EnterCriticalSection',
                'inline_ok': True,
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['enter_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    # Not compared: ours also locks the list of wheel turns.
    m.add_stub({'name': 'LeaveCriticalSection',
                'inline_ok': True,
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['leave_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'GetAsyncKeyState',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['gas_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'arg_masks': [None], 'default': {'ret': inp['gas']}})
    if side == 'orig':
        # ours inlines RemoveAll (compat/mfc_list.h) so there is no ours-side
        # call to stub — WATCH the exe's real 0x7FB278 instead: its three
        # empty-list stores (head/tail/count) land in the exe write log and
        # match ours' inline stores, while the one-sided call record is
        # waived via inline_ok (list seeded EMPTY, NULL-tolerant walk c481eb0)
        m.add_watch({'name': 'CObList::RemoveAll',
                     'addr': addrs['removeall_orig'], 'conv': 'thiscall',
                     'nargs': 0, 'inline_ok': True})
    m.add_stub({'name': 'CVidBlitter::Init', 'kind': 'code',
                'addr': addrs['init_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    return m
