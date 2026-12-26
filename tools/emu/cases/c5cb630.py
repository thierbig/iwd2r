"""0x5CB630 CInfTileSet::RenderBlack -- differential emu case.

exe: thiscall, ret 0x14; (pVidMode, nSurface, &rDest CRect, x, y).
3d arm: reads [g_pChitin 0x8CF6D8 +0x91C] (cVideo 0x7EA + m_b3d 0x132,
0x5CB638) and when set calls CVisibilityMap::BltFogOWar3d 0x553D00 as
`(x, y, &rDest, &TILE_CODE)` -- the 4th arg is the static at 0x84EDE8,
pushed last (0x5CB645-0x5CB675) -- and returns TRUE without touching
the surface path.

Surface path: edi = pVidMode; DDBLTFX.dwSize=0x64 (100) into the
stack local at 0x5CB686; RGB(3,1,3)=0x30103 -> CVidMode::
ApplyBrightnessContrast 0x795E00 -> CVidMode::ConvertToSurfaceRGB
0x795D50 -> fx.dwFillColor (stack store 0x5CB6A8, dropped lane).
pSurfaces at [pVidMode+0xA0], element [nSurface] (0x5CB69F-0x5CB6AB);
NULL element -> 0x5CB6B3-0x5CB6BB return FALSE.  Builds rClip =
(x, y, x+64, y+64) at [esp+0xC..0x18] and clamps against rDest:
left = max(left, rDest.left) 0x5CB6DC-0x5CB6F4; top = max(top,
rDest.top) 0x5CB6F6-0x5CB6FB; right = min(right, rDest.right)
0x5CB6FF-0x5CB707 (the min-store lands AFTER the 0x5CB704 `pop ebp`
-- the ebp push at 0x5CB6DE shifts every clamp store by 4, which is
why 0x5CB707 writes [esp+0x14] and still hits the right field);
bottom = min(bottom, rDest.bottom) 0x5CB70B-0x5CB714.  IsRectEmpty
through USER32 IAT [0x8474C0] (0x5CB718-0x5CB71D, stdcall pop 4);
nonzero -> 0x5CB723 return FALSE.  Then the blit loop 0x5CB732:
CVidBlitter::Blt 0x7B6840 as `g_pBaldurChitin[+0x7F2].Blt(pSurface,
&rClip, NULL, NULL, DDBLT_WAIT|DDBLT_COLORFILL 0x1000400, &fx)`
(0x5CB737-0x5CB751), CVidMode::CheckResults(hr) 0x799F40
(0x5CB758-0x5CB75E), retry while hr is DDERR_WASSTILLDRAWING
0x887601C2 or DDERR_SURFACELOST 0x8876021C (0x5CB765-0x5CB76E), else
eax=1 ret 0x14.

Ours (src/CInfinity.cpp:383-439) is the same shape: the 3d arm
BltFogOWar3d(x, y, rDest, UNEXPLORED_FULL), the RGB plumb, the
pSurfaces[nSurface] NULL guard, the same four max/min clamps, the
IsRectEmpty gate and the do-while retrying on the same two HRESULTs.
All callees are direct calls stubbed at the exe addresses / ours' map
symbols -- except IsRectEmpty: the exe side is the USER32 IAT call
(stubbed, scripted ret) while ours runs its REAL CRect::IsRectEmpty
body (map symbol ?IsRectEmpty@CRect@@QBEHXZ, no stack args) so the
empty-rect verdict is computed independently on each side.

Comparability notes: the 3d flag is a BOOL read through chitin+cVideo
-- exe literals 0x7EA/0x132 on the orig side, layout.our_offsets
('CChitin')['cVideo'] + ('CVideo')['m_bIs3dAccelerated'] LIVE on the
ours side; both write BOOL 0/1 and the arm split compares.  pSurfaces
offset: exe literal 0xA0, ours LIVE ('CVidMode')['pSurfaces'].
BltFogOWar3d is static/cdecl on both sides (exe caller cleans with
`add esp,0x10` at 0x5CB66B); its &TILE_CODE arg points into each
side's own image and is masked (arg 3).  Blt's `this` is
chitin+0x7F2 in the exe vs ours' own cVideo/cVidBlitter offsets --
masked (arg_masks[0]=0); &rDest/&rClip/&fx normalize to shared
stack/arg tokens.  fx CONTENTS (dwSize 100, dwFillColor) are stack
writes -- dropped from the write lane and disclosed here; the RGB
plumb is still pinned by comparing ConvertToSurfaceRGB's color ARG
(the scripted ApplyBrightnessContrast ret 0x5AA5 flowing through).
rClip CONTENTS are unobservable on the exe side (its IsRectEmpty is
the scripted stub); the clamp DIRECTIONS are pinned outcome-wise by
the empty sets: x=640 proves right-clamp is min (max would give a
704-wide non-empty rect and a blit), x=-65 proves left-clamp is max
and right min (left 0 > right -1 -> empty) -- a wrong-direction clamp
flips the return value on exactly these sets.
"""


CASE = {
    'name': 'CInfTileSet::RenderBlack',
    'short': 'InfTileSet::RB',
    'exe': 0x5CB630,
    'ours': ('map',
             '?RenderBlack@CInfTileSet@@QAEHPAVCVidMode@@HABVCRect@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        # image data slots: the exe reads the globals at the literals,
        # ours at its own image globals
        'gpc_orig': 0x8CF6D8,
        'gpc_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'fog_orig': 0x553D00,
        'fog_ours': ('map',
                     '?BltFogOWar3d@CVisibilityMap@@SAXHHABVCRect@@'
                     'ABUTILE_CODE@@@Z'),
        'abc_orig': 0x795E00,
        'abc_ours': ('map', '?ApplyBrightnessContrast@CVidMode@@QAEII@Z'),
        'rgb_orig': 0x795D50,
        'rgb_ours': ('map', '?ConvertToSurfaceRGB@CVidMode@@QAEII@Z'),
        'blt_orig': 0x7B6840,
        'blt_ours': ('map',
                     '?Blt@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@'
                     '01IPAUDDBLTFX@@@Z'),
        'chk_orig': 0x799F40,
        'chk_ours': ('map', '?CheckResults@CVidMode@@QAEHH@Z'),
        'ire_iat': 0x8474C0,
        'ire_ours': ('map', '?IsRectEmpty@CRect@@QBEHXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pvm = blk_alloc(0x100)
    rdest = blk_alloc(0x10)
    narg = {k: blk_alloc(4) for k in ('ns', 'x', 'y')}
    sarr = blk_alloc(0x10)
    dsurf = blk_alloc(8)
    chitin = blk_alloc(0x400)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                # list order == exe stack order (start() pushes element 0
                # to [ESP+4]): pVidMode, nSurface, &rDest, x, y
                [('pVidMode', pvm, 4, 'ref'),
                 ('nSurface', narg['ns'], 4, 'val'),
                 ('rDest', rdest, 0x10, 'ref'),
                 ('x', narg['x'], 4, 'val'),
                 ('y', narg['y'], 4, 'val')])
    m.set_arg('nSurface', 0, p('<i', inp['ns']))
    m.set_arg('x', 0, p('<i', inp['x']))
    m.set_arg('y', 0, p('<i', inp['y']))
    m.set_arg('rDest', 0, p('<4i', *inp['rd']))
    m.uc.mem_write(sarr + 4 * inp['ns'],
                   p('<I', 0 if inp['dsnull'] else dsurf))

    # g_pChitin global -> chitin block; 3d flag BOOL at cVideo+offset
    # (exe literals 0x7EA/0x132; ours' LIVE PDB offsets)
    if side == 'orig':
        cv_off, b3d_off, ps_off = 0x7EA, 0x132, 0xA0
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cv_off = layout.our_offsets(pdb, 'CChitin')['cVideo'][0]
        b3d_off = layout.our_offsets(pdb, 'CVideo')['m_bIs3dAccelerated'][0]
        ps_off = layout.our_offsets(pdb, 'CVidMode')['pSurfaces'][0]
    m.uc.mem_write(pvm + ps_off, p('<I', sarr))
    m.uc.mem_write(chitin + cv_off + b3d_off, p('<I', inp['b3d']))
    m.uc.mem_write(addrs['gpc_' + side], p('<I', chitin))

    # USER32 IsRectEmpty(&rClip): exe is the IAT indirect stdcall
    # (pop 4); ours runs its REAL CRect::IsRectEmpty body (const, no
    # stack args) -- no stub, the empty verdict is computed per side.
    if side == 'orig':
        # inline_ok: the exe CALLS USER32.IsRectEmpty while ours inlines
        # its CRect::IsRectEmpty (compiler choice, same semantics) --
        # recorded on the exe side, excluded from the comparison
        # (c534c10 rule).
        m.add_stub({'name': 'USER32.IsRectEmpty', 'kind': 'iat',
                    'addr': addrs['ire_iat'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': inp['empty']}})
    # BltFogOWar3d: static/cdecl both sides (exe caller cleans, add
    # esp,0x10 at 0x5CB66B -> pop 0); &TILE_CODE static masked (own
    # image per side); void -> ret 0.
    m.add_stub({'name': 'CVisibilityMap::BltFogOWar3d', 'kind': 'code',
                'addr': addrs['fog_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0,
                'arg_masks': [None, None, None, 0],
                'default': {'ret': 0}})
    # RGB plumb: ApplyBrightnessContrast(color) rets the distinctive
    # 0x5AA5 which is then compared as ConvertToSurfaceRGB's color arg
    # on every surface-path set.
    m.add_stub({'name': 'CVidMode::ApplyBrightnessContrast', 'kind': 'code',
                'addr': addrs['abc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0x5AA5}})
    m.add_stub({'name': 'CVidMode::ConvertToSurfaceRGB', 'kind': 'code',
                'addr': addrs['rgb_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    # Blt: direct call both sides; `this` masked (exe chitin+0x7F2 vs
    # ours' own layout); rets scripts the lost-surface retry sets
    # (exhausts to 0 = DD_OK).
    blt = {'name': 'CVidBlitter::Blt', 'kind': 'code',
           'addr': addrs['blt_' + side], 'conv': 'thiscall',
           'nargs': 6, 'pop': 24,
           'arg_masks': [0] + [None] * 6,
           'default': {'ret': 0}}
    if inp['hr']:
        blt['rets'] = list(inp['hr'])
    m.add_stub(blt)
    # CheckResults(hr): the exe retries on the HRESULT in esi, not on
    # the return, so ret 0 is faithful here.
    m.add_stub({'name': 'CVidMode::CheckResults', 'kind': 'code',
                'addr': addrs['chk_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    return m


SETS = {
    # 3d accelerated: BltFogOWar3d(x, y, &rDest, &TILE_CODE), TRUE, no
    # surface-path calls at all
    'A-3d': dict(ns=1, x=100, y=100, rd=(0, 0, 640, 480), b3d=1,
                 dsnull=False, hr=[], empty=0),
    # plain blit: RGB plumb, clip stays (100,100,164,164), not empty,
    # one Blt DD_OK -> TRUE
    'B-happy': dict(ns=1, x=100, y=100, rd=(0, 0, 640, 480), b3d=0,
                    dsnull=False, hr=[], empty=0),
    # pSurfaces[nSurface] NULL -> FALSE, no IsRectEmpty/Blt
    'C-dsurf-null': dict(ns=2, x=100, y=100, rd=(0, 0, 640, 480), b3d=0,
                         dsnull=True, hr=[], empty=0),
    # x/y negative: left/top clamp up to rDest.left/top (0,0), rClip
    # (0,0,59,61) -> blit
    'D-clip-left-top': dict(ns=1, x=-5, y=-3, rd=(0, 0, 640, 480), b3d=0,
                            dsnull=False, hr=[], empty=0),
    # x/y past the dest: right/bottom clamp down to 640/480, rClip
    # (600,450,640,480) -> blit
    'E-clip-right-bottom': dict(ns=1, x=600, y=450, rd=(0, 0, 640, 480),
                                b3d=0, dsnull=False, hr=[], empty=0),
    # x=640: right clamps to 640 == left -> empty -> FALSE (pins
    # right-clamp is min; ours computes it via the REAL IsRectEmpty)
    'F-empty-right': dict(ns=1, x=640, y=100, rd=(0, 0, 640, 480), b3d=0,
                          dsnull=False, hr=[], empty=1),
    # x=-65: left clamps to 0, right to -1 -> empty -> FALSE (pins
    # left-clamp is max / right min from the other side)
    'G-empty-left': dict(ns=1, x=-65, y=100, rd=(0, 0, 640, 480), b3d=0,
                         dsnull=False, hr=[], empty=1),
    # Blt returns DDERR_WASSTILLDRAWING once: CheckResults, retry, DD_OK
    # -> TRUE (two Blts, two CheckResults)
    'H-wasd-retry': dict(ns=1, x=100, y=100, rd=(0, 0, 640, 480), b3d=0,
                         dsnull=False, hr=[0x887601C2], empty=0),
    # DDERR_SURFACELOST twice -> three Blts -> TRUE
    'I-lost2-retry': dict(ns=1, x=100, y=100, rd=(0, 0, 640, 480), b3d=0,
                          dsnull=False, hr=[0x8876021C, 0x8876021C],
                          empty=0),
}
