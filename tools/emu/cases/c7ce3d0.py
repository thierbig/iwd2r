# Emu case: CVidTile::BltDualTile8To24 (exe 0x7CE3D0).
#
# Body shape (exe, listing-verified 0x7CE3D0-0x7CE82B this session; see
# /tmp/t174/7ce3d0head.txt + 7ce3d0loop.txt): thiscall, 9 stack args,
# ret 0x24. Head: ecx = [0x8cf6d8] (g_pChitin); eax = [ecx+0x3C4]
# (video-mode pointer, EXE INLINES the getter -- no call); then SIX
# per-field reads, each NULL-guarded (`cmp eax,ebp; je null`) with a
# DOUBLE deref `mov ecx,[eax+4]; mov reg,[ecx+off]`: RGB masks dwords at
# dat+0x18/0x1C/0x20, shift bytes at dat+0xAA/0xAE/0xB2. Local
# CVidPalette cDualPalette: ctor 0x7BEEA0 at 0x7ce40f (receiver
# [esp+0x34]), dtor 0x7BEEE0 at 0x7ce801/0x7ce82x (receiver [esp+0x30])
# -- left UNSTUBBED: trivial bodies touching only the stack local, whose
# writes machine.py drops ('stack' keep-class), so an exe-call/ours-
# inline asymmetry records nothing. Blend table: `mov ebp,[0x9060f0]`;
# if NULL it would call BuildBlendTable 0x7ACCB0 -- preseed the static
# non-NULL on both sides so the builder never runs. SetPalette #1
# 0x7CE50A m_cPalette(this+4).SetPalette([pRes+0x50], 0x100, type) with
# the dirty-high-word `mov cx, word ptr [0x85e848]` push; pRes =
# [this+0xA0]; SetPalette #2 0x7CE528 cDualPalette.SetPalette(
# [pResDualTile+0x50], ...) (receiver [esp+0x48], stack local -- _norm
# folds ANY stack address to the shared token 'STACK*', so the per-frame
# offset differences between images normalize away). Realize #1 0x7CE54D
# m_cPalette.Realize(rgbTempPal literal 0x9064F8, 0x18, flags|0x400000,
# this+0x28, 0xFF); Realize #2 0x7CE564 cDualPalette.Realize(
# rgbDualTempPal literal 0x9060F4, ...). The rgbDualTempPal static sits
# 4 bytes after the blend-table pointer cell (0x9060F0) -- no overlap.
# nDitherSeed >>= 3 (phase). nSurfaceJump = lPitch - 3*width (no
# round-up). Height at [esp+0x18]: `jle 0x7ce801` AFTER the Realizes ->
# dtor + return 1 with zero rows drawn (ours: for-loop draws 0 rows,
# same ret TRUE -- driven as set s3x0). Fast loop 0x7CE602-0x7CE6DE:
# counter is width-1 (`dec ecx` 0x7CE59B, `jle 0x7CE6F0` for width<=1);
# per pixel two index bytes -- pData[ecx] read as [delta+ecx] (delta =
# pData - pDualData, computed 0x7CE5DD) and pDualData[ecx] read as
# [ecx]; rgbTempPal[0x9064F8][primary] + rgbDualTempPal[0x9060F4][dual]
# loaded; blend index = (((p1&R)>>Rs)<<6 + ((p2&R)>>Rs))<<5 + phase
# (max (31<<6|31)<<5+31 = 64511 with 565 masks -> 0x20000 table is
# generous); THREE channel lookups into [0x9060f0] table OR'd -> ONE
# dword store `mov [eax-3],ebp` 0x7CE6CB with dest += 3 (overlapping
# dword, last byte spills into the next pixel, overwritten by it -- ours
# stores the same dword shape, src/CVidImage.cpp:1068). Row-base cursor
# += width-1 at 0x7CE5E3 sits AFTER the `jle` -- SKIPPED for width<=1 --
# and += nDataJump at 0x7CE7F0 is on the common tail path, so width==1
# advances exactly nDataJump per row, matching ours
# `(nWidth-1)+nDataJump` (0 for w=1). Tail 0x7CE6F0-0x7CE7DA: one pixel,
# word + third byte (exactly 3 bytes); dest row advance
# lea eax,[ecx+edx+3] (tail dest + nSurfaceJump). Width==0: both sides
# read/tail index 0, draw 3 bytes at row start... NOT driven (w>=1
# only): ours advances -1+jump vs exe jump per row -- unreachable seam
# (Render passes clipped tile widths >= 1; a 0-width blit writes
# nothing visible). Ours reads pVideoMode FLAT members
# (m_dwRBitMask etc.) off `g_pChitin->GetCurrentVideoMode()` -- ours is
# an out-of-line call (CChitin.cpp:2448, reads `pActiveEngine`
# [chitin+0x3C4] -> CWarp::pVidMode), left UNSTUBBED and run for real
# against per-side plants: exe gets [g_pChitin 0x8cf6d8]=chitin,
# [chitin+0x3C4]=vm, [vm+4]=dat, masks/shifts in dat (bytes for
# shifts); ours gets [g_pChitin]=chitin, [chitin+pActiveEngine]=warp,
# [warp+pVidMode]=vm, masks/shifts as dwords at our CVidMode offsets --
# same 565 VALUES (R 0xF800/11, G 0x07E0/5, B 0x001F/0) planted at each
# side's own locations. Blend table lives OUTSIDE the token regions at
# 0x13000000 (BLK_SZ is only 0x10000; the table needs 0x20000) --
# mem_map'd per machine, seeded identically, read-only (reads are never
# recorded). Both palettes are seeded identically per side and watched
# via CASE['image']; Realize is stubbed so neither lane writes them.
# m_pBlendTable/rgbTempPal/rgbDualTempPal statics: exe cells 0x9060F0 /
# 0x9064F8 / 0x9060F4, ours by map (?m_pBlendTable@CVidImage@@2PAEA,
# ?rgbTempPal@CVidImage@@2PAIA, ?rgbDualTempPal@CVidImage@@2PAIA).
# Stub lanes: SetPalette (exe 0x7BF390 pop 12, arg_masks byte for the
# dirty-high-word type push) + Realize (exe 0x7BF150 pop 20), both
# called DIRECTLY in both images; sents= folds each side's own-image
# palette addresses to 'sent:rgbTempPal'/'sent:rgbDualTempPal' for the
# Realize call records. No GetTilePalette/GetTileData here (dual-tile
# path reads pRes->m_pPalette / pResDualTile->m_pPalette at +0x50
# directly, src/CResTile.h:21 -- planted per side at layout offsets).

from pathlib import Path

BT_ADDR = 0x13000000      # blend table scratch (outside all token regions)
BT_SIZE = 0x20000

EXE = {
    'setpal': 0x7BF390,   # CVidPalette::SetPalette (thiscall, ret 0xC)
    'realize': 0x7BF150,  # CVidPalette::Realize (thiscall, ret 0x14)
    'gch': 0x8CF6D8,      # g_pChitin global cell
    'btcell': 0x9060F0,   # CVidImage::m_pBlendTable static cell
    'rgbT': 0x9064F8,     # rgbTempPal static
    'rgbD': 0x9060F4,     # rgbDualTempPal static
}

OURS = {
    'setpal': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
    'realize': ('map',
                '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'gch': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'btcell': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
    'rgbT': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
    'rgbD': ('map', '?rgbDualTempPal@CVidImage@@2PAIA'),
}

CASE = {
    'name': 'CVidTile::BltDualTile8To24',
    'short': 'CVidTile::BltDualTile8To24',
    'exe': 0x7CE3D0,
    'ours': ('map', '?BltDualTile8To24@CVidTile@@QAEHPAIHPAE1PAVCResTile@@EABVCSize@@HI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB0,        # pRes at +0xA0 (src/CVidImage.h:77), pack(2)
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',         # eax = 1 both lanes (exe 0x7CE80B region)
    'vptr_norm': False,       # all stubbed callees touch no own-image data
    'image': [
        {'name': 'rgbTempPal', 'orig': 0x9064F8,
         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'), 'size': 0x400},
        {'name': 'rgbDualTempPal', 'orig': 0x9060F4,
         'ours': ('map', '?rgbDualTempPal@CVidImage@@2PAIA'), 'size': 0x400},
    ],
}

# Sets: w >= 1 (w==1 takes the tail-only path -- row advance parity
# verified in the listing), h >= 0 (h==0 returns TRUE after both
# Realizes, dtor still runs -- driven). jump exercises the per-row
# source drift; pitch = ((3*w + 7) & ~3) + 8 keeps nSurfaceJump >= 8.
SETS = {
    's2x2':   {'w': 2, 'h': 2, 'jump': 0, 'seed': 0x08, 'flags': 0x0},
    's9x4':   {'w': 9, 'h': 4, 'jump': 3, 'seed': 0xC1, 'flags': 0x1},
    's5x3':   {'w': 5, 'h': 3, 'jump': 7, 'seed': 0x40, 'flags': 0x0},
    's1x3':   {'w': 1, 'h': 3, 'jump': 4, 'seed': 0x77, 'flags': 0x80000000},
    's3x0':   {'w': 3, 'h': 0, 'jump': 0, 'seed': 0x00, 'flags': 0x0},
    's4x2':   {'w': 4, 'h': 2, 'jump': 1, 'seed': 0xFF, 'flags': 0x400000},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    import struct

    # --- per-side video-mode chain offsets ---------------------------
    if side == 'orig':
        # exe inlines the getter: [gch+0x3C4] -> vm, [vm+4] -> dat;
        # masks are dwords at dat+0x18/1C/20, shift BYTES at +0xAA/AE/B2
        pres_off = 0xA0          # CVidTile::pRes (exe 0x7CE4E6)
        paloff = 0x50            # CResTile::m_pPalette (exe 0x7CE4EA)
        vm_masks = (0xF800, 0x07E0, 0x001F)
        vm_shifts = (11, 5, 0)
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
        ch = layout.our_offsets(pdb, 'CChitin')
        wp = layout.our_offsets(pdb, 'CWarp')
        md = layout.our_offsets(pdb, 'CVidMode')
        ti = layout.our_offsets(pdb, 'CVidTile')
        rt = layout.our_offsets(pdb, 'CResTile')
        pae_off = ch['pActiveEngine'][0]        # static_assert 0x3C4
        wpv = wp.get('pVidMode') or wp.get('m_pVidMode')
        pres_off = ti['pRes'][0]
        paloff = rt['m_pPalette'][0]
        vm_masks = (0xF800, 0x07E0, 0x001F)
        vm_shifts = (11, 5, 0)

    # --- blocks (SAME allocation order on both sides -> same tokens) -
    this = blk_alloc(CASE['this_size'])
    sbuf_sz = inp['h'] * (((3 * inp['w'] + 7) & ~3) + 8) + 0x20
    sbuf = blk_alloc(sbuf_sz)
    dtsz = max(0x40, (inp['h'] - 1) * ((inp['w'] - 1) + inp['jump'])
               + inp['w'] + 0x20)
    pdata = blk_alloc(dtsz)
    ddata = blk_alloc(dtsz)
    pres = blk_alloc(0x60)       # fake CResTile (only +paloff dereferenced)
    resdual = blk_alloc(0x60)
    palblk = blk_alloc(0x400)    # the RGBQUAD arrays the SetPal args point at
    warp = blk_alloc(0x40)       # ours-only CWarp hop (allocated both sides)
    vm = blk_alloc(0x100)
    dat = blk_alloc(0x100)       # exe-only inner mode-data block
    gch = blk_alloc(0x400)       # chitin block (needs +0x3C8)
    bsize = blk_alloc(8)         # const CSize& (cx, cy)

    cells = {}
    for nm in ('surface', 'pitch', 'data', 'dualdata', 'resdual', 'seed',
               'jump', 'flags'):
        cells[nm] = blk_alloc(4)

    # ABI order per the mangled name (same string in our build map):
    # (uint* surface, int pitch, uchar* data, uint* dualdata [back-ref
    # PAI], CResTile* resdual, uchar seed, const CSize& blitsize,
    # int jump, uint flags) -- exe reads [esp+0x70] = 7th stack slot and
    # derefs the CSize& there (0x7CE3E8/0x7CE3EF).
    pre = ('surface', 'pitch', 'data', 'dualdata', 'resdual', 'seed')
    post = ('jump', 'flags')
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(nm, cells[nm], 4, 'val') for nm in pre]
                + [('blitsize', bsize, 8, 'ref')]
                + [(nm, cells[nm], 4, 'val') for nm in post],
                sents={'rgbTempPal': a['rgbT'], 'rgbDualTempPal': a['rgbD']})

    # --- blend table: scratch region, seeded identically, read-only --
    m.uc.mem_map(BT_ADDR, BT_SIZE)
    m.uc.mem_write(BT_ADDR, bytes((i * 7 + 3) & 0xFF for i in range(BT_SIZE)))
    m.uc.mem_write(a['btcell'], struct.pack('<I', BT_ADDR))

    # --- palettes (identical per side; Realize stubbed -> read-only) -
    palt = b''.join(struct.pack('<I', 0xFF000000
                                | (((i * 13 + 5) & 0xFF) << 16)
                                | (((i * 7 + 1) & 0xFF) << 8)
                                | ((i * 29 + 11) & 0xFF))
                    for i in range(256))
    pald = b''.join(struct.pack('<I', 0xFF000000
                                | (((i * 11 + 3) & 0xFF) << 16)
                                | (((i * 17 + 7) & 0xFF) << 8)
                                | ((i * 5 + 1) & 0xFF))
                    for i in range(256))
    m.uc.mem_write(a['rgbT'], palt)
    m.uc.mem_write(a['rgbD'], pald)

    # --- structure plants --------------------------------------------
    pitch = ((3 * inp['w'] + 7) & ~3) + 8
    m.uc.mem_write(this + pres_off, struct.pack('<I', pres))
    m.uc.mem_write(pres + paloff, struct.pack('<I', palblk))
    m.uc.mem_write(resdual + paloff, struct.pack('<I', palblk))
    m.uc.mem_write(cells['surface'], struct.pack('<I', sbuf))
    m.uc.mem_write(cells['pitch'], struct.pack('<i', pitch))
    m.uc.mem_write(cells['data'], struct.pack('<I', pdata))
    m.uc.mem_write(cells['dualdata'], struct.pack('<I', ddata))
    m.uc.mem_write(cells['resdual'], struct.pack('<I', resdual))
    m.uc.mem_write(cells['seed'], struct.pack('<I', inp['seed']))
    m.uc.mem_write(cells['jump'], struct.pack('<i', inp['jump']))
    m.uc.mem_write(cells['flags'], struct.pack('<I', inp['flags']))
    m.uc.mem_write(bsize, struct.pack('<ii', inp['w'], inp['h']))
    m.uc.mem_write(sbuf, b'\0' * sbuf_sz)
    m.uc.mem_write(pdata, bytes((i * 53 + 29) & 0xFF for i in range(dtsz)))
    m.uc.mem_write(ddata, bytes((i * 37 + 11) & 0xFF for i in range(dtsz)))
    m.uc.mem_write(pres, b'\0' * 0x60)
    m.uc.mem_write(resdual, b'\0' * 0x60)

    # --- video-mode chain (same VALUES at each side's own locations) -
    m.uc.mem_write(a['gch'], struct.pack('<I', gch))
    if side == 'orig':
        m.uc.mem_write(gch + 0x3C4, struct.pack('<I', vm))
        m.uc.mem_write(vm + 4, struct.pack('<I', dat))
        for off, v in ((0x18, vm_masks[0]), (0x1C, vm_masks[1]),
                       (0x20, vm_masks[2])):
            m.uc.mem_write(dat + off, struct.pack('<I', v))
        for off, v in ((0xAA, vm_shifts[0]), (0xAE, vm_shifts[1]),
                       (0xB2, vm_shifts[2])):
            m.uc.mem_write(dat + off, struct.pack('<B', v))
    else:
        m.uc.mem_write(gch + pae_off, struct.pack('<I', warp))
        m.uc.mem_write(warp + wpv[0], struct.pack('<I', vm))
        for nm, v in (('m_dwRBitMask', vm_masks[0]),
                      ('m_dwGBitMask', vm_masks[1]),
                      ('m_dwBBitMask', vm_masks[2]),
                      ('m_dwRBitShift', vm_shifts[0]),
                      ('m_dwGBitShift', vm_shifts[1]),
                      ('m_dwBBitShift', vm_shifts[2])):
            m.uc.mem_write(vm + md[nm][0], struct.pack('<I', v))

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    stub('CVidPalette::SetPalette', 'setpal', 3, 12,
         # nType declared `char`: exe pushes `mov cx, word ptr
         # [0x85e848]` with a dirty high word -- compare at width 1
         arg_masks=[None, None, None, 0xFF])
    stub('CVidPalette::Realize', 'realize', 5, 20)
    # CVidPalette ctor/dtor and (ours) CChitin::GetCurrentVideoMode run
    # for real -- trivial, stack/global plants only; blend-table static
    # preseeded non-NULL so BuildBlendTable never runs.

    return m
