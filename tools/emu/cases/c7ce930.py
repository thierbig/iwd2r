"""Emulation case: CVidTile::BltDualTile8To32  (exe 0x7CE930).

Six sets drive the 32bpp dual-tile blit loop and have been EQUAL since
the first commit.  Set bt0 now drives the blend-table-miss fail arm on
both sides: exe 0x7cea09 reads m_pBlendTable==0, calls BuildBlendTable
0x7ACCB0 (stubbed ret 0) and returns FALSE at 0x7cea1d-41 with zero
Realizes; ours reads the same NULL at 0x86c27b and calls its builder
through the 0x416842 thunk.  An earlier note here claimed ours' builder
was inlined with no map symbol -- wrong: iwd2r.map has the out-of-line
static ?BuildBlendTable@CVidImage@@SAHXZ at 0x86d1e0.  Both builders
are stubbed ret 0 under one name, so bt0 returns FALSE on both sides
with one builder call, zero Realize, zero pixel writes; the return
flips 0x1 -> 0x0 against the six base sets.  The NULL-video-mode hops
stay exe-crash arms (0x7ce99c faults on [0+0x18]); ours NULL-guards
per field and draws black (0x470F10 precedent) -- not drivable, a
deliberate safer deviation.
"""
# Emu case: CVidTile::BltDualTile8To32 (exe 0x7CE930).
#
# 32bpp sibling of c7ce3d0.py (see that file for the full shape
# rationale; evidence 7CE930 0x7CE930-0x7CECEC): identical signature
# (thiscall, 9 stack args, ret 0x24), identical video-mode chain (exe
# inlines the getter off [g_pChitin 0x8cf6d8]+0x3C4 with the double
# deref [vm+4]; ours runs CChitin::GetCurrentVideoMode for real over
# planted pActiveEngine/CWarp::pVidMode/CVidMode flat offsets -- same
# 565 VALUES planted per side), identical local CVidPalette cDualPalette
# (ctor 0x7BEEA0 / dtor 0x7BEEE0 left unstubbed -- stack-local writes
# only), identical SetPalette x2 (dirty-high-word type push ->
# arg_masks byte lane) and Realize x2 (bpp arg = 0x20 here) stub lanes,
# identical blend-table preseed at 0x13000000 (0x20000, blend-table
# pointer static 0x9060F0 / ours ?m_pBlendTable@CVidImage@@2PAEA) and
# identical rgbTempPal 0x9064F8 / rgbDualTempPal 0x9060F4 seeds (watched
# via CASE['image']; Realize stubbed -> read-only).
#
# 32bpp loop deltas: nSurfaceJump = (lPitch >> 2) - width in DWORDS; ONE
# flat loop over width per row (no width-1 counter, no fast/tail split,
# so no w==1 seam); per pixel a FULL DWORD store, dest += 4; source row
# advance = width + nDataJump per row on BOTH sides (ours
# `pRowData += nWidth + nDataJump`, src/CVidImage.cpp:1140 region) --
# no one-pixel-short exe quirk here. h <= 0: both sides run the two
# Realizes, the local dtor, and return TRUE with zero rows drawn.
#
# Blend index math and table sizing are identical to the 24bpp sibling.
#
# Set bt0 drives the blend-table-miss arm both sides: exe 0x7cea09 reads
# m_pBlendTable==0 -> calls BuildBlendTable 0x7ACCB0 (stubbed ret 0) ->
# 0x7cea1d-41 runs the local dtor and returns FALSE with zero Realizes;
# ours reads the same NULL at 0x86c27b and calls its out-of-line
# ?BuildBlendTable@CVidImage@@SAHXZ through the 0x416842 thunk (same
# stub name, ret 0) -> `test eax,eax` fails -> same FALSE, zero
# Realizes.  Both builder BODIES are stubbed here; the builder itself
# is row 0x7ACCB0.  Not driven anywhere else in the family: every other
# set preseeds the table non-NULL.
#
# The NULL-video-mode hops are exe crash arms, not guarded ones: each
# "guard" only nulls the *inner* dat hop ([vm+4]); the field loads then
# deref [0+0x18] unmapped -- 0x7ce99c faults before any comparison.
# Ours NULL-guards per field and would draw black.  Same shape as the
# 0x470F10 GetTintColor note: not drivable as a fair set, ours strictly
# safer, nothing to copy.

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
    'bbt': 0x7ACCB0,      # CVidImage::BuildBlendTable (thiscall, pop 0)
}

OURS = {
    'setpal': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
    'realize': ('map',
                '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'gch': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'btcell': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
    'rgbT': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
    'rgbD': ('map', '?rgbDualTempPal@CVidImage@@2PAIA'),
    'bbt': ('map', '?BuildBlendTable@CVidImage@@SAHXZ'),
}

CASE = {
    'name': 'CVidTile::BltDualTile8To32',
    'short': 'CVidTile::BltDualTile8To32',
    'exe': 0x7CE930,
    'ours': ('map', '?BltDualTile8To32@CVidTile@@QAEHPAIHPAE1PAVCResTile@@EABVCSize@@HI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB0,        # pRes at +0xA0 (src/CVidImage.h:77), pack(2)
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',         # eax = 1 both lanes
    'vptr_norm': False,       # all stubbed callees touch no own-image data
    'image': [
        {'name': 'rgbTempPal', 'orig': 0x9064F8,
         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'), 'size': 0x400},
        {'name': 'rgbDualTempPal', 'orig': 0x9060F4,
         'ours': ('map', '?rgbDualTempPal@CVidImage@@2PAIA'), 'size': 0x400},
    ],
}

# Sets: w >= 1, h >= 0. pitch = ((4*w + 7) & ~3) + 8 keeps
# nSurfaceJump = (pitch>>2) - w >= 2 dwords.
SETS = {
    's2x2':   {'w': 2, 'h': 2, 'jump': 0, 'seed': 0x08, 'flags': 0x0},
    's9x4':   {'w': 9, 'h': 4, 'jump': 3, 'seed': 0xC1, 'flags': 0x1},
    's5x3':   {'w': 5, 'h': 3, 'jump': 7, 'seed': 0x40, 'flags': 0x0},
    's1x3':   {'w': 1, 'h': 3, 'jump': 4, 'seed': 0x77, 'flags': 0x80000000},
    's3x0':   {'w': 3, 'h': 0, 'jump': 0, 'seed': 0x00, 'flags': 0x0},
    's4x2':   {'w': 4, 'h': 2, 'jump': 1, 'seed': 0xFF, 'flags': 0x400000},
    'bt0':    {'w': 2, 'h': 2, 'jump': 0, 'seed': 0x08, 'flags': 0x0,
               'nobt': True},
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
        pres_off = 0xA0          # CVidTile::pRes
        paloff = 0x50            # CResTile::m_pPalette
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
    sbuf_sz = inp['h'] * (((4 * inp['w'] + 7) & ~3) + 8) + 0x20
    sbuf = blk_alloc(sbuf_sz)
    dtsz = max(0x40, (inp['h'] - 1) * (inp['w'] + inp['jump'])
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
    # int jump, uint flags).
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
    m.uc.mem_write(a['btcell'],
                   struct.pack('<I', 0 if inp.get('nobt') else BT_ADDR))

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
    pitch = ((4 * inp['w'] + 7) & ~3) + 8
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
    if inp.get('nobt'):
        # blend-table-miss arm (set bt0): both sides see the NULL
        # static, both builders stubbed to fail -> both return FALSE
        # with no Realize and no pixel writes.  Both builders are
        # parameter-less statics (ours ?...@@SAHXZ; the exe's ECX at
        # 0x7cea14 and ours at 0x86c28a are dead leftovers -- ours
        # holds a shift count) so cdecl keeps either side from
        # sampling ECX as a fake this pointer.
        stub('CVidImage::BuildBlendTable', 'bbt', 0, 0, ret=0,
             conv='cdecl')
    # CVidPalette ctor/dtor and (ours) CChitin::GetCurrentVideoMode run
    # for real -- trivial, stack/global plants only; blend-table static
    # preseeded non-NULL so BuildBlendTable never runs.

    return m
