"""0x551A90 CVisibilityMap::BltDitherPattern(surface, const TILE_CODE&) -> void.

Fog-of-war dither blitter (static cdecl): 4 quadrant passes at offsets
(0,0),(32,0),(0,32),(32,32); per quadrant the TILE_CODE byte splits into
high nibble h (dither arm selector) and low nibble l (the tile's own
code); a blit happens iff h has a switch arm (jump table 0x551FB0 on
h-3, arms 3/6/7/9/B/C/E/F) AND l != h.  The exe DOES bounds-check the
index (0x551B32 add eax,-3; 0x551B35 cmp eax,0xC; 0x551B38 ja default):
h<3 and h>0xF fall to the no-blit default, and the table entries for
h=4/5/8/A route there too (4/8 pinned by 'none', 5/A by 'noarm-h5A').

Arm map ticked from dis 0x551B45-0x551F83 (id = byte at 0x85DE46+id-3,
ascending ids 3..7) vs src/CVisibility.cpp:255 (our UNEXPLORED_* enum
values 3/6/7/9/B/C/D/E/F reproduce it exactly):
  F=BltFast(3, pSurfaces[6])   9=BltFast(4, [7])   D=BltFast(7, [7])
  3=BltFast(5, [7])  B=BltFast(6, [7])
  C=Blt(5, fx, [7])  E=Blt(6, fx, [7])  6=Blt(4, fx, [7])  7=Blt(7, fx, [7])
All BltFast flags 0x11 (SRCCOLORKEY|WAIT); all Blt flags 0x1008800
(WAIT|KEYSRC|DDFX) with fx.dwDDFX=6 (MIRRORLEFTRIGHT|MIRRORUPDOWN) and
rDest = (x, y, x+32, y+32) -- the stores at 0x551CB5-0x551CDC look
scrambled only until the arg pushes are counted; &rDest is 0x551CE9's
lea with esp 16 below frame top.  Only arm h=F reads pSurfaces[6]
([surfarr+0x18]); every other arm reads [surfarr+0x1C].

exe 0x551A90 reach chain (all planted, identical values both sides):
  mov eax,ds:0x8CF6DC; mov eax,[eax+0x3C4]   g_pChitin -> pActiveEngine
  mov esi,[eax+4]                            CWarp::pVidMode (CVidInf*)
  mov edi,[esp+0xE0] / mov eax,[esp+0xE4]    cdecl args (surface, &code)
  mov ecx,ds:0x8CF6DC; add ecx,0x7F2         blitter this = chitin+0x7EA
                                             (CChitin::cVideo) +8 (cVidBlitter)
  mov ecx,[esi+0xA0]; mov edx,[ecx+0x18]/+0x1C  pSurfaces[6]/[7]

Stubbed callees (kind 'code', RECORDED -- the call stream IS the check:
which quadrants blit, which arm fired, x/y, source surface, flags):
- CVidInf::GetFogOWarTileRect(id BYTE, CRect&): called once per blitting
  quadrant, BEFORE its blit loop; the id arg is compared at byte width
  (arg_masks -- sub-dword param, ours' codegen may push dead high bits).
  rets_writes fills the CRect through the slot-1 pointer (per-call-
  ordinal entries; content is fixture-driven and unread by the stubs).
- CVidBlitter::BltFast(surface, x, y, src, &rTile, flags): stack-local
  pointer args normalize to STACK* on both sides; the value args (x/y
  quadrant offsets, src surface handle, DDBLTFAST flags) pin the arm.
- CVidBlitter::Blt(surface, &rDest, src, &rTile, flags, &fx): ditto.
- CVidMode::CheckResults(hr): the do-while blit-retry gate, ret 1 by
  default (one blit per quadrant).  Set 'mixflip' scripts rets
  [0,1]*8 so every blit loops exactly twice (16 recorded CheckResults
  calls, blits doubled) -- a control-flow-driving ret flip proven by
  the doubled Blt/BltFast stream.

Sets drive the 4 TILE_CODE bytes (NW,NE,SW,SE):
- none    33 44 88 99: arm-present-but-l==h skips (33/99) and no-arm
          skips (44/88): zero blit calls.
- bltfast 35 94 B7 FD: all four quadrants take BltFast arms (3/9/B/F).
- blt     61 72 C3 E5: all four take Blt arms (6/7/C/E).
- mixflip F0 32 6A BC: BltFast/BltFast/Blt/BltFast, each looped twice.
- noarm-h5A 50 AF 04 02: table entries h=5/h=A and ja-default h<3 (h=0)
          all take the no-blit default: zero calls of anything.

Fake surface handles are opaque (stubs never deref); the planted chitin
graph exists only so the exe's own prologue loads resolve.
"""

import struct
from pathlib import Path

GW = {'gfotr': 0x79E4A0, 'gcheck': 0x799F40, 'gblt': 0x7B6840,
      'gbltfast': 0x7B68B0, 'gchitin': 0x8CF6DC}
OW = {
    'gfotr_ours': ('map', '?GetFogOWarTileRect@CVidInf@@QAEXEAAVCRect@@@Z'),
    'gcheck_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
    'gblt_ours': ('map',
                  '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@'
                  '01IPAUDDBLTFX@@@Z'),
    'gbltfast_ours': ('map',
                      '?BltFast@CVidBlitter@@QAEHPAVIDirectDrawSurface@@II0'
                      'PAURECT@@I@Z'),
    'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
}

# fixture rect per fog-tile id (deterministic; both sides see the same id)
GFOTR_RECT = {3: (0, 0, 32, 32), 4: (32, 0, 64, 32), 5: (64, 0, 96, 32),
              6: (0, 32, 32, 64), 7: (32, 32, 64, 64)}
# evidence-decoded arm per high nibble: (blit fn, GetFogOWarTileRect id)
ARM = {3: ('bltfast', 5), 6: ('blt', 4), 7: ('blt', 7), 9: ('bltfast', 4),
       0xB: ('bltfast', 6), 0xC: ('blt', 5), 0xD: ('bltfast', 7),
       0xE: ('blt', 6), 0xF: ('bltfast', 3)}

CASE = {
    'name': 'CVisibilityMap::BltDitherPattern',
    'short': 'BltDitherPattern',
    'exe': 0x551A90,
    'ours': ('map',
             '?BltDitherPattern@CVisibilityMap@@SAXPAVIDirectDrawSurface@@'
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

    # --- planted graph (identical values both sides); slot +0x18 is array
    # index 6 (arm h=F), +0x1C is index 7 (every other arm) ---
    s_idx6 = 0x71000180
    s_idx7 = 0x710001C0
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x3C4, struct.pack('<I', warp))
    m.uc.mem_write(warp + 4, struct.pack('<I', vidinf))
    m.uc.mem_write(vidinf + 0xA0, struct.pack('<I', surfarr))
    m.uc.mem_write(surfarr + 0x18, struct.pack('<I', s_idx6))
    m.uc.mem_write(surfarr + 0x1C, struct.pack('<I', s_idx7))
    m.uc.mem_write(sblk, struct.pack('<I', 0x71000200))
    m.uc.mem_write(tblk, bytes(inp['codes']))

    # --- GetFogOWarTileRect rets_writes: one entry per call ordinal, in
    # quadrant order for each blitting quadrant (fixture semantics; the
    # rect content is not read by any stub). ---
    gw = []
    for c in inp['codes']:
        h, l = c >> 4, c & 0xF
        if h in ARM and l != h:
            l_, t_, r_, b_ = GFOTR_RECT[ARM[h][1]]
            gw.append([(1, [(l_, 4), (t_, 4), (r_, 4), (b_, 4)])])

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
    ):
        m.add_stub(spec)
    return m


SETS = {
    'none': {'codes': (0x33, 0x44, 0x88, 0x99)},
    'bltfast': {'codes': (0x35, 0x94, 0xB7, 0xFD)},
    'blt': {'codes': (0x61, 0x72, 0xC3, 0xE5)},
    'mixflip': {'codes': (0xF0, 0x32, 0x6A, 0xBC), 'rets': [0, 1] * 8},
    'noarm-h5A': {'codes': (0x50, 0xAF, 0x04, 0x02)},
}
