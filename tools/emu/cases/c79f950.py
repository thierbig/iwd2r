"""0x79F950 CVidInf::RenderPointer(UINT nType) [thiscall, ret 4].

The (UINT) overload RenderPointer() delegates to when fullscreen: draws
the cursor of type nType.  3d-accelerated early arm delegates to
RenderPointer3d(nType) and passes its return through; otherwise locks,
guards on pointer-updated/inside/vidcell/enabled, re-arms
m_bPointerUpdated, builds a clip rect (0,0,SCREENWIDTH,SCREENHEIGHT)
from statics, restores the stored background and stores the new one,
then hands the blit to RenderPointerImage.  exe 0x79F950 vs ours
src/CVidInf.cpp (marker 0x79F950).  Clone of c79f6a0.py (same class,
sibling overload): keeps the this_init re-stamp and the storeb flag
width mask fixture fixes.

exe shapes covered (addresses cited in the code comments):
  0x79f9a9-0x79f9b0  3d arm: push nType ([esp+0x50] = the stack param)
                     + call 0x7BE300 = RenderPointer3d (thiscall, ret 4);
                     mov esi,eax 0x79f9b9 -> mov eax,esi 0x79f9d5 -> the
                     stub return IS the function return.  ours: ILT
                     0x409566 -> ?RenderPointer3d@CVidInf@@QAEHI@Z
                     (0x839229 call 0x409566, mov esi,eax 0x83922e).
                     m3d-early flips the stub ret to 0x77 and expects
                     eax=0x77 -- the stub sensitivity proof for the
                     passthrough lane.
  0x79f9dc-0x79f9e2  m_bPointerUpdated [g_pChitin+0x1902] jne FALSE tail
                     0x79fb62 -- skips the field_10=0 write at 0x79fb5f
                     (ours jne 0x8393dd, same skip).
  0x79fa02-0x79fa16  guard chain m_bPointerInside [esi+0xD8], pCell
                     [esi+0x8A], m_bPointerEnabled [esi+0xD4] -> FALSE
                     tail with mov [esi+0x10],ebx(0) 0x79fb5f (ours
                     0x8393d6 mov [esi+0x10],0).  NO m_bPointerAnimating
                     check in this overload (that gate lives in the
                     0-arg one).
  0x79fa2d/0x79fa44  m_bPointerUpdated=1; raw m_ptPointer read
                     [chi+0x1906]/[chi+0x190A] -- NO ClientToScreen/
                     ScreenToClient conversion here (unlike the 0-arg).
  0x79fa5d-0x79fa85  clip rect locals (0,0,W,H) from the packed static
                     dword 0x8BA31C: right = [0x8BA31C]&0xffff,
                     bottom = word [0x8BA31E].  ours reads two WORD
                     statics instead: CVideo::SCREENWIDTH 0xeb179c (right,
                     0x8392f9) and CVideo::SCREENHEIGHT 0xeb17a0 (bottom,
                     0x8392f2) -- same values, different global layout,
                     planted per side.  NO OffsetRect in this overload.
  0x79fa72-0x79fabf  restore lane: field_10 != 0 AND width>0 AND
                     height>0 on the m_rPointerStorage MEMBER itself
                     (0x79fa8b/0x79fa97 lea eax,[esi+0xe4] -- no member
                     ->frame copy here), then
                     RestoreBackground(4, nType, &m_rPointerStorage)
                     (exe 0x7AE140 direct 0x79fabf; ours ILT 0x41e1dc ->
                     0x825920): arg2 = the stack param, not the 0-arg's
                     literal 1.  ours &member == exe &member (both
                     this+0xE4) so arg3 is compared, not masked.
  0x79faca           field_10 = 1 (only happy-path member write).
  0x79fae3-0x79faf9  StoreBackground(nType, 4, pt.x, pt.y, &clip,
                     &m_rPointerStorage, flag = m_nPointerNumber > 0)
                     via vtable call [eax+0x14] (exe) vs slot [eax+0x10]
                     (ours 0x839372 mov edx,[eax+0x10]) -- OURS'
                     compiled CVidCell vtable has the 7-arg overload one
                     slot lower (finding, no src change); per-side
                     fake-vtable slots.  arg5 &clip is a per-side frame
                     address (masked); arg6 &m_rPointerStorage is
                     this+0xE4 on BOTH sides (compared); arg7 flag
                     exe-pushed as full ecx with dead high bytes
                     (setg cl 0x79fad8) vs ours movzx-clean -> 0xFF
                     width mask (Task 165 precedent).
  0x79fb27-0x79fb2b  RenderPointerImage(pCell, nType, m_nPointerNumber,
                     pt.x, pt.y, CRect by value = the clip locals
                     (0,0,W,H)): exe 16-byte stack copy (sub esp,0x10
                     0x79fb09, movups-free dword moves 0x79fb13-0x79fb1d);
                     ours movups XMMWORD (0x839394/0x8393a2).  All 9
                     stack dwords compared: exe arg2 = the param push
                     0x79fb27, arg3 = m_nPointerNumber [esi+8] (read at
                     0x79fa37; ours reads it late, 0x83936c -- no call
                     between, unobservable), ret 0x24 pops the rect.
  0x79fb83-0x79fb95  epilogue ret 4 (one stack param); happy eax=1
                     (0x79fb58), guard tails eax=0 (xor eax,eax 0x79fb81;
                     ours xor esi,esi 0x8393dd, mov eax,esi 0x839410).

Verification lanes: the 3d delegate passthrough (m3d-early flip), the
RestoreBackground (4, nType) pair incl. the param-thread set, the
StoreBackground (nType, 4, pt.x, pt.y, flag) quadruple incl. the
nNumber-0 flag flip, the full RenderPointerImage 9-arg block incl. the
clip-override set flipping SCREENWIDTH/SCREENHEIGHT into the compared
rect tail, field_10 writes (1 on happy, 0 on guard tails, untouched on
updated-early), and the BOOL return per lane.  Early-outs pin the check
order; the callee-choice flip across sets (restore-lane vs width0:
restoreb present vs absent) is the second stub sensitivity proof.

Pinned by listing instead of lane checks:
  - exe CSingleLock ctor/Lock/dtor-fold wrappers (0x7e6cbb/0x7e6ce2/
    0x7e6cf7) and ours' direct CCriticalSection vcalls through the
    planted fake crit vtables (0x83924b/0x8392b8/0x8392e7/0x83935c/
    0x8393c0/0x8393ee/0x83940d) are inline_ok'd both sides: locking
    SHAPE is dropped (exe wraps in CSingleLock, ours vcalls the crits
    directly; ours' 3d arm takes no lock at all), state still compares.
  - storeb arg5 (&clip) is a per-side frame address (masked); the clip
    rect contents are proven by the RenderPointerImage by-value rect
    tail ((0,0,W,H) both sides) and the clip-override set.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x79F950 CVidInf::RenderPointer(UINT)',
    'short': 'CVidInf_RenderPointerN',
    'exe': 0x79F950,
    # two RenderPointer overloads in ours' map -> pin the (UINT) one.
    'ours': ('map', '?RenderPointer@CVidInf@@UAEHI@Z'),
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
        # exe clip statics: packed dword W | H<<16 at 0x8BA31C (word at
        # 0x8BA31E = H).  ours: two WORD statics on CVideo.
        'sw': 0x8BA31C,
        'sw_ours': ('map', '?SCREENWIDTH@CVideo@@2GA'),
        'sh': 0x8BA31E,
        'sh_ours': ('map', '?SCREENHEIGHT@CVideo@@2GA'),
        'rpi3d': 0x7BE300,
        'rpi3d_ours': ('map', '?RenderPointer3d@CVidInf@@QAEHI@Z'),
        'restoreb': 0x7AE140,
        'restoreb_ours': ('map',
                          '?RestoreBackground@CVidCell@@QAEXHHABVCRect@@@Z'),
        'storeb': 0x799CB0,
        'storeb_ours': ('map',
                        '?StoreBackground@CVidCell@@UAEXHHHHABVCRect@@AAV2@E@Z'),
        'rpi': 0x79FBA0,
        'rpi_ours': ('map',
                     '?RenderPointerImage@CVidInf@@QAEXPAVCVidCell@@HHHHVCRect@@@Z'),
        'critlock': 0x799CB4,
        'critlock_ours': ('map', '?Lock@CCriticalSection@@UAEHI@Z'),
        'critunlock': 0x799CB8,
        'critunlock_ours': ('map', '?Unlock@CCriticalSection@@UAEHXZ'),
        'slctor': 0x7E6CBB,
        'slclock': 0x7E6CE2,
        'slcunlock': 0x7E6CF7,
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        # DEVIATION in ours: the system draws the pointer when it can.
        'system_ours': ('map', '?Draw@mouse_pointer@render@@YA_NAAVCVidInf@@PAVCVidCell@@H@Z'),
        'over_ours': ('map', '?OwnPointer@window@platform@@YA_NXZ'),
    },
}

# per-set inputs: m3d = cVideo.m_bIs3dAccelerated, r3d = RenderPointer3d
# stub ret flip, upd = chi.m_bPointerUpdated, inside = m_bPointerInside,
# nocell = NULL m_pPointerVidCell, enabled = m_bPointerEnabled,
# stor = m_rPointerStorage override, f10 = field_10 pre-state,
# nn = m_nPointerNumber, p = the UINT stack param,
# w/h = SCREENWIDTH/SCREENHEIGHT override.
# Expected outcome per set (pt planted (137, 64), p=3, clip (0,0,640,480)):
#   m3d-early      RenderPointer3d(p) call, return = stub ret 0x77
#   updated-early  FALSE, field_10 untouched (no 0-write), no calls
#   not-inside     field_10=0, FALSE
#   null-vidcell   FALSE, field_10=0
#   not-enabled    FALSE, field_10=0
#   restore-lane   restoreb(4,3,&member)+field_10=1+
#                  storeb(3,4,137,64,flag=1)+rpi(cell,3,5,137,64,
#                  (0,0,640,480)), TRUE
#   width0         rStorage width 0 -> no restoreb, storeb+rpi
#   height0        rStorage height 0 -> no restoreb, storeb+rpi
#   field10-false  field_10 pre-0 -> no restoreb, field_10=1 written
#   nNumber-0      storeb flag arg = 0, full path otherwise
#   param-thread   restoreb arg2 / storeb arg1 / rpi arg2 = 77
#   clip-override  SCREENWIDTH/HEIGHT 320x240 -> rpi rect (0,0,320,240)
SET_LIST = [
    ('m3d-early',      dict(m3d=1, r3d=0x77)),
    ('updated-early',  dict(upd=1)),
    ('not-inside',     dict(inside=0)),
    ('null-vidcell',   dict(nocell=1)),
    ('not-enabled',    dict(enabled=0)),
    ('restore-lane',   dict()),
    ('width0',         dict(stor=(10, 20, 10, 20))),
    ('height0',        dict(stor=(10, 10, 50, 10))),
    ('field10-false',  dict(f10=0)),
    ('nNumber-0',      dict(nn=0)),
    ('param-thread',   dict(p=77)),
    ('clip-override',  dict(w=320, h=240)),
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
    pcell = blk_alloc(4)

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
        assert om['m_bPointerEnabled'][0] == 0xD4
        assert om['m_bPointerInside'][0] == 0xD8
        assert om['m_rPointerStorage'][0] == 0xE4
        off_m3d = nested_offset(pdb, 'CChitin',
                                ('cVideo', 'm_bIs3dAccelerated'))
        assert off_m3d == 0x91C
        och = our_offsets(pdb, 'CChitin')
        assert och['m_bPointerUpdated'][0] == 0x1902
        assert och['m_ptPointer'][0] == 0x1906
        assert och['m_csPointerPosition'][0] == 0x194A
        off_upd = och['m_bPointerUpdated'][0]
        off_pt = och['m_ptPointer'][0]
        off_crit2 = och['m_csPointerPosition'][0]
    else:
        # exe literals: m_nPointerNumber [esi+0x8] (0x79fa37), field_10
        # write [esi+0x10] (0x79fb5f/0x79faca), m_csRenderPointer 0x28
        # (CSingleLock ctor 0x79f992 lea), m_pPointerVidCell 0x8A
        # (0x79f9f3), m_bPointerEnabled 0xD4 (0x79fa16), m_bPointerInside
        # 0xD8 (0x79fa02), m_rPointerStorage 0xE4 (0x79fa97 lea), the
        # param at [esp+0x50] (0x79f9b0/0x79f9ab), m_bIs3dAccelerated
        # [g_pChitin+0x91C] (0x79f9a1), pointer-upd 0x1902 (0x79f9dc/
        # 0x79fa2d), m_ptPointer 0x1906/0x190A (0x79fa44/0x79fa4a),
        # m_csPointerPosition 0x194A (ctor 0x79f975 lea).
        off_m3d = 0x91C
        off_upd, off_pt, off_crit2 = 0x1902, 0x1906, 0x194A

    stor = inp.get('stor', (10, 20, 110, 90))
    scr_w, scr_h = inp.get('w', 640), inp.get('h', 480)

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', vtbl))
        uc.mem_write(this + 0x8, struct.pack('<I', inp.get('nn', 5)))
        uc.mem_write(this + 0x10, struct.pack('<I', inp.get('f10', 1)))
        uc.mem_write(this + 0x28, struct.pack('<I', critvtbl))
        uc.mem_write(this + 0x8A,
                     struct.pack('<I', 0 if inp.get('nocell') else cell))
        uc.mem_write(this + 0xD4, struct.pack('<I', inp.get('enabled', 1)))
        uc.mem_write(this + 0xD8, struct.pack('<I', inp.get('inside', 1)))
        uc.mem_write(this + 0xE4, struct.pack('<4i', *stor))
        uc.mem_write(critvtbl + 4, struct.pack('<I', a('critlock')))
        uc.mem_write(critvtbl + 8, struct.pack('<I', a('critunlock')))
        uc.mem_write(cell, struct.pack('<I', cvtbl))
        # exe 7-arg StoreBackground sits at fake-vtable slot 0x14
        # (call [eax+0x14] 0x79faf9); ours' compiled CVidCell vtable has
        # it at slot 0x10 (mov edx,[eax+0x10] 0x839372) -- the finding.
        uc.mem_write(cvtbl + (0x14 if side == 'orig' else 0x10),
                     struct.pack('<I', a('storeb')))
        uc.mem_write(pcell, struct.pack('<I', inp.get('p', 3)))
        uc.mem_write(chi, b'\x00' * 0x1A00)
        uc.mem_write(chi + off_upd, struct.pack('<I', inp.get('upd', 0)))
        uc.mem_write(chi + off_pt, struct.pack('<2i', 137, 64))
        uc.mem_write(chi + off_crit2, struct.pack('<I', critvtbl))
        uc.mem_write(chi + off_m3d, struct.pack('<I', inp.get('m3d', 0)))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        if side == 'orig':
            # exe packed static: W | H<<16 at 0x8BA31C (right = low word,
            # bottom = word 0x8BA31E).
            uc.mem_write(a('sw'), struct.pack('<I', scr_w | scr_h << 16))
        else:
            # ours: two WORD statics on CVideo (0x8392f9/0x8392f2).
            uc.mem_write(a('sw'), struct.pack('<H', scr_w))
            uc.mem_write(a('sh'), struct.pack('<H', scr_h))

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, [
        ('nType', pcell, 4, 'val'),
    ])
    seed(m.uc)
    # re-stamp after seeding (c79f6a0/c40dba0 pattern): final_state
    # REPLAYS the write log onto this_init, and this_init was snapshotted
    # (zero-fill) in _build BEFORE seed() ran -- without the re-stamp any
    # member planted here but written by only one side would replay as
    # zeros on orig and read as a bogus state DIFF.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    # 3d delegate: exe push nType + call 0x7BE300 (0x79f9a9-0x79f9b0);
    # ours ILT 0x409566 (0x839229).  Ret passes through (mov esi,eax ->
    # mov eax,esi); m3d-early flips ret to 0x77 to prove the passthrough.
    m.add_stub({'name': 'RenderPointer3d', 'addr': a('rpi3d'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': inp.get('r3d', 0x5A)},
                'arg_masks': [None, None]})
    # CVidCell::RestoreBackground(int, int, CRect&) (exe 0x7AE140 direct
    # 0x79fabf; ours ILT 0x41e1dc -> 0x825920): (4, nType) compared and
    # &m_rPointerStorage is this+0xE4 on both sides (compared, no mask).
    m.add_stub({'name': 'CVidCell::RestoreBackground', 'addr': a('restoreb'),
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'default': {'ret': 0},
                'arg_masks': [None, None, None, None]})
    # CVidCell::StoreBackground 7-arg: exe vcall slot 0x14 (0x79faf9);
    # ours vcall slot 0x10 (0x839392).  (nType, 4, pt.x, pt.y) compared;
    # &clip is a per-side frame address (masked); &m_rPointerStorage is
    # this+0xE4 both sides (compared); flag exe-pushes full ecx with dead
    # high bytes vs ours movzx-clean -> 0xFF width mask.
    m.add_stub({'name': 'CVidCell::StoreBackground', 'addr': a('storeb'),
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'default': {'ret': 0},
                'arg_masks': [None, None, None, None, None, 0, None, 0xFF]})
    # CVidInf::RenderPointerImage(CVidCell*, int, int, int, int, CRect)
    # (exe 0x79FBA0 direct 0x79fb2b; ours ILT 0x40de59 -> 0x8398c0):
    # 5 scalars + by-value CRect tail (ret 0x24 = 9 stack dwords), all
    # values compared (the rect is the clip locals (0,0,W,H) both sides).
    m.add_stub({'name': 'CVidInf::RenderPointerImage', 'addr': a('rpi'),
                'conv': 'thiscall', 'nargs': 9, 'pop': 0x24,
                'default': {'ret': 0}, 'arg_masks': [None] * 10})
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
        # body ret 0x8 (0x7e6cdf); call sites push 2 (0x79f980/0x79f992).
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

    return m
