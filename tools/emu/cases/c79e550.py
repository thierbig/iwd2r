"""CVidInf::LoadFogOWarSurfaces (const CString&) (0x79E550)
-- (re)load the fog-of-war tile sheets onto surfaces 6/7.

Shapes
------
exe   (vanilla iwd2.exe 0x79E550): __thiscall ret 4 (1 stack arg, const
      CString&).  Gates: [chitin+0x91C] is3d @0x79e5a5 jne 0x79e9b5,
      [chitin+0xF8]==1 @0x79e5b3 je 0x79e9b5, a2 empty && field_73A empty
      @0x79e5d4 jmp 0x79e9b5 -- all bail to the CVidCell dtor (0x7ad0f0
      @0x79e9c7) with NO CResCell::Release.  Live path: CVidCell ctor
      0x7acd70 @0x79e577; CString::operator=(const CString&) 0x7fcd07
      @0x79e5dc (only when a2 nonempty); inlined SetResRef plumbing
      (CResRef ctor 0x78a970, 0x4428a0, 0x442990, op== 0x78abb0 -- guarded
      by pRes!=0 @0x79e614, never fires in this fixture); SequenceSet(0)
      0x7ae290; Demand 0x77f4e0 (receiver pRes==0, non-virtual CRes call);
      RealizePalette(1) 0x7ae210.  Arm 6 (pSurfaces[6]!=NULL gate
      @0x79e686, else skips to arm 7): Blt 0x7b6840 (receiver
      g_pChitin+0x7f2 cVidBlitter, 6 stack args); LockSurface(6,&desc,rect)
      0x799fa0; field_174 store(s); lpSurface assert 0x780c00 (skipped --
      desc planted); ** @0x79e6ff cmp ebx,edi / 0x79e701 je 0x79e9a9: a
      failed LockSurface(6) exits through Release 0x77f820 + dtor WITHOUT
      running arm 7 **; 4x FrameSet 0x7adff0 + Render 0x7af060; unlock via
      virtual call [vtbl+0x80] @0x79e814 (receiver=[surf] vtable, args
      (lpSurface, surf), guarded by m_nSurfaces>6).  Arm 7 symmetric
      (@0x79e825 pSurfaces[7] NULL -> 0x79e9a9; @0x79e88d/0x79e88f lock-7
      fail -> 0x79e9a9; unlock @0x79e9a3).  0x79e9a9 = CResCell::Release
      then dtor (normal-exit teardown; ours' CVidCell dtor subsumes the
      release, so exe-only Release is inline_ok).
ours  (src/CVidInf.cpp:1861 LoadFogOWarSurfaces): body 0x835bb0..0x835fcf
      (map ?LoadFogOWarSurfaces@CVidInf@@UAEXABVCString@@@Z, ret 4).  Same
      callee set via direct/ILT calls (ctor 0x81cb50, op= 0x902a30,
      SetResRef@CVidCell 0x8236d0, SequenceSet 0x8233b0, Demand@CResCell
      0x6ed6a0, RealizePalette 0x820d00, Blt@CVidBlitter 0x81bb60,
      LockSurface@CVidMode 0x840a00, FrameSet 0x820120, Render 0x822010,
      UnLockSurface@CVidMode 0x842500, dtor 0x81cdd0).  UtilAssert only in
      cold blocks AFTER ret 4 (0x835fe3/0x835ff9 -- never execute).
      /GS epilogue -> __security_check_cookie stub (ours-only keep_eax).
      ours guards each arm's renders on bSurfaceLocked and, unlike the
      exe, CONTINUES INTO ARM 7 after a failed LockSurface(6) -- the
      lock6-fail set exposes that (pre-fix DIFF); fix = early return
      (exe 0x79e6ff/0x79e701 -> 0x79e9a9 skips arm 7 entirely).

Fixture notes
-------------
* CStrings planted in MFC layout on BOTH sides (compat/mfc_string.h
  CStringData = {nRefs, nDataLength, nAllocLength, data}; data at +12, so
  the IsEmpty length read lands at m_pchData-8, exactly the exe's read).
* LockSurface is the flip stub: rets [lock6, lock7] drive control flow;
  rets_writes plant desc+0x10 lPitch=0x300 and desc+0x24 lpSurface=TOK
  (DDSURFACEDESC v1) on EVERY call, so the asserts pass both sides even
  on lock-fail sets and Render's lpSurface arg compares equal.  Sets
  where a lock call is absent keep both lock values 1, so per-call rets
  alignment stays correct.
* exe's virtual unlock ([vtbl+0x80]) is hooked at a synthetic never-
  executed address in the exe image past this function (inline_ok --
  ours' UnLockSurface(uint,void*) has a different receiver/arity, so
  both unlock records are exempt; the compared stream proves the unlock
  SITES via the preceding Render/FrameSet sequence).
* exe-only inline helpers (CResRef ctor, 0x4428a0/0x442990, op==,
  UtilAssert, CResCell::Release) are inline_ok stubs; ours' un-inlined
  SetResRef@CVidCell AND ours' real CResRef(const CString&) temp ctor
  (0x6f1460, delegates into a real subtree the exe inlines away) are
  inline_ok on the ours side.
* pRes stays 0 on both sides (ctor/SetResRef stubbed): Demand is a
  non-virtual CRes call (receiver 0, safe under a stub) and the exe's
  op==/store block is guarded by pRes!=0 @0x79e614 so it never fires.
* m_dwGBitMask only feeds fx.dwFillColor (passed by address; contents
  not compared) -- unplanted, reads 0 on both sides.
"""

from pathlib import Path

import layout

TRIPWIRE = 0x51510010
LPSURF_TOK = 0x5AF00000
UNLOCK_HOOK = 0x79EA00  # exe-image padding past 0x79E550's body; never organic code
NAME = b'ABCTILE'

_EXE_OFFS = {
    'nsurf': 0x9C,     # CVidMode::m_nSurfaces (unlock guards)
    'psurf': 0xA0,     # CVidMode::pSurfaces (IDirectDrawSurface**)
    'f174': 0x174,
    'f73a': 0x73A,
    'f8': 0xF8,        # CChitin::field_F8
    'is3d': 0x91C,     # CChitin::cVideo::m_bIs3dAccelerated
    'blitter': 0x7F2,  # CChitin::cVideo::cVidBlitter (Blt receiver)
}

CASE = {
    'name': 'loadfogowarsurfaces',
    'short': 'LoadFogOWarSurfaces',
    'exe': 0x79E550,
    'ours': ('map', '?LoadFogOWarSurfaces@CVidInf@@UAEXABVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidInf',
    'this_size': 0x800,
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ctor_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'opassign_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'resrefctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'resref_eq_ours': ('map', '??8CResRef@@QBEHABV0@@Z'),
        'resref_ne_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'setresref_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'realpal_ours': ('map', '?RealizePalette@CVidCell@@QAEXI@Z'),
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'lock_ours': ('map', '?LockSurface@CVidMode@@QAEHIPAUDDSURFACEDESC@@ABVCRect@@@Z'),
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'render_ours': ('map', '?Render@CVidCell@@UAEHPAGHHHABVCRect@@EIABVCPoint@@@Z'),
        'unlock_ours': ('map', '?UnLockSurface@CVidMode@@QAEHIPAX@Z'),
        'dtor_ours': ('map', '??1CVidCell@@QAE@XZ'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

_OFFS = {}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'orig':
        offs = dict(_EXE_OFFS)
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        offs = {
            'nsurf': layout.nested_offset(pdb, 'CVidInf', ('m_nSurfaces',)),
            'psurf': layout.nested_offset(pdb, 'CVidInf', ('pSurfaces',)),
            'f174': layout.nested_offset(pdb, 'CVidInf', ('field_174',)),
            'f73a': layout.nested_offset(pdb, 'CVidInf', ('field_73A',)),
            'f8': layout.nested_offset(pdb, 'CChitin', ('field_F8',)),
            'is3d': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated')),
            'blitter': layout.nested_offset(pdb, 'CChitin', ('cVideo', 'cVidBlitter')),
        }
    _OFFS[side] = offs
    return offs


SET_LIST = [
    {'key': 'happy', 'a2len': 7, 'f73len': 0, 'lock6': 1, 'lock7': 1, 'p6': 1, 'p7': 1, 'is3d': 0, 'f8': 0},
    {'key': 'name73', 'a2len': 0, 'f73len': 7, 'lock6': 1, 'lock7': 1, 'p6': 1, 'p7': 1, 'is3d': 0, 'f8': 0},
    {'key': 'empty-bail', 'a2len': 0, 'f73len': 0, 'lock6': 1, 'lock7': 1, 'p6': 1, 'p7': 1, 'is3d': 0, 'f8': 0},
    {'key': 'is3d-bail', 'a2len': 7, 'f73len': 0, 'lock6': 1, 'lock7': 1, 'p6': 1, 'p7': 1, 'is3d': 1, 'f8': 0},
    {'key': 'f8-bail', 'a2len': 7, 'f73len': 0, 'lock6': 1, 'lock7': 1, 'p6': 1, 'p7': 1, 'is3d': 0, 'f8': 1},
    {'key': 'lock6-fail', 'a2len': 7, 'f73len': 0, 'lock6': 0, 'lock7': 1, 'p6': 1, 'p7': 1, 'is3d': 0, 'f8': 0},  # FLIP: exe skips arm 7 (0x79e701)
    {'key': 'lock7-fail', 'a2len': 7, 'f73len': 0, 'lock6': 1, 'lock7': 0, 'p6': 1, 'p7': 1, 'is3d': 0, 'f8': 0},
    {'key': 'no-surf6', 'a2len': 7, 'f73len': 0, 'lock6': 1, 'lock7': 1, 'p6': 0, 'p7': 1, 'is3d': 0, 'f8': 0},
    {'key': 'no-surf7', 'a2len': 7, 'f73len': 0, 'lock6': 1, 'lock7': 1, 'p6': 1, 'p7': 0, 'is3d': 0, 'f8': 0},
]

SETS = {s['key']: {k: v for k, v in s.items() if k != 'key'} for s in SET_LIST}


def _plant_cstring(m, buf, obj, ln):
    # MFC CString: CStringData {nRefs, nDataLength, nAllocLength, data};
    # m_pchData = buf+12 puts nDataLength at m_pchData-8 (exe's read and
    # compat/mfc_string.h Header()->nDataLength agree).
    from struct import pack
    m.uc.mem_write(buf + 4, pack('<I', ln))
    m.uc.mem_write(buf + 12, NAME[:ln] + b'\x00')
    m.uc.mem_write(obj, pack('<I', buf + 12))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    from struct import pack

    BLK_PTR[0] = BLK_LO
    offs = _build_offsets(side, pe)

    CH = blk_alloc(0x1000)   # fake CChitin (g_pChitin target)
    this = blk_alloc(0x800)  # fake CVidInf
    psb = blk_alloc(0x20)    # pSurfaces array (8 entries)
    surf6 = blk_alloc(0x40)  # fake IDirectDrawSurface 6
    surf7 = blk_alloc(0x40)  # fake IDirectDrawSurface 7
    fvt_this = blk_alloc(0x100)
    fsvt = blk_alloc(0x100)  # fake surface vtable ([+0x80] = unlock hook)
    str73 = blk_alloc(0x20)  # field_73A string buffer
    stra2 = blk_alloc(0x20)  # a2 string buffer
    cs_a2 = blk_alloc(8)     # a2 CString object (arg, passed by ref)

    m = Machine(
        side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
        [('pname', cs_a2, 4, 'ref')],
    )

    # fake this-vtable: nothing dispatches through it; tripwire fill so an
    # accidental virtual dispatch is caught, not wild.
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fvt_this + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(this, pack('<I', fvt_this))

    # fake surface vtable: tripwire except [+0x80] (exe's virtual Unlock).
    for slot in range(0, 0x100, 4):
        m.uc.mem_write(fsvt + slot, pack('<I', TRIPWIRE))
    m.uc.mem_write(fsvt + 0x80, pack('<I', UNLOCK_HOOK))
    m.uc.mem_write(surf6, pack('<I', fsvt))
    m.uc.mem_write(surf7, pack('<I', fsvt))

    m.uc.mem_write(psb + 4 * 6, pack('<I', surf6 if inp['p6'] else 0))
    m.uc.mem_write(psb + 4 * 7, pack('<I', surf7 if inp['p7'] else 0))
    m.uc.mem_write(this + offs['psurf'], pack('<I', psb))
    m.uc.mem_write(this + offs['nsurf'], pack('<I', 8))

    m.uc.mem_write(CH + offs['is3d'], pack('<I', inp['is3d']))
    m.uc.mem_write(CH + offs['f8'], pack('<I', inp['f8']))
    gp = addrs['gpchitin_orig'] if side == 'orig' else addrs['gpchitin_ours']
    m.uc.mem_write(gp, pack('<I', CH))

    _plant_cstring(m, str73, this + offs['f73a'], inp['f73len'])
    _plant_cstring(m, stra2, cs_a2, inp['a2len'])

    is_orig = side == 'orig'

    # CVidCell ctor / dtor -- compared (receiver-only records).
    m.add_stub({
        'name': 'CVidCell::CVidCell()',
        'kind': 'code',
        'addr': 0x7ACD70 if is_orig else addrs['ctor_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CVidCell::~CVidCell()',
        'kind': 'code',
        'addr': 0x7AD0F0 if is_orig else addrs['dtor_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    # CString::operator=(const CString&) -- receiver &field_73A, arg &a2.
    m.add_stub({
        'name': 'CString::operator=(const CString&)',
        'kind': 'code',
        'addr': 0x7FCD07 if is_orig else addrs['opassign_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        # Receiver mask: the exe keeps field_73A at this+0x73A while ours'
        # PDB layout puts it at this+0x73C (documented 2-byte member-offset
        # divergence inside CVidInf; COMPAT RULE forbids relayout).  Masking
        # the receiver above the divergent low byte keeps the record
        # compared (which object is assigned, on which sets) without
        # failing on the known offset delta.  Both sides still must pick
        # the SAME arm (field_73A receiver vs some other object).
        'arg_masks': [0xFF00, None],
        'default': {'ret': 0},
    })

    # CVidCell::SequenceSet(short) / FrameSet(short) -- short masked at width.
    for nm, ex, key in (
        ('CVidCell::SequenceSet(short)', 0x7AE290, 'seqset_ours'),
        ('CVidCell::FrameSet(short)', 0x7ADFF0, 'frameset_ours'),
    ):
        m.add_stub({
            'name': nm,
            'kind': 'code',
            'addr': ex if is_orig else addrs[key],
            'conv': 'thiscall',
            'nargs': 1,
            'pop': 4,
            'arg_masks': [None, 0xFFFF],
            'default': {'ret': 0},
        })

    # CResCell::Demand -- non-virtual, receiver pRes==0 on both sides.
    m.add_stub({
        'name': 'CResCell::Demand()',
        'kind': 'code',
        'addr': 0x77F4E0 if is_orig else addrs['demand_ours'],
        'conv': 'thiscall',
        'nargs': 0,
        'pop': 0,
        'arg_masks': [None],
        'default': {'ret': 0},
    })

    # CVidCell::RealizePalette(uint)
    m.add_stub({
        'name': 'CVidCell::RealizePalette(uint)',
        'kind': 'code',
        'addr': 0x7AE210 if is_orig else addrs['realpal_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None, None],
        'default': {'ret': 0},
    })

    # CVidBlitter::Blt -- receiver g_pChitin->cVideo.cVidBlitter both sides;
    # (pSurf, &rTileRect, NULL, NULL, DDBLT_WAIT|DDBLT_COLORFILL, &fx).
    m.add_stub({
        'name': 'CVidBlitter::Blt(IDirectDrawSurface*,RECT*,void*,void*,uint,DDBLTFX*)',
        'kind': 'code',
        'addr': 0x7B6840 if is_orig else addrs['blt_ours'],
        'conv': 'thiscall',
        'nargs': 6,
        'pop': 24,
        'arg_masks': [None] * 7,
        'default': {'ret': 0},
    })

    # CVidMode::LockSurface(uint,DDSURFACEDESC*,const CRect&) -- THE FLIP
    # stub.  rets [lock6, lock7] drive the 0x79e701/0x79e88f branches;
    # rets_writes plant the desc (lPitch +0x10, lpSurface +0x24) on every
    # call so asserts pass and Render's lpSurface/lPitch compare equal.
    m.add_stub({
        'name': 'CVidMode::LockSurface(uint,DDSURFACEDESC*,const CRect&)',
        'kind': 'code',
        'addr': 0x799FA0 if is_orig else addrs['lock_ours'],
        'conv': 'thiscall',
        'nargs': 3,
        'pop': 12,
        'arg_masks': [None, None, None, None],
        'rets': [inp['lock6'], inp['lock7']],
        'default': {'ret': 1},
        'rets_writes': [
            [(1, [0, 0, 0, 0, 0x300, 0, 0, 0, 0, LPSURF_TOK])],
            [(1, [0, 0, 0, 0, 0x300, 0, 0, 0, 0, LPSURF_TOK])],
        ],
    })

    # CVidCell::Render(ushort*,ulong,long,long,const CRect&,uint,long,const CPoint&)
    m.add_stub({
        'name': 'CVidCell::Render(ushort*,ulong,long,long,const CRect&,uint,long,const CPoint&)',
        'kind': 'code',
        'addr': 0x7AF060 if is_orig else addrs['render_ours'],
        'conv': 'thiscall',
        'nargs': 8,
        'pop': 32,
        'arg_masks': [None] * 9,
        'default': {'ret': 0},
    })

    if is_orig:
        # exe-only inline helpers: inlined SetResRef plumbing, the live-path
        # UtilAssert (ours keeps asserts in cold blocks past ret 4), and the
        # CResCell::Release from the inlined CVidCell teardown (ours' dtor
        # stub subsumes it).
        m.add_stub({
            'name': 'CResRef::CResRef(const CString&) [inlined]',
            'kind': 'code',
            'addr': 0x78A970, 'side': 'orig',
            'conv': 'thiscall',
            'nargs': 1,
            'pop': 4,
            'arg_masks': [None, None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
        for nm, ex in (
            ('SetResRef cell [inlined 0x4428a0]', 0x4428A0),
            ('SetResRef bah [inlined 0x442990]', 0x442990),
        ):
            m.add_stub({
                'name': nm,
                'kind': 'code',
                'addr': ex,
                'conv': 'thiscall',
                'nargs': 3,
                'pop': 12,
                'arg_masks': [None, None, None, None],
                'default': {'ret': 0},
                'inline_ok': True,
            })
        m.add_stub({
            'name': 'CResRef::operator== [inlined]',
            'kind': 'code',
            'addr': 0x78ABB0, 'side': 'orig',
            'conv': 'thiscall',
            'nargs': 1,
            'pop': 4,
            'arg_masks': [None, None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
        m.add_stub({
            'name': 'UtilAssert(int,const char*,const char*,const char*)',
            'kind': 'code',
            'addr': 0x780C00, 'side': 'orig',
            'conv': 'cdecl',
            'nargs': 4,
            'pop': 16,
            'arg_masks': [None] * 5,
            'default': {'ret': 0},
            'inline_ok': True,
        })
        m.add_stub({
            'name': 'CResCell::Release() [inlined dtor tail]',
            'kind': 'code',
            'addr': 0x77F820, 'side': 'orig',
            'conv': 'thiscall',
            'nargs': 0,
            'pop': 0,
            'arg_masks': [None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
        # exe's virtual unlock: call [vtbl+0x80], receiver = fake surface
        # vtable, args (lpSurface, surf).  Hooked at UNLOCK_HOOK (planted at
        # fsvt+0x80).  inline_ok: ours' UnLockSurface(uint,void*) has this
        # as receiver and a different arity -- not comparable by shape.
        m.add_stub({
            'name': 'IDirectDrawSurface::Unlock [virtual, exe-only]',
            'kind': 'code',
            'addr': UNLOCK_HOOK,
            'conv': 'thiscall',
            'nargs': 2,
            'pop': 8,
            'arg_masks': [None, None, None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
    else:
        m.add_stub({
            'name': 'CVidMode::UnLockSurface(uint,void*)',
            'kind': 'code',
            'addr': addrs['unlock_ours'],
            'conv': 'thiscall',
            'nargs': 2,
            'pop': 8,
            'arg_masks': [None, None, None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
        m.add_stub({
            'name': 'CResRef::CResRef(const CString&) [ours real ctor]',
            'kind': 'code',
            'addr': addrs['resrefctor_ours'],
            'conv': 'thiscall',
            'nargs': 1,
            'pop': 4,
            'arg_masks': [None, None],
            'default': {'ret': 0},
            'inline_ok': True,
        })
        # The rest of the CResRef/SetResRef cluster ours-side: SetResRef is
        # a real out-of-line call in ours (the exe inlines its plumbing,
        # stubbed above) and it compares/demands on the temp resref --
        # real ResMgr state the fixture does not model (a nonempty name
        # reaches a demand path that throws).  Stub the whole cluster
        # inline_ok, mirroring the exe-side treatment; the compared
        # call sequence (ctor stub record above) still proves both sides
        # construct the temp on exactly the same sets.
        for nm, key, nargs, pop in (
            ('CResRef::operator== [ours]', 'resref_eq_ours', 1, 4),
            ('CResRef::operator!= [ours]', 'resref_ne_ours', 1, 4),
            ('CVidCell::SetResRef(const CResRef&,int,int,int) [ours]', 'setresref_ours', 4, 16),
        ):
            m.add_stub({
                'name': nm,
                'kind': 'code',
                'addr': addrs[key],
                'conv': 'thiscall',
                'nargs': nargs,
                'pop': pop,
                'arg_masks': [None] * (nargs + 1),
                'default': {'ret': 0},
                'inline_ok': True,
            })
        m.add_stub({
            'name': '__security_check_cookie',
            'kind': 'code',
            'addr': addrs['scc_ours'],
            'conv': 'cdecl',
            'nargs': 0,
            'pop': 0,
            'arg_masks': [None],
            'rets': [0],
            'keep_eax': True,
            'inline_ok': True,
        })

    m.add_stub({
        'name': 'TRIPWIRE (unseeded vtable slot)',
        'kind': 'func',
        'addr': TRIPWIRE,
        'conv': 'cdecl',
        'nargs': 0,
        'pop': 0,
        'default': {'ret': 0},
    })

    return m
