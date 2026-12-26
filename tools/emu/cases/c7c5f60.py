"""0x7C5F60 CVidTile::ReadyTexture(nTextureId, dwFlags, dwAlpha)
(thiscall, ret 0xC) -- the 3D texture upload for one tile: guards
(nTextureId >= 9 or == 2, pRes != NULL), demands the tile, asserts if
GetTileData() is NULL (UtilAssert __LINE__ 1465, noreturn both sides),
stores m_dwFlags, then runs the GL sequence glDeleteTextures /
glBindTexture / glTexParameterf x2 (MAG/MIN filter, GL_NEAREST as the
float 9728.0f = 0x46180000) / glPixelStorei / glTexImage2D with
six CheckResults3d calls interleaved, sets
g_pChitin->cVideo.field_13E = nTextureId, feeds glTexImage2D arg 2
with g_pChitin->cVideo.field_136, blits the 8-bit tile into the static
m_pPixels RGBA buffer through BltTile8To32 first, and releases the
tile.  Ours src/CVidImage.cpp:1438 (docstring pins 0x7C5F60; assert
line 1465).  exe receiver fields: pRes [esi+0xa0], m_dwFlags
[esi+0xa4], embedded m_cPalette esi+4, m_paletteAffects esi+0x28.

Callee lanes.  CResTile::Demand/GetTileData/GetTileSize/Release,
CVidPalette::SetPalette/Realize and CVidTile::BltTile8To32 are
same-shape thiscalls on both sides and stay in the compared lane,
verifying order (Demand, GetTileData | GetTileSize | SetPalette |
Realize | BltTile8To32 | glBindTexture.. | Release) and arguments.
GetTileData rets the planted data block (0 on the assert set) so
pTileData reaches the blit lane as a comparable address; GetTileSize
rets 64 (0x48 in the flip set) and the blit CSize& is a stack local on
both sides (masked, STACK* norm).

GL lane.  Both images lower GL through .data function pointers (exe
0x907600 glDeleteTextures / 0x907528 glBindTexture / 0x9079cc
glTexParameterf / 0x907820 glPixelStorei / 0x9079c8 glTexImage2D;
ours the CVideo3d::gl* statics resolved from the build map), so the
case plants per-side hook addresses on STUB_PAGE into those pointers
and both sides call the SAME named stdcall stubs -- the stream compares
arg-for-arg including float bit patterns (the 0x46180000 GL_NEAREST
float is compared exactly).  glDeleteTextures arg 1 is the address of
the caller's textures[1] stack local (STACK* norm, masked).
glTexImage2D's data pointer is each side's own static m_pPixels
array (exe immediate 0xA09FC8, ours lea of its map symbol -- the
mangled 2PAIA is an array on both sides, proven at runtime: ours
pushes its symbol address even with the pointee planted) -- masked
per image, as is Realize's rgbTempPal arg and BltTile8To32's surface
arg (exe immediates 0x9064F8 / 0xA09FC8).

Receiver-mode seam.  exe INLINES the CChitin::GetCurrentVideoMode
getter (chases [g_pChitin]->+0x3c4 -> [x+4], xor on NULL) and calls
CheckResults3d DIRECT 0x7BEA80; ours calls the real getter -- stubbed
ours-only (inline_ok, ret 0, matching the unplanted +0x3c4 arm) -- then
CheckResults3d via the map body.  c79d220 pattern.  Per-set ret drives
the flip proof.  field_136/field_13E live on the embedded cVideo:
exe chitin+0x920 / chitin+0x928, ours resolved with
layout.nested_offset and asserted equal.  __security_check_cookie
stubbed ours-only (cdecl, inline_ok, keep_eax).

Static-data seams: TYPE_RESOURCE is read from each side's own .data
(exe word 0x85E848, ours its map symbol) and compared live at the
SetPalette lane.  Assert arm: UtilAssert
(0x780C00 / map) cdecl 4 noreturn arg_masks 0 -- the exe's trailing
Release+FALSE is dead code past the noreturn, ours int3-pads.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CVidTile::ReadyTexture (2-arg)',
    'short': 'VidTile::ReadyTexture',
    'exe': 0x7C5F60,
    'ours': ('map', '?ReadyTexture@CVidTile@@QAEHHII@Z'),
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
        'check_ours': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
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
        'setpal_orig': 0x7BF390,
        'setpal_ours': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'realize_orig': 0x7BF150,
        'realize_ours': ('map', '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
        'blit_orig': 0x7CE830,
        'blit_ours': ('map', '?BltTile8To32@CVidTile@@QAEHPAIHPAEABVCSize@@HI@Z'),
        'mpixels_ours': ('map', '?m_pPixels@CVidTile@@2PAEA'),
        'rgbt_ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
    },
}

# stub hook offsets on STUB_PAGE, planted into each side's GL fn pointer
_HK = {
    'glDeleteTextures': 0x130,
    'glBindTexture': 0x140,
    'glTexParameterf': 0x150,
    'glPixelStorei': 0x160,
    'glTexImage2D': 0x180,
}

_GL_ORIG = {
    'glDeleteTextures': 0x907600,   # call [0x907600]  @0x7C5FBE
    'glBindTexture': 0x907528,      # call [0x907528]  @0x7C60A1
    'glTexParameterf': 0x9079cc,    # call [0x9079cc]  @0x7C60D6, 0x7C610A
    'glPixelStorei': 0x907820,      # call [0x907820]  @0x7C6137
    'glTexImage2D': 0x9079c8,       # call [0x9079c8]  @0x7C6181
}

_GL_OURS_MAP = {
    'glDeleteTextures': '?glDeleteTextures@CVideo3d@@2P6GXHPBI@ZA',
    'glBindTexture': '?glBindTexture@CVideo3d@@2P6GXII@ZA',
    'glTexParameterf': '?glTexParameterf@CVideo3d@@2P6GXIIM@ZA',
    'glPixelStorei': '?glPixelStorei@CVideo3d@@2P6GXIH@ZA',
    'glTexImage2D': '?glTexImage2D@CVideo3d@@2P6GXIHHHHHIIPBX@ZA',
}

_GL_CONV = {  # (nargs, pop) -- GL is __stdcall (P6G), callee pops
    'glDeleteTextures': (2, 8),
    'glBindTexture': (2, 8),
    'glTexParameterf': (3, 12),
    'glPixelStorei': (2, 8),
    'glTexImage2D': (9, 36),
}

# GL .data pointer map symbols (ours), added to extras after definition
CASE['extra'].update(
    {('gl_%s_ours' % k): ('map', v) for k, v in _GL_OURS_MAP.items()})

# exe pins (disasm 0x7C5F60-0x7C61BE)
EXE_PRES = 0xA0        # mov ecx,[esi+0xa0]        CVidTile::pRes
EXE_FLAGS = 0xA4       # mov [esi+0xa4],ebp        m_dwFlags
EXE_CPAL = 0x4         # lea edi,[esi+4]           embedded m_cPalette
EXE_AFF = 0x28         # lea eax,[esi+0x28]        m_paletteAffects
EXE_RES_PAL = 0x50     # mov ecx,[eax+0x50]        CResTile::m_pPalette
EXE_CH_F136 = 0x920    # mov ecx,[eax+0x920]       cVideo.field_136
EXE_CH_F13E = 0x928    # mov [ecx+0x928],eax       cVideo.field_13E
EXE_MPIXELS = 0xA09FC8  # push 0xa09fc8            static m_pPixels array
EXE_RGBTPAL = 0x9064F8  # push 0x9064f8            static rgbTempPal array
GL_NEAREST_F = 0x46180000  # 9728.0f, the float bits of GL_NEAREST (0x2600)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc, STUB_PAGE
    p = struct.pack

    BLK_PTR[0] = BLK_LO
    pal = blk_alloc(0x400)      # CResTile::m_pPalette target
    dtl = blk_alloc(0x100)      # pRes->GetTileData() ret (blit stubbed)
    presobj = blk_alloc(0x60)   # fake CResTile (only +0x50 is read)
    chitin = blk_alloc(0x1000)  # fake CChitin (cVideo embedded fields)
    nidb = blk_alloc(4)
    flgb = blk_alloc(4)
    alphb = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('nTextureId', nidb, 4, 'val'),
        ('dwFlags', flgb, 4, 'val'),
        ('dwAlpha', alphb, 4, 'val'),
    ])
    m.set_arg('nTextureId', 0, p('<i', inp['nid']))
    m.set_arg('dwFlags', 0, p('<I', inp['flags']))
    m.set_arg('dwAlpha', 0, p('<I', inp['alpha']))

    if side == 'orig':
        pres, flg, cpal, aff = EXE_PRES, EXE_FLAGS, EXE_CPAL, EXE_AFF
        ch136, ch13e = EXE_CH_F136, EXE_CH_F13E
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        vi = layout.our_offsets(pdb, 'CVidTile')
        pres = vi['pRes'][0]
        assert pres == EXE_PRES, hex(pres)
        flg = vi['m_dwFlags'][0]
        assert flg == EXE_FLAGS, hex(flg)
        cpal = vi['m_cPalette'][0]
        assert cpal == EXE_CPAL, hex(cpal)
        aff = vi['m_paletteAffects'][0]
        assert aff == EXE_AFF, hex(aff)
        ch136 = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_136'))
        assert ch136 == EXE_CH_F136, hex(ch136)
        ch13e = layout.nested_offset(pdb, 'CChitin', ('cVideo', 'field_13E'))
        assert ch13e == EXE_CH_F13E, hex(ch13e)

    # receiver: pRes (+ planted m_pPalette), m_dwFlags zeroed
    m.uc.mem_write(this + pres, p('<I', presobj if inp['pres'] else 0))
    m.uc.mem_write(this + flg, p('<I', 0))
    m.uc.mem_write(presobj + EXE_RES_PAL, p('<I', pal))
    # g_pChitin -> chitin block; cVideo.field_136 preseeded, .field_13E zero
    # (the body stores nTextureId there).  chitin+0x3c4 stays 0: the exe
    # inline getter takes the xor arm and ours' stubbed getter rets 0.
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))
    m.uc.mem_write(chitin + ch136, p('<I', inp['f136']))
    m.uc.mem_write(chitin + ch13e, p('<I', 0))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def gl_slot(name):
        ptr = _GL_ORIG[name] if side == 'orig' else addrs['gl_%s_ours' % name]
        m.uc.mem_write(ptr, p('<I', STUB_PAGE + _HK[name]))

    # GL entry points -- __stdcall (callee pops), compared arg-for-arg
    # both sides, including the float bit patterns.
    for name in _GL_ORIG:
        nargs, pop = _GL_CONV[name]
        masks = [None] * (nargs + 1)
        if name == 'glDeleteTextures':
            masks[1] = 0        # &textures[0] stack local (STACK* norm)
        if name == 'glTexImage2D':
            masks[8] = 0        # m_pPixels static array addr (per image)
        m.add_stub({
            'name': 'CVideo3d::%s' % name,
            'kind': 'func',
            'addr': STUB_PAGE + _HK[name],
            'conv': 'stdcall',
            'nargs': nargs,
            'pop': pop,
            'arg_masks': masks,
            'default': {'ret': 0},
        })
        gl_slot(name)

    # CVidMode::CheckResults3d -- __thiscall(int), callee pops 4.  exe:
    # direct 0x7BEA80 (six call sites); ours: map body.  Receiver 0 both
    # sides (unplanted +0x3c4 / stubbed getter).  Per-set ret = flip proof.
    m.add_stub({
        'name': 'CVidMode::CheckResults3d',
        'kind': 'code',
        'addr': 0x7BEA80 if side == 'orig' else addrs['check_ours'],
        'conv': 'thiscall',
        'nargs': 1,
        'pop': 4,
        'arg_masks': [None] * 2,
        'default': {'ret': inp['check_ret']},
    })
    # ours-only: CChitin::GetCurrentVideoMode (exe inlines it) + /GS cookie
    if side == 'ours':
        m.add_stub({'name': 'CChitin::GetCurrentVideoMode', 'kind': 'code',
                    'addr': addrs['gcv_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': 0}, 'inline_ok': True})
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['scc_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'rets': [0], 'keep_eax': True, 'inline_ok': True})

    # UtilAssert(FALSE, file, fmt, __LINE__ 1465): cdecl 4, caller pops,
    # noreturn both sides, args masked (string addresses differ per image)
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl', 4, 0,
         arg_masks=[0, 0, 0, 0], noreturn=True)  # cdecl: no receiver
    # CResTile seams: same-shape thiscalls, stay in the lane
    stub('CResTile::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    stub('CResTile::GetTileData', addrs['gettd_' + side], 'thiscall', 0, 0,
         default={'ret': dtl if inp['gtd'] else 0})
    stub('CResTile::GetTileSize', addrs['getts_' + side], 'thiscall', 0, 0,
         default={'ret': inp['tsz']})
    stub('CResTile::Release', addrs['rel_' + side], 'thiscall', 0, 0,
         default={'ret': 1})
    # CVidPalette seams (thiscall callee pops 4*nargs):
    # SetPalette(pPal, 256, TYPE_RESOURCE); arg0 masked: exe pushes its
    # pRes->m_pPalette block... same planted block both sides, comparable.
    stub('CVidPalette::SetPalette', addrs['setpal_' + side], 'thiscall',
         3, 12, arg_masks=[None] * 4, default={'ret': 0})
    # Realize(rgbTempPal, 32, dwFlags|0x400000, &m_paletteAffects, dwAlpha);
    # arg0 masked: rgbTempPal is each image's own static array
    stub('CVidPalette::Realize', addrs['realize_' + side], 'thiscall',
         5, 20, arg_masks=[None, 0, None, None, None, None],
         default={'ret': 0})
    # BltTile8To32(m_pPixels, 256, pTileData, blitSize&, 0, dwFlags);
    # arg0 masked (static array per image); blitSize is a stack CSize&
    # on both sides -> masked (STACK* norm)
    stub('CVidTile::BltTile8To32', addrs['blit_' + side], 'thiscall',
         6, 24, arg_masks=[None, 0, None, None, None, None, None],
         default={'ret': 1})
    return m


def _s(**kw):
    base = dict(nid=0x30, flags=0x21, alpha=0xF0, f136=3, pres=1, gtd=1,
                tsz=64, check_ret=0)
    base.update(kw)
    return base


SETS = {
    's1-small-id': _s(nid=5),
    's2-id-two': _s(nid=2),
    's3-id-nine': _s(nid=9),
    's4-pres-null': _s(pres=0),
    's5-tiledata-null': _s(gtd=0),
    's6-norm': _s(),
    's7-flip': _s(nid=2, flags=0x3300, alpha=0x5A, f136=4, tsz=0x48,
                  check_ret=1),
}
