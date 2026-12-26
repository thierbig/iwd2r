"""Differential emu case: CChitin::InitApplication (exe 0x790FE0).

Registers "ChitinClass" (WNDCLASSEXA: cbSize 0x30, style 8, WndProc,
hInstance, icon/cursor/brush, menu 0, class "ChitinClass"), stores
m_hInstance, consults cVideo.m_bIs3dAccelerated + Init3d, then calls
InitGraphics and on success LoadOptions.  Return = InitGraphics' rc
(0 when RegisterClassExA fails).

Sets: 2D happy path (is3d=0: no Init3d); 3D happy path (is3d=1, Init3d
ret 1); icon arm (Compare != 0 -> LoadIconA); RegisterClassExA failure
(ret 0, m_hInstance NOT written, no InitGraphics); InitGraphics failure
(ret 0, no LoadOptions); 3D+icon combined.

Disclosed deviations, none stepped around:
- The Init3d-FAILURE arm is EXCLUDED from the sets: the exe returns 0
  (0x7910E0 jne falls through to the CString dtor + xor eax,eax + ret 8
  path), while ours is the documented iwd2r spec 4.3 adaptation
  (src/CChitin.cpp ~1150: it stores the 0 it got back over
  cVideo.m_bIs3dAccelerated and falls through to the 2D path).  A set
  driving is3d=1 with Init3d returning 0 would DIFF by construction, so
  the evidence carries an exemption line for the excluded arm.
- WNDCLASSEXA *contents* are never compared: the struct lives in each
  side's own stack and WndProc is each image's own function pointer
  (exe 0x78D960 vs ours 0x4A1AE0).  RegisterClassExA records the &W
  STACK* token, which is the observable both sides agree on.
- The icon-name Compare is content-free on both sides (ret drives the
  gate; all its args masked -- the stubbed CString ctor leaves buffer
  contents divergent, and the two sides pass structurally different
  arg streams: exe 0x79104A preloads ecx + two stack slots, ours
  0x49E758 is a thiscall on the local CString).  Reach is still
  recorded: the stub is called in EVERY set, its ret value gates the
  LoadIconA arm.
- LoadIconA's name argument is masked (CString buffer pointer with
  stubbed-ctor garbage); hInstance is recorded raw as a pin.
- nCmdShow is unread on both sides (exe listing: only [esp+4] is ever
  loaded; ours never reads [ebp+0xC]) but it is pushed/popped by the
  ret 8 on both sides, so it is passed as a distinct-valued arg.
- ours' Init3d is non-virtual (QAE) reached through an ILT thunk; the
  stub sits at the real body 0x4A7280.  exe calls 0x7C8990 direct.
  GetIconRes/InitGraphics/LoadOptions are vtable slots +0x40/+0x50/
  +0xC0 on BOTH sides (exe 0x790FFE/0x79110C/0x791119 vcalls; ours
  0x49E70B/0x49E7C9/0x49E7D6 -- slot comments in src/CChitin.h), so
  one synthetic vtable serves both sides via kind='iat' stubs.
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x790FE0 listing /tmp/t110/exe790fe0.txt)
EXE_MHI_OFF = 0xB8        # m_hInstance store 0x7910C7
EXE_IS3D_OFF = 0x91C      # cVideo.m_bIs3dAccelerated read 0x7910CD
ICONPTR = 0x11            # GetIconRes "CString&" ret, planted literal pin
MHI_SENTINEL = 0x77       # pre-call m_hInstance sentinel (reg-fail arm
                          # must leave it)

CASE = {
    'name': 'CChitin::InitApplication',
    'short': 'InitApplication: WNDCLASSEXA fill + RegisterClassExA, '
             'm_hInstance store, is3d/Init3d gate, InitGraphics + '
             'LoadOptions; reg-fail and gfx-fail arms (Init3d-fail arm '
             'excluded: documented spec 4.3 adaptation)',
    'exe': 0x790FE0,
    'ours': ('map', '?InitApplication@CChitin@@UAEHPAUHINSTANCE__@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CChitin',
    'this_size': 0x2000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',            # full eax: InitGraphics rc (0/1)
    'extra': {
        'loadicon_orig': 0x847450,
        'loadicon_ours': ('map', '?LoadIconA@@YAPAUHICON__@@PAUHINSTANCE__@@PBD@Z'),
        'loadcursor_orig': 0x847490,
        'loadcursor_ours': ('map', '?LoadCursorA@@YAPAUHCURSOR__@@PAUHINSTANCE__@@PBD@Z'),
        'getstock_orig': 0x847040,
        'getstock_ours': ('map', '?GetStockObject@@YAPAXH@Z'),
        'register_orig': 0x847454,
        'register_ours': ('map', '?RegisterClassExA@@YAGPBUWNDCLASSEXA@@@Z'),
        'strcmp_orig': 0x7E7A54,
        'strcmp_ours': ('map', '?Compare@CString@@QBEHPBD@Z'),
        'cctor_orig': 0x7FC98F,
        'cctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'cdtor_orig': 0x7FCC1A,
        'cdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'init3d_orig': 0x7C8990,
        'init3d_ours': ('map', '?Init3d@CChitin@@QAEHXZ'),
    },
}

W = dict(is3d=0, i3d=1, gfx=1, reg=0x4B0, scmp=0,
         hinst=0x12340001, ncs=0x2)
SETS = {
    't1-2d-happy':    dict(W),
    't2-3d-happy':    dict(W, is3d=1),
    't3-icon':        dict(W, scmp=1),
    't4-reg-fail':    dict(W, reg=0),
    't5-gfx-fail':    dict(W, gfx=0),
    't6-3d-icon':     dict(W, is3d=1, scmp=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack

    # two stack args (exe ret 8): hInstance + nCmdShow (unread both sides)
    this = blk_alloc(CASE['this_size'])
    hinst_blk, ncs_blk = blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('hinst', hinst_blk, 4, 'val'),
                 ('ncs', ncs_blk, 4, 'val')])
    m.set_arg('hinst', 0, pack('<I', inp['hinst']))
    m.set_arg('ncs', 0, pack('<I', inp['ncs']))

    # planted reads: m_hInstance sentinel + cVideo.m_bIs3dAccelerated.
    # exe offsets are frozen listing literals; ours resolve live from the
    # build PDB (both happen to be the same literals in today's build --
    # 0xB8 store / 0x91C read -- but they are read, never pinned).
    if side == 'orig':
        mhi_off, is3d_off = EXE_MHI_OFF, EXE_IS3D_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CChitin')
        vid = layout.our_offsets(pdb, 'CVideo')
        mhi_off = ch['m_hInstance'][0]
        is3d_off = ch['cVideo'][0] + vid['m_bIs3dAccelerated'][0]
    m.uc.mem_write(this + mhi_off, pack('<I', MHI_SENTINEL))
    m.uc.mem_write(this + is3d_off, bytes([inp['is3d'] & 0xFF]))

    # fake CChitin vtable in scratch, identical address both sides;
    # kind='iat' stubs write hook magic into the slots (c7912f0 pattern)
    vt = blk_alloc(0x100)
    m.uc.mem_write(this, pack('<I', vt))
    m.add_stub({'name': 'CChitin::GetIconRes', 'kind': 'iat',
                'addr': vt + 0x40, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': ICONPTR}})
    m.add_stub({'name': 'CChitin::InitGraphics', 'kind': 'iat',
                'addr': vt + 0x50, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': inp['gfx']}})
    m.add_stub({'name': 'CChitin::LoadOptions', 'kind': 'iat',
                'addr': vt + 0xC0, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})

    # ---- exe/ours paired stubs, identical NAME per side ----
    # icon-name gate: content-free (ret drives the arm; args masked --
    # docstring).  exe 0x79104A is an ecx-preloaded two-slot call, ours
    # 0x49E758 a thiscall; per-side pop cleans each shape.
    m.add_stub({'name': 'CString::Compare', 'kind': 'code',
                'addr': addrs['strcmp_' + side],
                'conv': 'cdecl' if side == 'orig' else 'thiscall',
                'nargs': 2 if side == 'orig' else 1,
                'pop': 0 if side == 'orig' else 4,   # exe cleans: add esp,8 @79104f
                'arg_masks': [0, 0] if side == 'orig' else [0, 0],
                'default': {'ret': inp['scmp']}})
    # the local icon-name CString: exe CString_Construct (callee-cleans
    # the pushed source), ours copy ctor; both thiscall 1/4.  Args are
    # recorded unmasked: (STACK* this, ICONPTR src) pin both sides.
    m.add_stub({'name': 'CString::CString(copy)', 'kind': 'code',
                'addr': addrs['cctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # stack-CString dtor: stubbed inline_ok on both sides (c7926b0
    # locked-header precedent)
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True})
    # Init3d: non-virtual both sides (exe direct 0x7910D9, ours ILT
    # thunk -> body); ret drives the (excluded) failure arm's gate
    m.add_stub({'name': 'CChitin::Init3d', 'kind': 'code',
                'addr': addrs['init3d_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['i3d']}})
    # WinAPI surface (the call stream IS the observable); pops are per
    # side: exe stdcall imports pop their share, ours' cdecl wrappers
    # leave the cleanup to the caller (c7912f0 pattern).
    m.add_stub({'name': 'LoadIconA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['loadicon_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'arg_masks': [None, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'LoadCursorA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['loadcursor_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetStockObject',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['getstock_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': 0}})
    m.add_stub({'name': 'RegisterClassExA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': addrs['register_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'default': {'ret': inp['reg']}})
    return m
