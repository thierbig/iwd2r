"""0x79C770 CVidInf::FXPrep(rFXRect&, dwFlags, ptPos&, ptReference&, rClip&) [thiscall].

.fx cell prep: 3d texel-rect clear, COPYFROMBACK/CLEARFILL dispatch,
optional debug border.  exe 0x79C770 vs ours src/CVidInf.cpp (marker
0x79C770).

exe shapes covered (addresses cited in the code comments):
  0x79c7a1-0x79c7ec  3d arm split on cVideo.field_13A ([g_pChitin+0x924]):
                     arm A set (0x79c7a5-0x79c7bd) (bottom-top)<<9 dwords
                     = Height*2048 bytes; arm B clear (0x79c7cd-0x79c7ec)
                     (bottom-top)*(right-left) dwords = W*H*4 bytes.
                     ours previously memset Height*2048 unconditionally --
                     FIXED (see commit history); the d3d-tight set proves
                     the split byte-for-byte through the image lane.
  0x79c7fc-0x79c826  assert fires when (flags&0x80)&&(flags&0x100).
  0x79c829-0x79c848  DDBLTFX dwSize=0x64, dwFillColor=this->field_24;
                     virtual GetFXSurfacePtr [edx+0xc8]; NULL -> FALSE.
  0x79c84e-0x79c894  pt flips (flags 0x10/0x20) + pt = ptPos - pt.
  0x79c896-0x79c8a2  flags&0x80 -> FXBltBackTo(pt, rFXRect, rClip, flags).
  0x79c8ac-0x79c94a  flags&0x100 -> cVideo.cVidBlitter.Blt loop (receiver
                     g_pChitin+0x7F2) with CheckResults and the
                     SURFACELOST / WASSTILLDRAWING retry.
  0x79c94d-0x79c9f8  this->field_170 -> GetFXSurface + 4x DrawLine border
                     (coords verified against the listing per call).
  0x79c9fe           ret TRUE.

Pinned by listing instead of lane checks (both sides read the same planted
blocks; the values are fixed by the two listings):
  - Blt's &fx is a stack local on both sides (masked); dwSize=0x64 exe
    0x79c831 / ours dwSize=sizeof(fx), dwFillColor=this->field_24 (0x24
    compared through the `this` final state).
  - FXBltBackTo's &pt is a stack local on both sides (masked); the pt math
    is fixed by the listings and ptPos/ptReference are shared planted args.
  - UtilAssert's string args differ per image (masked); the fire condition
    is exercised by the assert-fire set (noreturn on both sides).

Image lane: CVideo3d::texImageData (exe 0x907B20 / ours map) preseeded
0xAA over 0x2400 bytes.  exe lowers the 3d clear to inline rep stosd;
ours calls memset out of line (ours-only 'fill'-action stub, inline_ok),
so a wrong clear size shows up as an image DIFF, not a call DIFF.
"""

import struct
from pathlib import Path

CASE = {
    'name': '0x79C770 CVidInf::FXPrep',
    'short': 'CVidInf_FXPrep',
    'exe': 0x79C770,
    'ours': 'CVidInf::FXPrep',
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
        'tex': 0x907B20,
        'tex_ours': ('map', '?texImageData@CVideo3d@@2PAIA'),
        'gfxp': 0x79C680,
        'gfxp_ours': ('map', '?GetFXSurfacePtr@CVidInf@@UAEPAVIDirectDrawSurface@@I@Z'),
        'gfxs': 0x79C5F0,
        'gfxs_ours': ('map', '?GetFXSurface@CVidInf@@UAEHAAHI@Z'),
        'fxbbt': 0x79CA10,
        'fxbbt_ours': ('map', '?FXBltBackTo@CVidInf@@QAEXABVCPoint@@ABVCRect@@1I@Z'),
        'blt': 0x7B6840,
        'blt_ours': ('map', '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@01IPAUDDBLTFX@@@Z'),
        'check': 0x799F40,
        'check_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'drawline': 0x797B80,
        'drawline_ours': ('map', '?DrawLine@CVidMode@@UAEHHHHHIABVCRect@@I@Z'),
        'assert': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memset_ours': ('map', '_memset'),
    },
    'image': [{'name': 'texImageData', 'orig': 0x907B20,
               'ours': ('map', '?texImageData@CVideo3d@@2PAIA'),
               'size': 0x2400}],
}

# per-set inputs: m3d/f13a = cVideo.m_bIs3dAccelerated / field_13A,
# flags = dwFlags, fill170 = this->field_170, ps2 = pSurfaces[2]
# (0 = null surface).  blt = Blt ret script, cr = CheckResults ret.
SETS = {
    'd3d-fullstride': dict(m3d=1, f13a=1, flags=0, fill170=0, ps2=1),
    'd3d-tight': dict(m3d=1, f13a=0, flags=0, fill170=0, ps2=1),
    'null-surface': dict(m3d=0, f13a=0, flags=0, fill170=0, ps2=0),
    'copyfromback': dict(m3d=0, f13a=0, flags=0x80, fill170=0, ps2=1),
    'copyfromback-flipx': dict(m3d=0, f13a=0, flags=0x90, fill170=0, ps2=1),
    'copyfromback-flipxy': dict(m3d=0, f13a=0, flags=0xB0, fill170=0, ps2=1),
    'clearfill-ok': dict(m3d=0, f13a=0, flags=0x100, fill170=0, ps2=1),
    'clearfill-wasstill': dict(m3d=0, f13a=0, flags=0x100, fill170=0, ps2=1,
                               blt=[0x8876021C, 0]),
    'clearfill-lost': dict(m3d=0, f13a=0, flags=0x100, fill170=0, ps2=1,
                           blt=[0x887601C2, 0]),
    'clearfill-checkfail': dict(m3d=0, f13a=0, flags=0x100, fill170=0, ps2=1,
                                blt=[0x88760001], cr=0),
    'debugrect': dict(m3d=0, f13a=0, flags=0, fill170=1, ps2=1),
    'debugrect-gsfail': dict(m3d=0, f13a=0, flags=0, fill170=1, ps2=0),
    'assert-fire': dict(m3d=0, f13a=0, flags=0x180, fill170=0, ps2=1),
}


def build(side, inp, pe, addrs, ctx):
    from layout import our_offsets, nested_offset
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    chi = blk_alloc(0x800)
    this_size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(this_size)
    psarr = blk_alloc(0x20)
    vtbl = blk_alloc(0x100)
    rect = blk_alloc(16)
    clip = blk_alloc(16)
    ptpos = blk_alloc(8)
    ptref = blk_alloc(8)
    cells = blk_alloc(4)

    # ours-side live offsets, asserted against the exe literals the code
    # actually uses (a mismatch here is a layout finding, not fixture noise).
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        om = our_offsets(pdb, 'CVidInf')
        assert om['field_24'][0] == 0x24
        assert om['field_170'][0] == 0x170
        assert om['pSurfaces'][0] == 0xA0
        off_m3d = nested_offset(pdb, 'CChitin', ('cVideo', 'm_bIs3dAccelerated'))
        assert off_m3d == 0x91C
        off_f13a = nested_offset(pdb, 'CChitin', ('cVideo', 'field_13A'))
        assert off_f13a == 0x924
        off_blit = nested_offset(pdb, 'CChitin', ('cVideo', 'cVidBlitter'))
        assert off_blit == 0x7F2
    else:
        # exe literals: m_bIs3dAccelerated [g_pChitin+0x91C],
        # field_13A [g_pChitin+0x924] (0x79c7a3/0x79c7cd)
        off_m3d, off_f13a = 0x91C, 0x924

    # fake vftable: only the three slots FXPrep dispatches through are
    # planted -- any slot divergence shows as an ours-side jump into a
    # zero slot.  g_pChitin->m_bUseMirrorFX stays 0 (chi is zeroed).
    # DrawLine's slot diverges: exe 0x98 (0x79c992) vs ours 0x94
    # (built iwd2r.exe 0x836a4e) -- per-side offset, noted in the report.
    dl_slot = 0x94 if side == 'ours' else 0x98

    def seed(uc):
        uc.mem_write(this, b'\x77' * this_size)
        uc.mem_write(this, struct.pack('<I', vtbl))
        uc.mem_write(vtbl + 0xC8, struct.pack('<I', a('gfxp')))
        uc.mem_write(vtbl + 0xC4, struct.pack('<I', a('gfxs')))
        uc.mem_write(vtbl + dl_slot, struct.pack('<I', a('drawline')))
        uc.mem_write(this + 0x24, struct.pack('<I', 0x2A2A2A))
        uc.mem_write(this + 0xA0, struct.pack('<I', psarr))
        uc.mem_write(this + 0x170, struct.pack('<I', inp['fill170']))
        uc.mem_write(psarr + 8, struct.pack('<I', inp['ps2']))
        uc.mem_write(rect, struct.pack('<4i', 10, 20, 30, 22))
        uc.mem_write(clip, struct.pack('<4i', 5, 7, 195, 115))
        uc.mem_write(ptpos, struct.pack('<2i', 77, 88))
        uc.mem_write(ptref, struct.pack('<2i', 33, 44))
        uc.mem_write(a('chitin'), struct.pack('<I', chi))
        uc.mem_write(chi + off_m3d, struct.pack('<I', inp['m3d']))
        uc.mem_write(chi + off_f13a, struct.pack('<I', inp['f13a']))
        uc.mem_write(a('tex'), b'\xAA' * 0x2400)

    m = Machine(side, pe, addrs[side], 'thiscall', this, this_size, [
        ('rFXRect', rect, 16, 'ref'),
        ('dwFlags', cells, 4, 'val'),
        ('ptPos', ptpos, 8, 'ref'),
        ('ptReference', ptref, 8, 'ref'),
        ('rClip', clip, 16, 'ref'),
    ])
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['flags']))
    seed(m.uc)

    # exe 0x79c7fc-0x79c826 UtilAssert(0, exp, file, line) cdecl: string
    # args differ per image (masked); noreturn on both sides (exe call
    # site continues, ours int3-pads -- both terminate at the stub).
    m.add_stub({'name': 'CUtil::UtilAssert', 'addr': a('assert'),
                'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    # ours links /GS: FXPrep's epilogue calls __security_check_cookie;
    # exe VC6 has no cookie.  ours-only, dropped from the call list.
    m.add_stub({'name': '@__security_check_cookie@4',
                'addr': addrs['secchk_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'keep_eax': True, 'default': {'ret': 0}})
    # ours' 3d-clear memset is out of line (import thunk); exe inlines
    # rep stosd.  the fill action runs the real memset so a wrong size
    # lands in the image lane.
    m.add_stub({'name': 'memset', 'addr': addrs['memset_ours'],
                'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
                'inline_ok': True})
    # FXBltBackTo (exe 0x79c8a0 direct call, void, 4 stack args, pop 16):
    # &pt is a stack local on both sides -> mask stack arg 0.
    m.add_stub({'name': 'CVidInf::FXBltBackTo', 'addr': a('fxbbt'),
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'default': {'ret': 0},
                'arg_masks': [None, 0, None, None, None]})
    # cVideo.cVidBlitter.Blt (exe callee 0x7b6840, thiscall, 6 stack args,
    # pop 24): receiver g_pChitin+0x7F2 left unmasked on purpose -- it is
    # the free layout check for the cVidBlitter nesting.  &fx masked.
    blt = {'name': 'CVidBlitter::Blt', 'addr': a('blt'),
           'conv': 'thiscall', 'nargs': 6, 'pop': 24,
           'default': {'ret': 0},
           'arg_masks': [None, None, None, None, None, None, 0]}
    if 'blt' in inp:
        blt['rets'] = list(inp['blt'])
    m.add_stub(blt)
    # CVidMode::CheckResults (exe 0x799f40 direct, pop 4): hr drives the
    # retry loop -- fully compared.
    chk = {'name': 'CVidMode::CheckResults', 'addr': a('check'),
           'conv': 'thiscall', 'nargs': 1, 'pop': 4,
           'default': {'ret': 1}, 'arg_masks': [None, None]}
    if 'cr' in inp:
        chk['default'] = {'ret': inp['cr']}
    m.add_stub(chk)
    # DrawLine (exe virtual [edx+0x98] -> 0x797b80, 7 stack args, pop 28):
    # fully compared -- coords, nSurface, &rFXRect and color all drive the
    # border shape.
    m.add_stub({'name': 'CVidMode::DrawLine', 'addr': a('drawline'),
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'default': {'ret': 0}, 'arg_masks': [None] * 8})

    return m
