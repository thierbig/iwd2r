"""0x7B1F70 CVidTile::Render(pSurface, x, y, rClip, pResDualTile,
nDitherSeed, dwFlags) (thiscall) -- the DUAL-tile Render: demands the
receiver's tile AND a second pResDualTile, clips the tile rect against
rClip moving BOTH tiles' data pointers (the left arm also sets
nDataJump), locks pSurface through its COM vtable and dispatches on
g_pChitin->cVideo.m_nBpp to BltDualTile8To16/24/32.  Ours
src/CVidImage.cpp:659 (docstring pins 0x7B1F70; assert line 6526).

Callee lanes.  CResTile::Demand/GetTileData/GetTileSize/Release and
CVidMode's RestoreSurfaces are same-shape thiscalls on both sides, so
they stay in the compared call lane and verify ORDER (Demand,Demand,
GetTileData,GetTileData,GetTileSize | [Restore] | Lock | blit | Unlock |
Release,Release).  GetTileData rets the two planted data blocks (dtl,
dual) so pData/pDualData reach the blit lane as comparable addresses;
GetTileSize rets 64 -> blitSize.

Lock/Unlock are COM virtuals and the sides DISAGREE on both convention
shape (exe stdcall with this as stack arg 0; ours thiscall with this in
ecx) and vtable slot (exe IDirectDrawSurface table has full COM
ordering: Lock vtbl+0x64 at 0x7B2152, Unlock vtbl+0x80 at 0x7B21D4;
ours platform/ddraw_shim.h declares only 13 virtuals: Lock slot 2
= +0x08, Unlock slot 3 = +0x0C).  The surface vtable block is therefore
filled PER SIDE in build() -- same block address both sides, each
side's own slots pointing at its own Lock/Unlock stub -- and all four
stubs are inline_ok so the lane drops them; their effect is verified
through the ddsd fills (Lock default writes materialize a 27-dword
DDSURFACEDESC with lPitch 0x400 and lpSurface = the planted surface
block, which the body then reads into the blit args) and through
side-effects (a lost/busy lock ret drives the RestoreSurfaces chain).
Unused surface-vtable slots point at a trap stub so a wrong exe slot
read would land somewhere loud, not silently on Lock.

exe-only seams: IsRectEmpty runs through USER32 IAT 0x8474C0 (0x7B1FC9
rClip, 0x7B2124 rTileRect) while ours expands CRect::IsRectEmpty
inline -- single-side iat stub, inline_ok, ret driven per set (the
tile-empty set scripts [0, 1]: non-empty clip, then empty tile rect).
The exe's [chitin+0x3c4] NULL arm derefs NULL through a vtable call
(0x7B2179-0x7B217D, exe quirk); the fixture always plants the chain,
so neither side can take it.  Ours calls
g_pChitin->GetCurrentVideoMode()->RestoreSurfaces() (stub rets vm,
inline_ok) where the exe chases [g_pChitin]->+0x3c4 -> [engine+4] ->
vtbl+0x100 directly; the vm object's vtable is filled all-slots with
one restore stub so either side's slot read lands on it (c4679e0
pattern) and the restore call itself stays comparable in the lane.
UtilAssert (0x7B1FA0, __LINE__ 6526) cdecl noreturn arg_masks 0.

Blit lane: BltDualTile8To16/24/32 are 9-arg thiscalls on both sides
(9 stack dwords + ecx=this, ret 0x24 by the callee... caller-side push
count verified 0x7B2202-0x7B2221) and stay in the lane with arg_masks
[None x5, 0xFF (nDitherSeed BYTE), 0 (blitSize is a stack CSize&),
None, None]; pSurface/lPitch/pData/pDualData/pResDualTile are all
planted-block provenance and compare by address.  ddsd is a stack
local on both sides -> STACK* norm.  The blit ret is bSuccess and is
flipped in the last set.

Carve-outs pinned by sets: the 0x7B2190 arm (lock failed for good:
Release pRes ONLY, no Unlock, no dual release), the 0x7B22A9 arm
(empty tile rect: Release BOTH, no Unlock), the 0x7B21E8 arm (unknown
bpp: Unlock + Release pRes only), null-pRes early FALSE, empty-clip
early FALSE, null-pSurface UtilAssert, and lost/busy retry each
driving exactly one Restore.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CVidTile::Render (dual)',
    'short': 'VidTile::RenderDual',
    'exe': 0x7B1F70,
    'ours': ('map', '?Render@CVidTile@@QAEHPAVIDirectDrawSurface@@'
                    'HHABVCRect@@PAVCResTile@@EI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidTile',
    'this_size': 0xA8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gcv_ours': ('map', '?GetCurrentVideoMode@CChitin@@QAEPAVCVidMode@@XZ'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'demand_orig': 0x780790,
        'demand_ours': ('map', '?Demand@CResTile@@QAEPAXXZ'),
        'gettd_orig': 0x780770,
        'gettd_ours': ('map', '?GetTileData@CResTile@@QAEPAEXZ'),
        'getts_orig': 0x780780,
        'getts_ours': ('map', '?GetTileSize@CResTile@@QAEHXZ'),
        'rel_orig': 0x7807D0,
        'rel_ours': ('map', '?Release@CResTile@@QAEHXZ'),
        'b16_orig': 0x7B25E0,
        'b16_ours': ('map', '?BltDualTile8To16@CVidTile@@QAEHPAGHPAE1'
                            'PAVCResTile@@EABVCSize@@HI@Z'),
        'b24_orig': 0x7CE3D0,
        'b24_ours': ('map', '?BltDualTile8To24@CVidTile@@QAEHPAIHPAE1'
                            'PAVCResTile@@EABVCSize@@HI@Z'),
        'b32_orig': 0x7CE930,
        'b32_ours': ('map', '?BltDualTile8To32@CVidTile@@QAEHPAIHPAE1'
                            'PAVCResTile@@EABVCSize@@HI@Z'),
    },
}

# exe pins (docs/evidence/7B1F70.md + disasm 0x7B214A-0x7B22CE)
EXE_PRES = 0xA0        # mov ecx,[ebp+0xa0]    CVidImage::pRes
EXE_ACT = 0x3C4        # [edx+0x3c4]           CChitin::cVideo
EXE_BPP = 0x7EA        # word [ecx+0x7ea]      cVideo.m_nBpp
EXE_VTBL_LOCK = 0x64   # call [edx+0x64]       0x7B2152
EXE_VTBL_UNLOCK = 0x80  # call [ecx+0x80]      0x7B21D4, 0x7B22A1
EXE_IAT_ISRECTEMPTY = 0x8474C0
EXE_IAT_SETRECT = 0x8474CC
DDERR_SURFACELOST = 0x887601C2
DDERR_SURFACEBUSY = 0x887601AE

# ours' platform/ddraw_shim.h IDirectDrawSurface virtual order:
# AddRef, Release, Lock, Unlock, ... -> Lock slot 2, Unlock slot 3
OURS_VTBL_LOCK = 0x08
OURS_VTBL_UNLOCK = 0x0C

STUB_LOCK = 0x61000000 + 0x100
STUB_UNLOCK = 0x61000000 + 0x140
STUB_RESTORE = 0x61000000 + 0x180
STUB_TRAP = 0x61000000 + 0x1C0

TILE_SIZE = 64


def _dds_fill(srf):
    # 27 dwords = sizeof(DDSURFACEDESC) 0x6C: dwSize, dwFlags, dwHeight,
    # dwWidth, lPitch, lpSurface, then deterministic filler through the
    # colour keys / pixel format the body never reads.
    fill = [0x6C, 0x0001000F, TILE_SIZE, TILE_SIZE, 0x400, srf]
    fill += [0x11111111 + i for i in range(21)]
    return fill


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    dtl = blk_alloc(0x100)      # pRes->GetTileData() ret (blit is stubbed)
    dual = blk_alloc(0x100)     # pResDualTile->GetTileData() ret
    srf = blk_alloc(0x100)      # ddsd.lpSurface target (never dereferenced)
    vtblk = blk_alloc(0x100)    # surface COM vtable
    vmb = blk_alloc(0x100)      # CVidMode vtable (restore)
    engine = blk_alloc(0x40)    # [chitin+0x3c4]
    vmobj = blk_alloc(0x40)     # [engine+4] / GetCurrentVideoMode() ret
    chitin = blk_alloc(0x2000)
    dcell = blk_alloc(4)        # this->pRes value
    dcell2 = blk_alloc(4)       # pResDualTile param value
    pcell = blk_alloc(4)        # pSurface param cell (the pushed value)
    iobj = blk_alloc(0x10)      # the COM IDirectDrawSurface object
    rclip = blk_alloc(0x10)
    a_x = blk_alloc(4)
    a_y = blk_alloc(4)
    a_s = blk_alloc(4)
    a_f = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('pSurface', pcell, 4, 'val'),
        ('x', a_x, 4, 'val'),
        ('y', a_y, 4, 'val'),
        ('rClip', rclip, 0x10, 'ref'),
        ('pResDualTile', dcell2, 4, 'val'),
        ('nDitherSeed', a_s, 4, 'val'),
        ('dwFlags', a_f, 4, 'val'),
    ])
    m.set_arg('pSurface', 0, p('<I', 0 if inp.get('psurf0') else iobj))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('rClip', 0, p('<4i', *inp['clip']))
    m.set_arg('pResDualTile', 0, p('<I', dcell2))
    m.set_arg('nDitherSeed', 0, p('<I', inp['seed']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))

    if side == 'orig':
        pres, bppoff = EXE_PRES, EXE_BPP
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        vi = layout.our_offsets(pdb, 'CVidTile')
        pres = vi['pRes'][0]
        assert pres == EXE_PRES, hex(pres)
        bppoff = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'm_nBpp'))
        assert bppoff == EXE_BPP, hex(bppoff)

    m.uc.mem_write(this + pres, p('<I', dcell))
    m.uc.mem_write(this + pres + 4, p('<I', 0))     # m_dwFlags
    m.uc.mem_write(iobj, p('<I', vtblk))
    m.uc.mem_write(rclip, p('<4i', *inp['clip']))
    # g_pChitin -> chitin -> cVideo(+0x3c4) -> engine+4 -> vm object;
    # ours reaches the vm through the GetCurrentVideoMode stub instead,
    # the plant is kept identical so the exe lane chases live pointers.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + EXE_ACT, p('<I', engine))
    m.uc.mem_write(engine + 4, p('<I', vmobj))
    m.uc.mem_write(vmobj, p('<I', vmb))
    m.uc.mem_write(chitin + bppoff, p('<H', inp['bpp']))

    # surface vtable: per-side slot fill -- exe COM ordering (Lock +0x64,
    # Unlock +0x80) vs ours' slim shim (+0x08/+0x0C); every other slot
    # aims at the trap stub so a misread slot cannot pass silently.
    for i in range(0x100 // 4):
        m.uc.mem_write(vtblk + 4 * i, p('<I', STUB_TRAP))
    m.uc.mem_write(vtblk + EXE_VTBL_LOCK, p('<I', STUB_LOCK))
    m.uc.mem_write(vtblk + EXE_VTBL_UNLOCK, p('<I', STUB_UNLOCK))
    if side == 'ours':
        m.uc.mem_write(vtblk + OURS_VTBL_LOCK, p('<I', STUB_LOCK))
        m.uc.mem_write(vtblk + OURS_VTBL_UNLOCK, p('<I', STUB_UNLOCK))
    # vm vtable: all-slots restore stub (c4679e0 pattern).  The exe's
    # RestoreSurfaces slot is +0x100 (call [eax+0x100] at 0x7B2171), so
    # the fill must cover past 0x100 -- a 0x100-byte fill leaves that
    # slot mapping-0 and the lost arm fetches eip=0.
    for i in range(0x104 // 4):
        m.uc.mem_write(vmb + 4 * i, p('<I', STUB_RESTORE))
    import os as _os
    if _os.environ.get('EMU_DEBUG_PROBE'):
        import sys as _sys
        _sys.stderr.write('DBG %s vtblk=%#x vmb=%#x iobj=%#x iobj0=%s lockslot=%s\n' % (
            side, vtblk, vmb, iobj,
            m.uc.mem_read(iobj, 4).hex(),
            m.uc.mem_read(vtblk + EXE_VTBL_LOCK, 4).hex()))
        import unicorn as _uni
        from unicorn.x86_const import UC_X86_REG_EDI as _EDI, UC_X86_REG_EDX as _EDX

        def _dbg(uc, addr, size, ud):
            if side == 'orig' and addr in (0x7b2132, 0x7b2141, 0x7b2152):
                edi = uc.reg_read(_EDI)
                edx = uc.reg_read(_EDX)
                slot = uc.mem_read(edx + EXE_VTBL_LOCK, 4).hex() if edx else '--'
                _sys.stderr.write('DBG@%#x edi=%#010x edx=%#010x [edx+64]=%s\n'
                                  % (addr, edi, edx, slot))
        m.uc.hook_add(_uni.UC_HOOK_CODE, _dbg)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # Lock: COM shape differs per side (exe stdcall, this on stack;
    # ours thiscall, this in ecx) -> inline_ok both sides; the ddsd
    # fill is a default write through the desc arg (exe slot 2, ours
    # slot 1) and applies on every call, so retry loops refill too.
    if side == 'orig':
        stub('IDirectDrawSurface::Lock', STUB_LOCK, 'stdcall', 5, 20,
             inline_ok=True,
             default={'writes': [(2, _dds_fill(srf))],
                      'ret': inp['lockr']},
             **({'rets': inp['locks']} if inp.get('locks') else {}))
        stub('IDirectDrawSurface::Unlock', STUB_UNLOCK, 'stdcall', 2, 8,
             inline_ok=True, default={'ret': 0})
    else:
        stub('IDirectDrawSurface::Lock', STUB_LOCK, 'thiscall', 4, 16,
             inline_ok=True,
             default={'writes': [(1, _dds_fill(srf))],
                      'ret': inp['lockr']},
             **({'rets': inp['locks']} if inp.get('locks') else {}))
        stub('IDirectDrawSurface::Unlock', STUB_UNLOCK, 'thiscall', 1, 4,
             inline_ok=True, default={'ret': 0})
    stub('IDirectDrawSurface::wrong-slot', STUB_TRAP, 'thiscall', 0, 0,
         default={'ret': 0x5A5A5A5A})
    stub('CVidMode::RestoreSurfaces', STUB_RESTORE, 'thiscall', 0, 0,
         default={'ret': 0})
    # exe-only USER32 imports (rTileRect built via SetRect at 0x7B2047);
    # ours expands CRect::SetRect/IsRectEmpty inline
    if side == 'orig':
        m.add_stub({'name': 'USER32::IsRectEmpty', 'kind': 'iat',
                    'addr': EXE_IAT_ISRECTEMPTY, 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': inp['isr']},
                    **({'rets': inp['isrs']} if inp.get('isrs') else {})})
        m.add_stub({'name': 'USER32::SetRect', 'kind': 'iat',
                    'addr': EXE_IAT_SETRECT, 'conv': 'stdcall',
                    'nargs': 5, 'pop': 20, 'inline_ok': True,
                    'default': {'ret': 1}})
    # UtilAssert(pSurface != NULL, __LINE__ 6526): cdecl 4, caller pops
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl', 4, 0,
         arg_masks=[0, 0, 0, 0], noreturn=True)
    # CResTile seams: same-shape thiscalls, stay in the lane
    stub('CResTile::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    stub('CResTile::GetTileData', addrs['gettd_' + side], 'thiscall', 0, 0,
         rets=[dtl, dual])
    stub('CResTile::GetTileSize', addrs['getts_' + side], 'thiscall', 0, 0,
         default={'ret': TILE_SIZE})
    stub('CResTile::Release', addrs['rel_' + side], 'thiscall', 0, 0,
         default={'ret': 1})
    # blitters: 9 stack dwords + ecx=this on both sides; nDitherSeed is
    # a BYTE param (dead high bytes), blitSize a stack CSize&
    for tag, key in (('16', 'b16'), ('24', 'b24'), ('32', 'b32')):
        stub('CVidTile::BltDualTile8To' + tag, addrs[key + '_' + side],
             'thiscall', 9, 36,
             arg_masks=[None, None, None, None, None, 0xFF, 0, None, None],
             default={'ret': inp['blitr']})
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gcv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': vmobj}})
    return m


def _s(**kw):
    base = dict(x=0, y=0, clip=(0, 0, TILE_SIZE, TILE_SIZE), bpp=32,
                lockr=0, blitr=1, isr=0, seed=0x2B, flags=0x200)
    base.update(kw)
    return base


SETS = {
    's1-base-32': _s(),
    's2-tight-clip-all-arms': _s(clip=(8, 8, 56, 56)),
    's3-bpp16': _s(bpp=16),
    's4-bpp24': _s(bpp=24),
    's5-lost-retry': _s(locks=[DDERR_SURFACELOST, 0]),
    's6-busy-retry': _s(locks=[DDERR_SURFACEBUSY, 0]),
    's7-lockfail-other': _s(locks=[0x887601C3]),
    's8-tile-empty': _s(clip=(-64, -64, -8, -8), isrs=[0, 1]),
    's9-null-surface': _s(psurf0=1),
    's10-pres-null': _s(),
    's11-clip-empty': _s(clip=(4, 4, 4, 4), isr=1),
    's12-bpp-other': _s(bpp=8),
    's13-blit-false': _s(blitr=0),
}
