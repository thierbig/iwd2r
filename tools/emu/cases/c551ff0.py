"""0x551FF0 CVisibilityMap::BltFogOWar(surface, const TILE_CODE&) -> void.

Fog-of-war second pass (static cdecl, same reach chain and plantings as
c551a90): calls the REAL BltDitherPattern(0x551A90) first (its body runs
inside this case -- both passes land in one recorded stream), then walks
the same 4 TILE_CODE bytes switching on code & 0xF to draw the
unexplored corner from pSurfaces[6] (+0x18): 3->rect1 BltFast 0x11,
6->rect0 Blt DDFX6, 7->rect2 Blt DDFX4, 9->rect0 BltFast, 0xB->rect2
BltFast, 0xC->rect1 Blt DDFX6, 0xD->rect2 Blt DDFX2, 0xE->rect2 Blt
DDFX6, 0xF-> the black fill (ApplyBrightnessContrast ->
ConvertToSurfaceRGB -> Blt(src=0, rect=0, 0x1000400 colorfill)).  Codes
0/1/2/4/5/8/A draw nothing in this pass.

Stubbed callees (kind 'code', RECORDED -- the call stream IS the check):
- CVidInf::GetFogOWarTileRect (byte-width id arg via arg_masks,
  rets_writes fill the CRect per call ordinal: dither-pass ids first,
  then fog-pass ids, quadrant order within each pass; content is
  fixture-driven and unread by the stubs),
- CVidBlitter::BltFast / CVidBlitter::Blt (value args pin quadrant
  offsets, source surface, flags; stack-local pointers normalize to
  STACK*),
- CVidMode::CheckResults (do-while blit-retry gate; ret 1 default =
  one blit per loop; set 'flip' scripts rets [0,1]*16 so every blit
  loops exactly twice -- the control-flow-driving ret flip, proven by
  the doubled Blt/BltFast stream in --verbose),
- CVidMode::ApplyBrightnessContrast / CVidMode::ConvertToSurfaceRGB
  (0xF arm chain; fixture COLORREFs flow between them and into the
  recorded args).

Sets drive the 4 TILE_CODE bytes (NW,NE,SW,SE); high nibbles stay in
non-arm rows or known arms (BltDitherPattern's jump table is unclamped,
h<3 is exe UB):
- none     10 42 84 A5: zero calls in BOTH passes.
- ditherfog 36 97 BC FE: dither-pass BltFast arms + fog-pass Blt/BltFast
           arms (rect ids 0/1/2 exercised).
- fill     4F 6D 7C EB: the 0xF colorfill arm plus dither-pass Blt arms
           (6/7/E) and fog 0xD/0xC/0xB arms.
- flip     39 B6 CF 30, rets [0,1]*16: every blit loop doubles.
"""

import struct
from pathlib import Path

GW = {'gfotr': 0x79E4A0, 'gcheck': 0x799F40, 'gblt': 0x7B6840,
      'gbltfast': 0x7B68B0, 'gabc': 0x795E00, 'gctsr': 0x795D50,
      'gchitin': 0x8CF6DC}
OW = {
    'gfotr_ours': ('map', '?GetFogOWarTileRect@CVidInf@@QAEXEAAVCRect@@@Z'),
    'gcheck_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
    'gblt_ours': ('map',
                  '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@'
                  '01IPAUDDBLTFX@@@Z'),
    'gbltfast_ours': ('map',
                      '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0'
                      'PAURECT@@I@Z'),
    'gabc_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
    'gctsr_ours': ('map', '?ConvertToSurfaceRGB@CVidMode@@QAEII@Z'),
    'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
}

# fixture rect per fog-tile id (deterministic; unread by the stubs)
GFOTR_RECT = {0: (0, 0, 16, 16), 1: (16, 0, 32, 16), 2: (0, 16, 16, 32),
              3: (0, 0, 32, 32), 4: (32, 0, 64, 32), 5: (64, 0, 96, 32),
              6: (0, 32, 32, 64), 7: (32, 32, 64, 64)}
# BltDitherPattern arm per high nibble (evidence 551A90.md)
DITHER_ARM = {3: 5, 6: 4, 7: 7, 9: 4, 0xB: 6, 0xC: 5, 0xD: 7, 0xE: 6,
              0xF: 3}
# BltFogOWar arm per low nibble (evidence 551FF0.md table)
FOG_ARM = {3: 1, 6: 0, 7: 2, 9: 0, 0xB: 2, 0xC: 1, 0xD: 2, 0xE: 2}

CASE = {
    'name': 'CVisibilityMap::BltFogOWar',
    'short': 'BltFogOWar',
    'exe': 0x551FF0,
    'ours': ('map',
             '?BltFogOWar@CVisibilityMap@@SAXPAVIDirectDrawSurface@@'
             'ABUTILE_CODE@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': dict(GW, **OW),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        assert ch['pActiveEngine'][0] == 0x3C4
        assert ch['cVideo'][0] == 0x7EA
        wp = layout.our_offsets(pdb, 'CWarp')
        assert wp['pVidMode'][0] == 0x4
        vd = layout.our_offsets(pdb, 'CVideo')
        assert vd['cVidBlitter'][0] == 0x8
        vm = layout.our_offsets(pdb, 'CVidMode')
        assert vm['pSurfaces'][0] == 0xA0

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x900)
    warp = blk_alloc(8)
    vidinf = blk_alloc(0xA4)
    surfarr = blk_alloc(0x20)
    sblk = blk_alloc(4)
    tblk = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'cdecl', 0, 0,
                [('surface', sblk, 4, 'val'), ('tile', tblk, 4, 'ref')])

    # --- planted graph (identical values both sides) ---
    surf6 = 0x71000180
    surf7 = 0x710001C0
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', warp))
    m.uc.mem_write(warp + 4, struct.pack('<I', vidinf))
    m.uc.mem_write(vidinf + 0xA0, struct.pack('<I', surfarr))
    m.uc.mem_write(surfarr + 0x18, struct.pack('<I', surf6))
    m.uc.mem_write(surfarr + 0x1C, struct.pack('<I', surf7))
    m.uc.mem_write(sblk, struct.pack('<I', 0x71000200))
    m.uc.mem_write(tblk, bytes(inp['codes']))

    # --- GetFogOWarTileRect rets_writes: one entry per call ordinal --
    # the dither pass runs to completion first (its ids in quadrant
    # order), then the fog pass (its ids in quadrant order). ---
    gw = []
    for c in inp['codes']:
        h, l = c >> 4, c & 0xF
        if h in DITHER_ARM and l != h:
            x, y, r, b = GFOTR_RECT[DITHER_ARM[h]]
            gw.append([(1, [(x, 4), (y, 4), (r, 4), (b, 4)])])
    for c in inp['codes']:
        l = c & 0xF
        if l in FOG_ARM:
            x, y, r, b = GFOTR_RECT[FOG_ARM[l]]
            gw.append([(1, [(x, 4), (y, 4), (r, 4), (b, 4)])])

    gcheck = {'name': 'CVidMode::CheckResults', 'kind': 'code',
              'addr': a('gcheck'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
              'default': {'ret': 1}}
    if inp.get('rets'):
        gcheck['rets'] = inp['rets']
    for spec in (
        gcheck,
        {'name': 'CVidInf::GetFogOWarTileRect', 'kind': 'code',
         'addr': a('gfotr'), 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
         'arg_masks': [0xFFFFFFFF, 0xFF, 0xFFFFFFFF],
         'default': {'ret': 0}, 'rets_writes': gw},
        {'name': 'CVidBlitter::BltFast', 'kind': 'code', 'addr': a('gbltfast'),
         'conv': 'thiscall', 'nargs': 6, 'pop': 24, 'default': {'ret': 0}},
        {'name': 'CVidBlitter::Blt', 'kind': 'code', 'addr': a('gblt'),
         'conv': 'thiscall', 'nargs': 6, 'pop': 24, 'default': {'ret': 0}},
        {'name': 'CVidMode::ApplyBrightnessContrast', 'kind': 'code',
         'addr': a('gabc'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'default': {'ret': 0x00112233}},
        {'name': 'CVidMode::ConvertToSurfaceRGB', 'kind': 'code',
         'addr': a('gctsr'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
         'default': {'ret': 0x00334455}},
    ):
        m.add_stub(spec)
    return m


SETS = {
    'none': {'codes': (0x10, 0x42, 0x84, 0xA5)},
    'ditherfog': {'codes': (0x36, 0x97, 0xBC, 0xFE)},
    'fill': {'codes': (0x4F, 0x6D, 0x7C, 0xEB)},
    'flip': {'codes': (0x39, 0xB6, 0xCF, 0x30), 'rets': [0, 1] * 16},
}
