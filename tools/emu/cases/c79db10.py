"""0x79DB10 CVidInf::FXUnlock(dwFlags, pFxRect, ptRef&) [thiscall].

Unlocks the FX layer: optional convex-fill of the FX rect, then
GetFXSurface + unlock of the chosen surface.  exe 0x79DB10 vs ours
src/CVidInf.cpp (marker 0x79DB10).

exe shapes covered (addresses cited in the code comments):
  0x79db32-0x79db43  dwPolyFlags: 0x10 -> |=0x4, 0x20 -> |=0x8.
  0x79db5f           3d early-out jmp 0x79dd32 (TRUE) when
                     [g_pChitin+0x91C] m_bIs3dAccelerated.
  3d arm             pFxRect NULL -> TRUE with no calls (0x79db66);
                     ctor 0x7c0db0 on a frame local (0x79db6c); WORD[8]
                     vertices = left,top,right,top,right,bottom,left,
                     bottom built at the frame local (0x79db74-0x79dbb4,
                     interleaved across the SetPoly arg pushes);
                     SetPoly(&v,4) 0x7c18b0 (0x79dbbb); EH-state write 0.
  0x79dbc6-0x79dbd4  field_13A split: set -> lPitch = [0x85e838]<<9
                     (=4<<9=2048: PE dword 0x85e838 is 4 ==
                     CVidTile::BYTES_PER_TEXEL, ours CVidImage.cpp:14;
                     CVIDINF_FX_WIDTH 512 src/CVidInf.h:21), clear ->
                     lPitch = (right-left)*[0x85e838] over
                     m_rLockedRect 0x160/0x168.
  0x79dc11           FillPoly 0x7c13a0 (ptRef, dwFlags, dwColor=
                     [esi+0x24], rClip=pFxRect, lPitch, pSurface=
                     texImageData 0x907B20 -- masked, addresses differ
                     per image); EH-state write -1; call 0x799ca0 (bare
                     `ret` -- VC6 eliminated ~CVidPoly the exe still
                     calls; ours elides) 0x79dc22; jmp 0x79dd32.
  0x79dc2c           non-3d: lpSurface=[esi+0x118] NULL ->
                     UtilAssert(exp, str, file, 0x20b1/ChVideo.cpp:8369)
                     0x780c00 cdecl noreturn (plain-nulllp set);
                     local poly + verts + SetPoly 0x7c18b0 + EH-state
                     write 1; FillPoly (0x79dcd3) pSurface=[esi+0x118]
                     (== the unlock arg, compared there), lPitch=
                     [esi+0x104], dwPolyFlags|0x2.
  0x79dce9-0x79dcf9  tail: GetFXSurface(&nSurface, dwFlags) via
                     [edx+0xC4] -- REAL both sides (c79c770 precedent);
                     FALSE -> 0x79dd37 (return eax=FALSE).
  0x79dd01-0x79dd22  inlined CVidMode::UnLockSurface: bounds nSurface
                     >= [esi+0x9C] -> skip (oob-skip set); NULL
                     pSurfaces[n] -> skip; Unlock via COM slot [edx+
                     0x80] stdcall.  ours calls REAL CVidMode::
                     UnLockSurface (src/CVidMode.cpp:2343) whose shim
                     IDirectDrawSurface::Unlock is vtable slot 3
                     (platform/ddraw_shim.h:236) -- per-side slot
                     offset, both converge on the same fake-surface
                     stub so the callee choice still compares.
  0x79dd28-0x79dd32  m_SurfaceDesc.lpSurface=NULL store; mov eax,1.
  0x79c5f0-0x79c67b  GetFXSurface (real): m3d -> nSurface=0/FALSE;
                     nSurface=-1 default; mirror [chi+0x178]
                     (0x79c61f) && pSurfaces[3] && dwFlags&0x30 ->
                     3; else pSurfaces[2] -> 2; else FALSE.  exe
                     mirror offset 0x178 CONFIRMS ours CChitin.h:208
                     `// #guess`.

Verification lanes: the FillPoly lPitch VALUE (2048 / 1280 / planted
0x500), the dwPolyFlags derivation (0x2/0x6/0xA/0xE), the fake-surface
callee choice (slot 2 -> unlock vs slot 3 -> unlock3), the unlock
lpSurface arg ([esi+0x118] value), and the BOOL return (TRUE/FALSE).
SetPoly's &vertices and both CVidPoly locals are frame addresses
(masked); the vertex WORD values ride the write-sequence compare.

Pinned by listing instead of lane checks:
  - EH-state frame writes (E+0x68 = 0/1/-1, VC6 SEH) have no ours
    counterpart -> sets reaching SetPoly demote to EQUAL(state); the
    state/calls/ret lanes still compare.
  - UtilAssert string args differ per image (masked); the 8369 line
    constant is pinned by listing (exe 0x79dcd0 arg 0x20b1).
  - FillPoly's pSurface (texImageData 0x907B20 vs ours' own global) is
    masked; the plain-arm dest value is proven via the unlock arg lane.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x79DB10 CVidInf::FXUnlock',
    'short': 'CVidInf_FXUnlock',
    'exe': 0x79DB10,
    'ours': 'CVidInf::FXUnlock',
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
        'gfxs': 0x79C5F0,
        'gfxs_ours': ('map', '?GetFXSurface@CVidInf@@UAEHAAHI@Z'),
        'ctor': 0x7C0DB0,
        'ctor_ours': ('map', '??0CVidPoly@@QAE@XZ'),
        'setp': 0x7C18B0,
        'setp_ours': ('map', '?SetPoly@CVidPoly@@QAEXPAGG@Z'),
        'fillp': 0x7C13A0,
        'fillp_ours': ('map', '?FillPoly@CVidPoly@@QAEHPAGHABVCRect@@IIABVCPoint@@@Z'),
        'dtor0': 0x799CA0,
        'unlock': 0x799CA1,
        'unlock_ours': ('map', '?DrawHLine16@CVidPoly@@QAEXPAXHHIABVCRect@@ABVCPoint@@@Z'),
        'unlock3': 0x799CA5,
        'unlock3_ours': ('map', '?DrawHLine32@CVidPoly@@QAEXPAXHHIABVCRect@@ABVCPoint@@@Z'),
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
}

# per-set inputs: m3d/f13a/mirror = cVideo.m_bIs3dAccelerated /
# field_13A / m_bUseMirrorFX, flags = dwFlags, lp = m_SurfaceDesc.
# lpSurface (0 = NULL, assert-fire), nullrect = pFxRect NULL, ps2/ps3 =
# pSurfaces[2]/[3] present, mns = m_nSurfaces override.
# Expected outcome per set (locked rect (0,0,320,200), lPitch 0x500,
# field_24 0x2A2A2A):
#   3d-f13a         FillPoly pitch 2048, polyflags 0x2, TRUE, no tail
#   3d-width        FillPoly pitch 1280 (=320*4), polyflags 0x2
#   3d-flags30      FillPoly pitch 2048, polyflags 0xE (0xC|0x2)
#   3d-nullrect     TRUE, no calls at all
#   plain-rect      FillPoly pitch 0x500, polyflags 0x2, slot-2 unlock
#   plain-flags10   polyflags 0x6
#   plain-flags20   polyflags 0xA
#   plain-flags30   polyflags 0xE
#   plain-nullrect  no fill, slot-2 unlock, TRUE
#   plain-nulllp    terminated at UtilAssert (noreturn) both sides
#   plain-gfxs-fail GetFXSurface FALSE -> return FALSE, no unlock
#   mirror-slot3    mirror+flags 0x30+ps3 -> slot-3 unlock3, polyflags 0xE
#   mirror-fallback mirror but flags&0x30==0 -> slot-2 unlock
#   oob-skip        m_nSurfaces=2 -> bounds skip, lpSurface=NULL, TRUE
SET_LIST = [
    ('3d-f13a',         dict(m3d=1, f13a=1, flags=0)),
    ('3d-width',        dict(m3d=1, f13a=0, flags=0)),
    ('3d-flags30',      dict(m3d=1, f13a=1, flags=0x30)),
    ('3d-nullrect',     dict(m3d=1, f13a=0, flags=0, nullrect=1)),
    ('plain-rect',      dict(m3d=0, f13a=0, flags=0)),
    ('plain-flags10',   dict(m3d=0, f13a=0, flags=0x10)),
    ('plain-flags20',   dict(m3d=0, f13a=0, flags=0x20)),
    ('plain-flags30',   dict(m3d=0, f13a=0, flags=0x30)),
    ('plain-nullrect',  dict(m3d=0, f13a=0, flags=0, nullrect=1)),
    ('plain-nulllp',    dict(m3d=0, f13a=0, flags=0, lp=0)),
    ('plain-gfxs-fail', dict(m3d=0, f13a=0, flags=0, ps2=0)),
    ('mirror-slot3',    dict(m3d=0, f13a=0, flags=0x30, mirror=1, ps3=1)),
    ('mirror-fallback', dict(m3d=0, f13a=0, flags=0, mirror=1)),
    ('oob-skip',        dict(m3d=0, f13a=0, flags=0, mns=2)),
]
SETS = dict(SET_LIST)


def build(side, inp, pe, addrs, ctx):
    from layout import nested_offset, our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x800)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    psarr = blk_alloc(0x20)
    vtbl = blk_alloc(0x100)
    svtbl = blk_alloc(0x100)
    svtbl2 = blk_alloc(0x100)
    sobj2 = blk_alloc(0x10)
    sobj3 = blk_alloc(0x10)
    rect = blk_alloc(16)
    pt = blk_alloc(8)
    cells = blk_alloc(4)
    prect = blk_alloc(4)

    # ours-side live offsets, asserted against the exe literals the code
    # actually uses (a mismatch here is a layout finding, not fixture noise).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidInf')
        assert om['pSurfaces'][0] == 0xA0
        assert om['m_nSurfaces'][0] == 0x9C
        assert om['m_rLockedRect'][0] == 0x160
        off_pitch = nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lPitch'))
        assert off_pitch == 0x104
        off_lps = nested_offset(pdb, 'CVidInf', ('m_SurfaceDesc', 'lpSurface'))
        assert off_lps == 0x118
        off_m3d = nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
        assert off_m3d == 0x91C
        off_f13a = nested_offset(pdb, 'CChitin', ('cVideo', 'field_13A'))
        assert off_f13a == 0x924
        och = our_offsets(pdb, 'CChitin')
        assert och['m_bUseMirrorFX'][0] == 0x178
        off_mirror = och['m_bUseMirrorFX'][0]
    else:
        # exe literals: m_bIs3dAccelerated [g_pChitin+0x91C] (0x79db5f),
        # field_13A [g_pChitin+0x924] (0x79dbc6), m_bUseMirrorFX
        # [g_pChitin+0x178] (0x79c61f), m_nSurfaces 0x9C / pSurfaces 0xA0
        # (0x79dd01/0x79dd0b), lPitch 0x104 / lpSurface 0x118
        # (0x79dcd3/0x79dd18), m_rLockedRect 0x160/0x168 (0x79dbd4).
        off_m3d, off_f13a, off_mirror = 0x91C, 0x924, 0x178

    # exe IDirectDrawSurface::Unlock = COM slot 0x80 (0x79dd22); ours'
    # shim declares Unlock at slot 3 (platform/ddraw_shim.h:236) ->
    # vtable offset 0xC.  Both fake surfaces get their per-side slot.
    uslot = 0x80 if side == 'orig' else 0xC

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', vtbl))
        uc.mem_write(vtbl + 0xC4, struct.pack('<I', a('gfxs')))
        uc.mem_write(this + 0x9C, struct.pack('<I', inp.get('mns', 4)))
        uc.mem_write(this + 0xA0, struct.pack('<I', psarr))
        uc.mem_write(this + 0x24, struct.pack('<I', 0x2A2A2A))
        uc.mem_write(this + 0x104, struct.pack('<I', 0x500))
        uc.mem_write(this + 0x118,
                     struct.pack('<I', inp.get('lp', 0x51600000)))
        uc.mem_write(this + 0x160, struct.pack('<4i', 0, 0, 320, 200))
        # fake surfaces: slot 2 (default unlock), slot 3 (unlock3 --
        # the slot-3 choice is proven by the callee, not the args).
        uc.mem_write(sobj2, struct.pack('<I', svtbl))
        uc.mem_write(sobj3, struct.pack('<I', svtbl2))
        uc.mem_write(svtbl + uslot, struct.pack('<I', a('unlock')))
        uc.mem_write(svtbl2 + uslot, struct.pack('<I', a('unlock3')))
        uc.mem_write(psarr + 0, struct.pack('<I', 0x51500001))
        uc.mem_write(psarr + 4, struct.pack('<I', 0x51500002))
        uc.mem_write(psarr + 8, struct.pack('<I', sobj2 if inp.get('ps2', 1) else 0))
        uc.mem_write(psarr + 12, struct.pack('<I', sobj3 if inp.get('ps3', 0) else 0))
        uc.mem_write(rect, struct.pack('<4i', 10, 20, 110, 90))
        uc.mem_write(pt, struct.pack('<2i', 33, 44))
        uc.mem_write(cells, struct.pack('<I', inp['flags']))
        # pFxRect travels as a value cell so the nullrect sets can push
        # a literal NULL pointer.
        uc.mem_write(prect, struct.pack('<I',
                    0 if inp.get('nullrect') else rect))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        uc.mem_write(chi + off_m3d, struct.pack('<I', inp['m3d']))
        uc.mem_write(chi + off_f13a, struct.pack('<I', inp['f13a']))
        if inp.get('mirror'):
            uc.mem_write(chi + off_mirror, struct.pack('<I', 1))

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, [
        ('dwFlags', cells, 4, 'val'),
        ('pFxRect', prect, 4, 'val'),
        ('ptRef', pt, 8, 'ref'),
    ])
    seed(m.uc)

    # exe 0x79dcd0 UtilAssert(exp, str, file, 0x20b1) cdecl: string args
    # differ per image (masked); noreturn on both sides (plain-nulllp).
    m.add_stub({'name': 'CUtil::UtilAssert', 'addr': a('assert'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    # ours links /GS: FXUnlock has stack locals -> cookie check in the
    # epilogue; exe VC6 has none.  ours-only, dropped from the call list.
    m.add_stub({'name': '@__security_check_cookie@4',
                'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'keep_eax': True, 'default': {'ret': 0}})
    # CVidPoly ctor (exe 0x7c0db0 direct, thiscall, no stack args):
    # stubbed on both sides -- the per-side DrawHLine16 pmf stores would
    # be write-seq noise on top of the EH-state divergence.
    m.add_stub({'name': 'CVidPoly::CVidPoly', 'addr': a('ctor'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0}})
    # CVidPoly::SetPoly(WORD*, WORD) (exe 0x7c18b0, thiscall, pop 8):
    # receiver and &vertices are frame addresses (masked); nVertices=4
    # compared.  The vertex WORD values ride the write-sequence compare.
    m.add_stub({'name': 'CVidPoly::SetPoly', 'addr': a('setp'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'default': {'ret': 0},
                'arg_masks': [0, 0, None]})
    # CVidPoly::FillPoly(WORD*, int, CRect&, DWORD, DWORD, CPoint&)
    # (exe 0x7c13a0, thiscall, pop 24): lPitch (the field_13A split),
    # rClip (pFxRect forwarded), dwColor (field_24) and dwPolyFlags all
    # compared; receiver is a frame local and pSurface is texImageData
    # (per-image addresses) -> masked.
    m.add_stub({'name': 'CVidPoly::FillPoly', 'addr': a('fillp'),
                'conv': 'thiscall', 'nargs': 6, 'pop': 24,
                'default': {'ret': 0},
                'arg_masks': [0, 0, None, None, None, None, None]})
    # exe 0x799ca0 = VC6-eliminated ~CVidPoly the exe still calls
    # (0x79dc22/0x79dce4, bare `ret`); ours elides it -> exe-only stub,
    # dropped from the compared call list (c79c770 precedent).
    if side == 'orig':
        m.add_stub({'name': '~CVidPoly (eliminated)', 'addr': addrs['dtor0'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': 0}})
    # fake-surface Unlock: exe calls COM slot [vtbl+0x80] stdcall with
    # (this, lpSurfaceData) on the stack (0x79dd22); ours reaches the
    # same stub through REAL CVidMode::UnLockSurface and the shim's
    # thiscall slot 0xC.  Same (surface, lpSurface) arg pair compared.
    m.add_stub({'name': 'IDirectDrawSurface::Unlock', 'addr': a('unlock'),
                'conv': 'stdcall' if side == 'orig' else 'thiscall',
                'nargs': 2 if side == 'orig' else 1,
                'pop': 8 if side == 'orig' else 4,
                'default': {'ret': 0}, 'arg_masks': [None, None]})
    # second fake surface vtable: mirror-slot3 must dispatch HERE, not
    # to unlock -- the callee choice is the slot-selection proof.
    m.add_stub({'name': 'IDirectDrawSurface::Unlock(slot3)',
                'addr': a('unlock3'),
                'conv': 'stdcall' if side == 'orig' else 'thiscall',
                'nargs': 2 if side == 'orig' else 1,
                'pop': 8 if side == 'orig' else 4,
                'default': {'ret': 0}, 'arg_masks': [None, None]})

    return m
