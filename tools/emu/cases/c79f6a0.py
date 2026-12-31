"""0x79F6A0 CVidInf::RenderPointer() [thiscall].

Draws the mouse cursor: guards on animation/3d/fullscreen, delegates the
(UINT) overload when fullscreen, locks the two pointer critical
sections, offsets the pointer rect by the clip origin, converts screen
-> client, restores the stored background and stores the new one, then
hands the blit to RenderPointerImage.  exe 0x79F6A0 vs ours
src/CVidInf.cpp (marker 0x79F6A0).

exe shapes covered (addresses cited in the code comments):
  0x79f6eb-0x79f6ef  fullscreen delegate: push 1 + call [eax+0xF8] =
                     RenderPointer(UINT) 0x79F950; ours loads the same
                     fake-vtable slot 0xF8 (0x839531).  The delegated ret
                     passes through; slot arg (1) is compared.
  0x79f736/0x79f748  2x CSingleLock ctor (exe out-of-line wrappers
                     0x7e6cbb); ours inlines lock construction and
                     VCALLs CCriticalSection::Lock/Unlock on the planted
                     fake crit vtables (0x8395a2/0x839609/0x839693 +
                     0x8395c0/0x839632/0x83977c/0x8397ad/0x8397c4).
                     Wrappers are exe-only inline_ok stubs; ours crit
                     vcalls inline_ok too -- locking SHAPE is dropped,
                     state still compares.
  0x79f76a           user32 OffsetRect via IAT 0x8474C8 (exe); ours
                     inlines the left/top addition into the rPointer
                     copy.  exe-only kind:'iat' inline_ok stub;
                     field_E8.left/top planted 0 so the copies match
                     value-wise either way.
  0x79f85a           pPointerVidCell->RestoreBackground(4, 1, &rPointer)
                     (exe 0x7AE140 direct; ours ILT 0x41e1dc -> the same
                     map symbol): (4, 1) compared, &rPointer is a
                     per-side frame address (masked).
  0x79f86c/0x79f8bb  CChitin::GetWnd x2 (exe 0x78FDE0; ours ILT
                     0x40bda7 -> 0x49E860); stub returns the planted
                     fake wnd both sides; [wnd+0x1C] hwnd planted equal.
  0x79f87a           user32 ClientToScreen via IAT 0x847478 (exe
                     stdcall, HWND); ours the static cdecl shim
                     (?ClientToScreen@@YAHPAUHWND__@@PAUPOINT@@@Z
                     0x8B7FD0) with hwnd read from [wnd+0x1C]
                     (0x839679).  One stub name, per-side kind/conv;
                     no writes so the pt values ride the storeb/rpi
                     compares.
  0x79f895-0x79f8b1  pPointerVidCell->StoreBackground(1, 4, pt.x, pt.y,
                     &rClip, &rStorage, flag) via vtable slot [eax+0x14]
                     (exe) vs slot [eax+0x10] (ours 0x8396af/0x8396d7) --
                     OURS' compiled CVidCell vtable has the 7-arg
                     overload one slot lower (finding, no src change);
                     per-side fake-vtable slots.  Push-sequence analysis
                     proves the same slot mapping: arg1=1, arg2=4,
                     arg3/arg4=pt members, arg5=&clip, arg6=&rStorage,
                     arg7=flag (setg of m_nPointerNumber > 0);
                     arg3/arg4/arg7 compared, arg5/arg6 masked (per-side
                     frame/chi addresses).
  0x79f8c2           CWnd::ScreenToClient 0x801A29 (exe thiscall on the
                     rect copy, arg pre-pushed at 0x79f8ba ahead of the
                     0-arg GetWnd and consumed by this call); ours
                     converts via 2 cdecl POINT calls (0x839711/0x83971d)
                     + copy-back to m_rPointerStorage (0x839722-0x839746)
                     -- inline_ok both sides, stubs write nothing, so the
                     rect values survive; ours copy-back writes demote
                     happy-path sets to EQUAL(state) (Task 209
                     precedent).
  0x79f8d0-0x79f8fc  RenderPointerImage(pPointerVidCell, 1,
                     m_nPointerNumber, pt.x, pt.y, CRect=chi.field_E8):
                     exe copies field_E8 16 bytes to the stack slot
                     (add eax,0xe8 at 0x79f8cf, mov ecx,esp 0x79f8d4),
                     ours movups XMMWORD (0x839751/0x83975a).  All 9
                     stack dwords compared: exe arg3 = mov ebx,[esi+0x8]
                     (0x79f802) = ours mov edx,[edi+0x8] (0x83974e) =
                     m_nPointerNumber; ret 0x24 pops the 4 rect dwords.

Verification lanes: the delegate slot arg (1) + ret passthrough, the
RestoreBackground (4, 1) pair, the StoreBackground (1, 4, pt.x, pt.y,
flag) quadruple incl. the nNumber-0 flag flip, the full
RenderPointerImage 9-arg block, and the BOOL return per lane.
Early-outs (animating, 3d, fullscreen-delegate, pointer-updated,
not-inside, null vidcell, not-enabled) and the width0/height0 restore
skips pin the check order; the callee-choice flip across sets
(restore-lane vs width0: storeb+rpi present vs absent) is the stub
sensitivity proof.

Pinned by listing instead of lane checks:
  - exe CSingleLock wrappers, OffsetRect, ClientToScreen and
    ScreenToClient are inline_ok'd: ours shapes the same operations
    differently (direct crit vcalls, inlined OffsetRect arithmetic,
    cdecl POINT helpers).  Their stubs write nothing, so all rect/pt
    values survive into the compared StoreBackground /
    RenderPointerImage args.
  - restoreb arg3, storeb arg5/arg6 and the ClientToScreen /
    ScreenToClient pointees are per-side frame addresses (masked); the
    rect contents are proven by the unchanged m_rPointerStorage state
    and the field_E8 copy into the RenderPointerImage stack slot.
  - happy-path sets demote to EQUAL(state): ours' ScreenToClient
    copy-back writes m_rPointerStorage (0x839725/0x83972e/0x839737/
    0x839740) where the exe stub leaves it untouched.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x79F6A0 CVidInf::RenderPointer',
    'short': 'CVidInf_RenderPointer',
    'exe': 0x79F6A0,
    # two RenderPointer overloads in ours' map -> pin the 0-arg one.
    'ours': ('map', '?RenderPointer@CVidInf@@UAEHXZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x200,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'vslot': 0x79F950,
        'vslot_ours': ('map', '?RenderPointer@CVidInf@@UAEHI@Z'),
        'restoreb': 0x7AE140,
        'restoreb_ours': ('map',
                          '?RestoreBackground@CVidCell@@QAEXHHABVCRect@@@Z'),
        'storeb': 0x7AE3F0,
        'storeb_ours': ('map',
                        '?StoreBackground@CVidCell@@UAEXHHHHABVCRect@@AAV2@E@Z'),
        'rpi': 0x79FBA0,
        'rpi_ours': ('map',
                     '?RenderPointerImage@CVidInf@@QAEXPAVCVidCell@@HHHHVCRect@@@Z'),
        'getwnd': 0x78FDE0,
        'getwnd_ours': ('map', '?GetWnd@CChitin@@QAEPAVCWnd@@XZ'),
        'ctos': 0x847478,
        'ctos_ours': ('map', '?ClientToScreen@@YAHPAUHWND__@@PAUPOINT@@@Z'),
        'sntocl': 0x801A29,
        'sntocl_ours': ('map', '?ScreenToClient@@YAHPAUHWND__@@PAUPOINT@@@Z'),
        'critlock': 0x799CB4,
        'critlock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'critunlock': 0x799CB8,
        'critunlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'slctor': 0x7E6CBB,
        'slclock': 0x7E6CE2,
        'slcunlock': 0x7E6CF7,
        'offrect': 0x8474C8,
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        # DEVIATION in ours: the system draws the pointer when it can.
        'system_ours': ('map', '?Draw@mouse_pointer@render@@YA_NAAVCVidInf@@PAVCVidCell@@H@Z'),
        'over_ours': ('map', '?OwnPointer@window@platform@@YA_NXZ'),
    },
}

# per-set inputs: anim = m_bPointerAnimating, m3d = cVideo.
# m_bIs3dAccelerated, full = chi.m_bFullscreen, upd = chi.
# m_bPointerUpdated, inside = m_bPointerInside, nocell = NULL
# m_pPointerVidCell, enabled = m_bPointerEnabled, stor = m_rPointerStorage
# override, f10 = field_10 pre-state, nn = m_nPointerNumber.
# Expected outcome per set (pt planted (137, 64), field_E8 (0,0,512,384)):
#   animating-early     TRUE, no calls
#   m3d-early           TRUE, no calls
#   fullscreen-delegate RenderPointer(UINT) slot call arg 1, ret 1
#   updated-early       FALSE (exe dtor-folds inline_ok'd)
#   not-inside          field_10=0, FALSE
#   null-vidcell        FALSE
#   not-enabled         FALSE
#   restore-lane        restoreb(4,1)+storeb(1,4,137,64,flag=1)+rpi, TRUE
#                       (EQUAL(state): ours ScreenToClient copy-back)
#   width0              rStorage width 0 -> no restoreb, storeb+rpi
#   height0             rStorage height 0 -> no restoreb, storeb+rpi
#   field10-false       field_10 pre-0 -> no restoreb, field_10=1 written
#   nNumber-0           storeb flag arg = 0, full path otherwise
SET_LIST = [
    ('animating-early',     dict(anim=1)),
    ('m3d-early',           dict(m3d=1)),
    ('fullscreen-delegate', dict(full=1)),
    ('updated-early',       dict(upd=1)),
    ('not-inside',          dict(inside=0)),
    ('null-vidcell',        dict(nocell=1)),
    ('not-enabled',         dict(enabled=0)),
    ('restore-lane',        dict()),
    ('width0',              dict(stor=(10, 20, 10, 20))),
    ('height0',             dict(stor=(10, 10, 50, 10))),
    ('field10-false',       dict(f10=0)),
    ('nNumber-0',           dict(nn=0)),
]
SETS = dict(SET_LIST)


def build(side, inp, pe, addrs, ctx):
    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x1A00)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    vtbl = blk_alloc(0x100)
    critvtbl = blk_alloc(0x10)
    cell = blk_alloc(0x20)
    cvtbl = blk_alloc(0x20)
    wnd = blk_alloc(0x20)

    # ours-side live offsets, asserted against the exe literals the code
    # actually uses (a mismatch here is a layout finding, not fixture
    # noise).  our_offsets('CVidInf') flattens the CVidMode base.
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidInf')
        assert om['m_nPointerNumber'][0] == 0x8
        assert om['field_10'][0] == 0x10
        assert om['m_csRenderPointer'][0] == 0x28
        assert om['m_pPointerVidCell'][0] == 0x8A
        assert om['m_bPointerAnimating'][0] == 0x8E
        assert om['m_bPointerEnabled'][0] == 0xD4
        assert om['m_bPointerInside'][0] == 0xD8
        assert om['m_rPointerStorage'][0] == 0xE4
        off_m3d = nested_offset(pdb, 'CChitin',
                                ('cVideo', 'm_bIs3dAccelerated'))
        assert off_m3d == 0x91C
        och = our_offsets(pdb, 'CChitin')
        assert och['m_bFullscreen'][0] == 0xE1
        assert och['field_E8'][0] == 0xE8
        assert och['m_bPointerUpdated'][0] == 0x1902
        assert och['m_ptPointer'][0] == 0x1906
        assert och['m_csPointerPosition'][0] == 0x194A
        off_full = och['m_bFullscreen'][0]
        off_e8 = och['field_E8'][0]
        off_upd = och['m_bPointerUpdated'][0]
        off_pt = och['m_ptPointer'][0]
        off_crit2 = och['m_csPointerPosition'][0]
    else:
        # exe literals: m_nPointerNumber [esi+0x8] (0x79f802), field_10
        # write [edi+0x10] (0x8-side FALSE path), m_csRenderPointer
        # 0x28 (lea edx,[esi+0x28] 0x79f73b -> ctor 0x79f748; 0x79f736 is
        # the positionLock ctor), m_pPointerVidCell 0x8A
        # (storeb receiver), m_bPointerAnimating 0x8E, m_bPointerEnabled
        # 0xD4, m_bPointerInside 0xD8, m_rPointerStorage 0xE4 (0x79f8a3),
        # m_bIs3dAccelerated [g_pChitin+0x91C], m_bFullscreen 0xE1,
        # field_E8 0xE8 (0x79f89d add edx,0xe8 + 0x79f8cf), pointer-upd
        # 0x1902, m_ptPointer 0x1906, m_csPointerPosition 0x194A.
        off_m3d = 0x91C
        off_full, off_e8, off_upd, off_pt, off_crit2 = (
            0xE1, 0xE8, 0x1902, 0x1906, 0x194A)

    stor = inp.get('stor', (10, 20, 110, 90))

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', vtbl))
        uc.mem_write(vtbl + 0xF8, struct.pack('<I', a('vslot')))
        uc.mem_write(this + 0x8, struct.pack('<I', inp.get('nn', 5)))
        uc.mem_write(this + 0x10, struct.pack('<I', inp.get('f10', 1)))
        uc.mem_write(this + 0x28, struct.pack('<I', critvtbl))
        uc.mem_write(this + 0x8A,
                     struct.pack('<I', 0 if inp.get('nocell') else cell))
        uc.mem_write(this + 0x8E, struct.pack('<I', inp.get('anim', 0)))
        uc.mem_write(this + 0xD4, struct.pack('<I', inp.get('enabled', 1)))
        uc.mem_write(this + 0xD8, struct.pack('<I', inp.get('inside', 1)))
        uc.mem_write(this + 0xE4, struct.pack('<4i', *stor))
        uc.mem_write(critvtbl + 4, struct.pack('<I', a('critlock')))
        uc.mem_write(critvtbl + 8, struct.pack('<I', a('critunlock')))
        uc.mem_write(cell, struct.pack('<I', cvtbl))
        # exe 7-arg StoreBackground sits at fake-vtable slot 0x14
        # (call [eax+0x14] 0x79f8b1); ours' compiled CVidCell vtable has
        # it at slot 0x10 (mov edx,[eax+0x10] 0x8396af) -- the finding.
        uc.mem_write(cvtbl + (0x14 if side == 'orig' else 0x10),
                     struct.pack('<I', a('storeb')))
        uc.mem_write(wnd + 0x1C, struct.pack('<I', 0x11110000))
        uc.mem_write(chi, b'\x00' * 0x1A00)
        uc.mem_write(chi + off_full, struct.pack('<B', inp.get('full', 0)))
        uc.mem_write(chi + off_e8, struct.pack('<4i', 0, 0, 512, 384))
        uc.mem_write(chi + off_upd, struct.pack('<I', inp.get('upd', 0)))
        uc.mem_write(chi + off_pt, struct.pack('<2i', 137, 64))
        uc.mem_write(chi + off_crit2, struct.pack('<I', critvtbl))
        uc.mem_write(chi + off_m3d, struct.pack('<I', inp.get('m3d', 0)))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, [])
    seed(m.uc)
    # re-stamp after seeding (c40dba0 pattern): final_state REPLAYS the
    # write log onto this_init, and this_init was snapshotted (zero-fill)
    # in _build BEFORE seed() ran -- without the re-stamp a member the exe
    # only reads (m_rPointerStorage 0xE4..0xF0: orig records no writes,
    # ours re-stores it through the ScreenToClient round-trip) replays as
    # zeros on orig but planted on ours and reads as a bogus state DIFF.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # delegate slot: exe push 1 + call [eax+0xF8] (0x79f6eb/0x79f6ef);
    # ours same slot (0x839531).  Slot arg compared; ret passes through.
    m.add_stub({'name': 'RenderPointer(UINT)', 'addr': a('vslot'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 1}, 'arg_masks': [None, None]})
    # CVidCell::RestoreBackground(int, int, CRect&) (exe 0x7AE140 direct
    # 0x79f85a; ours ILT 0x41e1dc -> 0x825920): (4, 1) compared; &rPointer
    # is a per-side frame address.
    m.add_stub({'name': 'CVidCell::RestoreBackground', 'addr': a('restoreb'),
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'default': {'ret': 0}, 'arg_masks': [None, None, 0, None]})
    # CVidCell::StoreBackground 7-arg (exe 0x7AE3F0): the exe vcall goes
    # through the fixture's fake vtable slot 0x14 (0x79f8b1), routed here
    # -- the exe's real vtable is never consulted; ours vcall slot 0x10
    # (0x8396d7 -> 0x826110).  flag/pt args compared; &clip/&rStorage
    # are per-side frame addresses.
    m.add_stub({'name': 'CVidCell::StoreBackground', 'addr': a('storeb'),
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'default': {'ret': 0},
                'arg_masks': [None, None, None, None, None, 0, 0, 0xFF]})
    # CVidInf::RenderPointerImage(CVidCell*, int, int, int, int, CRect)
    # (exe 0x79FBA0 direct 0x79f8fc; ours ILT 0x40de59 -> 0x8398c0):
    # 5 scalars + by-value CRect tail (ret 0x24 = 9 stack dwords), all
    # values compared (the rect is the chi.field_E8 copy on both sides).
    m.add_stub({'name': 'CVidInf::RenderPointerImage', 'addr': a('rpi'),
                'conv': 'thiscall', 'nargs': 9, 'pop': 0x24,
                'default': {'ret': 0}, 'arg_masks': [None] * 10})
    # CChitin::GetWnd (exe 0x78FDE0 x2 at 0x79f86c/0x79f8bb; ours ILT
    # 0x40bda7 -> 0x49E860): returns the planted fake wnd.
    m.add_stub({'name': 'CChitin::GetWnd', 'addr': a('getwnd'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': wnd}, 'arg_masks': [None]})
    # user32 ClientToScreen (exe stdcall via IAT slot 0x847478; ours
    # static cdecl shim, hwnd=[wnd+0x1C]): one stub name, per-side
    # kind/conv/pop.  No writes -- pt values ride storeb/rpi compares.
    m.add_stub({'name': 'ClientToScreen', 'addr': a('ctos'),
                'kind': 'iat' if side == 'orig' else 'code',
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 2, 'pop': 8 if side == 'orig' else 0,
                'inline_ok': True, 'default': {'ret': 1},
                'arg_masks': [0, 0]})
    # ScreenToClient (exe thiscall CWnd::ScreenToClient on the rect copy,
    # arg pre-pushed at 0x79f8ba; ours 2 cdecl POINT calls + copy-back):
    # inline_ok both sides -- the shape difference is dropped and the
    # stubs write nothing, so rect values survive unchanged.
    m.add_stub({'name': 'ScreenToClient', 'addr': a('sntocl'),
                'conv': 'thiscall' if side == 'orig' else 'cdecl',
                'nargs': 1 if side == 'orig' else 2,
                'pop': 4 if side == 'orig' else 0,
                'inline_ok': True, 'default': {'ret': 1},
                'arg_masks': [0, 0]})
    # ours crit vcalls through the planted fake CCriticalSection vtable
    # (Lock +4 / Unlock +8); exe reaches the same locks via the
    # out-of-line CSingleLock wrappers (exe-only below) -> both sides
    # inline_ok'd.
    m.add_stub({'name': 'CCriticalSection::Lock', 'addr': a('critlock'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'inline_ok': True, 'default': {'ret': 1},
                'arg_masks': [None, 0]})
    m.add_stub({'name': 'CCriticalSection::Unlock', 'addr': a('critunlock'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True, 'default': {'ret': 1},
                'arg_masks': [None]})
    # ours links /GS: stack locals -> cookie check in the epilogue; exe
    # VC6 has none.  ours-only, dropped from the call list.
    m.add_stub({'name': '@__security_check_cookie@4',
                'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'keep_eax': True, 'default': {'ret': 0}})
    # Ours asks first whether the system draws the pointer (docs/
    # deviations.md); here it can't, and the original's way follows.
    m.add_stub({'name': 'render::mouse_pointer::Draw',
                'addr': addrs['system_ours'], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'platform::window::OwnPointer',
                'addr': addrs['over_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe out-of-line CSingleLock wrappers (ctor 0x7e6cbb, Lock
        # 0x7e6ce2, Unlock/dtor-fold 0x7e6cf7); ours inlines these into
        # direct crit vcalls -> exe-only inline_ok stubs.  MFC ctor is
        # CSingleLock(CSyncObject*, BOOL bInitialLock): 2 stack args,
        # body ret 0x8 (0x7e6cdf); call sites push 2 (0x79f73e/79f73f).
        m.add_stub({'name': 'CSingleLock::CSingleLock',
                    'addr': addrs['slctor'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'inline_ok': True,
                    'default': {'ret': 0}, 'arg_masks': [0, 0, 0]})
        m.add_stub({'name': 'CSingleLock::Lock', 'addr': addrs['slclock'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 1},
                    'arg_masks': [0, 0]})
        m.add_stub({'name': 'CSingleLock::Unlock/~CSingleLock',
                    'addr': addrs['slcunlock'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 1}, 'arg_masks': [0]})
        # user32 OffsetRect via IAT slot 0x8474C8 (exe 0x79f76a); ours
        # inlines the left/top addition -> exe-only inline_ok stub.
        m.add_stub({'name': 'user32::OffsetRect', 'addr': addrs['offrect'],
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 3,
                    'pop': 12, 'inline_ok': True, 'default': {'ret': 1},
                    'arg_masks': [0, 0, 0]})

    return m
