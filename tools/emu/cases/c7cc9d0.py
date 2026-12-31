# Emu case: CVidMosaic::BltMos8To32 (exe 0x7CC9D0).
#
# Body shape (exe, listing-verified 0x7CC9D0-0x7CCB11 this session;
# CRect is L,T,R,B: [eax]=L [eax+4]=T [eax+8]=R [eax+0xC]=B):
# height = B-T (sub ecx,edx 0x7CC9E6 -> [ebp-0x4]; becomes the ROW
# counter edx, dec edx 0x7CCAEA), width = R-L (sub ebx,ecx 0x7CC9ED ->
# [ebp+0x14]; becomes the PIXEL counter ecx at the loop head
# 0x7CCA8B); width == 0 -> je 0x7CCB06 0x7CC9F3 returns TRUE
# early (both sides: evidence decompile line 31 / ours
# src/CVidMosaic.cpp:319 `if (width != 0)`). Palette chain: pRes =
# [esi+0xA4]; call CResMosaic::GetTilePalette 0x780530 (1 arg, pop 4);
# NULL TEST: eax == 0 -> ret 0x14 at 0x7CCA12 returning FALSE -- the exe
# HAS the 32-bit NULL guard (evidence decompile `if (iVar3 == 0)
# return 0`), same as ours (src/CVidMosaic.cpp:321). Then
# CVidPalette::SetPalette 0x7BF390 (pop 12, word-typed arg 3 pushed with
# VC6 dead high-word garbage -- stub args not compared) and
# CVidPalette::Realize 0x7BF150 (pop 20, bpp arg 0x20 = 32, flags
# |0x400000, this+0x28 m_paletteAffects, 0xFF). Tile data: ecx =
# [esi+0xB0] m_bDoubleSize, edx = nTile; call CResMosaic::GetTileData
# 0x7803A0 (2 args, pop 8). nSkip: sub ecx,eax 0x7CCA77 -> lPitch -
# width*4. Pixel loop (0x7CCA8E head): the exe reads tile indices a
# DWORD at a time and writes four pixels per dword (evidence note,
# 0x7CCA8E), ours reads one byte per pixel (src/CVidMosaic.cpp:336) --
# same pixels; per-pixel `dec ecx/je 0x7CCAE6` exits (0x7CCAA7/0x7CCABA/
# 0x7CCAD0), byte tail for width%4. Row tail: dec edx / jne 0x7CCA8A
# (0x7CCAEB) -- OUTER loop is a do-while with NO height pre-check.
# Epilogue eax = 1; ret 0x14 0x7CCB11. Row advance FORWARD: 4*width +
# nSkip == lPitch.
#
# Unlike the 24-bit sibling (0x7CC880), there is NO width==1 counter
# early-out here (the evidence note: "the same pixels for a width of at
# least one") -- width >= 1 is drivable.
#
# Dead seams NOT driven: height == 0 -- the exe's row loop is a
# do-while with no pre-check ("a zero height would run on", evidence
# note), walking 2^32 rows (fault); ours draws 0 rows and returns TRUE
# (src/CVidMosaic.cpp:334 `for (y = 0; y < height; y++)`). All sets use
# height >= 1. Width == 0 is agreed on both sides (early TRUE) but not
# driven (nothing to observe).
#
# Sets include a nullpal set: GetTilePalette's stub ret is forced to 0
# for that set, driving the NULL-guard path -- exe returns FALSE at
# 0x7CCA12, ours returns FALSE at src/CVidMosaic.cpp:322, neither lane
# calls SetPalette/Realize/GetTileData afterwards, no surface writes.
# Every other set keeps the stub ret non-NULL (the draw path).
#
# Stub lanes (thiscall, paired both sides; plain rets via default={'ret':.}):
# CResMosaic/CVidPalette machinery is out of scope; GetTilePalette's
# value is forwarded to SetPalette only; GetTileData returns a
# blk-allocated tile-data block seeded identically on both sides -- the
# exe reads ceil(width/4)*4 index bytes per row from it (dword reads),
# ours reads width -- both within the 0x100 seeded bytes. rgbTempPal is
# seeded with the same deterministic 256-entry palette on both lanes
# and guarded by a CASE['image'] byte-watch (Realize stubbed -> neither
# lane writes it). The exe pushes the literal 0x9064F8 while ours
# pushes its own-image address; the per-machine sents= normalization
# (Machine.__init__ kwarg) folds each side's own-image data address to
# the shared token 'sent:rgbTempPal'. this_size 0xB4 covers the exe's
# last-touched member (m_bDoubleSize dword at +0xB0; helper pRes at
# +0xA4 both sides -- CResHelper template base, src/CRes.h:68;
# src/CVidMosaic.h:24 `/* 00B0 */ BOOL m_bDoubleSize`).

EXE = {
    # exe callees (frozen, listing-verified this session)
    'gtp': 0x780530,      # CResMosaic::GetTilePalette (thiscall, ret 4)
    'gtd': 0x7803A0,      # CResMosaic::GetTileData (thiscall, ret 8)
    'setpal': 0x7BF390,   # CVidPalette::SetPalette (thiscall, ret 0xC)
    'realize': 0x7BF150,  # CVidPalette::Realize (thiscall, ret 0x14)
    'rgbTempPal': 0x9064F8,
}

OURS = {
    'gtp': ('map', '?GetTilePalette@CResMosaic@@QAEPAURGBQUAD@@I@Z'),
    'gtd': ('map', '?GetTileData@CResMosaic@@QAEPAEIH@Z'),
    'setpal': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
    'realize': ('map',
                '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    'rgbTempPal': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
}

CASE = {
    'name': 'CVidMosaic::BltMos8To32',
    'short': 'CVidMosaic::BltMos8To32',
    'exe': 0x7CC9D0,
    'ours': ('map', '?BltMos8To32@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB4,        # helper pRes at +0xA4 (CResHelper, pack(2)),
                              # m_bDoubleSize at +0xB0 (src/CVidMosaic.h:24)
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',         # eax = 1 (draw) / 0 (nullpal) both lanes
    'vptr_norm': False,       # no own-image pointer writes: pRes seeded
                              # pre-run, callees all stubbed
    'image': [
        {'name': 'rgbTempPal',
         'orig': 0x9064F8,
         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
         'size': 0x400},      # 256 RGBQUADs; Realize stubbed -> read-only
    ],
}

# All sets: height >= 1 (exe row loop is a do-while; height == 0 walks
# 2^32 rows -- see docstring seams). width >= 1 (no width==1 early-out
# in the 32-bit form). pitch >= 4*width + slack so every row stays
# in-buffer.
SETS = {
    's1x2':        {'w': 1, 'h': 2, 'pitch': 16, 'tile': 3, 'flags': 0},
    's2x2':        {'w': 2, 'h': 2, 'pitch': 16, 'tile': 0, 'flags': 0},
    's3x1':        {'w': 3, 'h': 1, 'pitch': 16, 'tile': 1, 'flags': 0},
    's5x4':        {'w': 5, 'h': 4, 'pitch': 24, 'tile': 2, 'flags': 0x10},
    's6x3':        {'w': 6, 'h': 3, 'pitch': 32, 'tile': 0x104, 'flags': 0},
    's9x2':        {'w': 9, 'h': 2, 'pitch': 44, 'tile': 7, 'flags': 0x1},
    'nullpal':     {'w': 2, 'h': 2, 'pitch': 16, 'tile': 0, 'flags': 0,
                    'nullpal': 1},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    src = EXE if side == 'orig' else OURS
    suffix = '_orig' if side == 'orig' else '_ours'
    a = {k: addrs[k + suffix] for k in src}

    this = blk_alloc(CASE['this_size'])
    pres = blk_alloc(0x40)        # fake CResMosaic (never dereferenced)
    palblk = blk_alloc(0x400)     # GetTilePalette retval: 256 RGBQUADs (idx*4)
    tdata = blk_alloc(0x100)      # GetTileData retval: palette indices
    sbuf = blk_alloc(0x400)       # surface span (rows advance FORWARD)
    surf_cell = blk_alloc(4)      # arg: pSurface (pointer cell, 'val')
    pitch_cell = blk_alloc(4)
    tile_cell = blk_alloc(4)
    rect = blk_alloc(16)          # const CRect& (L, T, R, B)
    flags_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('surface', surf_cell, 4, 'val'),
                 ('pitch', pitch_cell, 4, 'val'),
                 ('tile', tile_cell, 4, 'val'),
                 ('rect', rect, 16, 'ref'),
                 ('flags', flags_cell, 4, 'val')],
                sents={'rgbTempPal': a['rgbTempPal']})

    import struct

    # CVidMosaic helper pRes at this+0xA4 (exe 0x7CC8A7's sibling load /
    # ours same CResHelper template-base offset).
    m.uc.mem_write(this + 0xA4, struct.pack('<I', pres))
    m.uc.mem_write(surf_cell, struct.pack('<I', sbuf))
    m.uc.mem_write(pitch_cell, struct.pack('<i', inp['pitch']))
    m.uc.mem_write(tile_cell, struct.pack('<I', inp['tile']))
    m.uc.mem_write(rect, struct.pack('<iiii', 0, 0, inp['w'], inp['h']))
    m.uc.mem_write(flags_cell, struct.pack('<I', inp['flags']))
    # deterministic tile bytes -> palette indices (exe reads ceil(w/4)*4
    # bytes per row, ours w -- both within 0x100)
    m.uc.mem_write(tdata, bytes((i * 61 + 7) & 0xFF for i in range(0x100)))
    # seed BOTH lanes' rgbTempPal static with the same palette; Realize
    # is stubbed so neither lane writes it (guarded by CASE['image']).
    pal = b''.join(struct.pack('<I', 0xFF000000
                               | ((i * 13 + 5) & 0xFF) * 0x010101)
                   for i in range(256))
    m.uc.mem_write(a['rgbTempPal'], pal)
    m.uc.mem_write(sbuf, b'\0' * 0x400)

    def stub(name, key, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': a[key],
                'conv': 'thiscall', 'nargs': nargs, 'pop': pop}
        spec.update(kw)
        m.add_stub(spec)

    # non-NULL palette ret drives the draw path; the nullpal set forces
    # ret 0 -> both lanes take their NULL guard and return FALSE
    # (plain rets ride spec['default']['ret'] -- bare ret= is dead)
    gtp_ret = 0 if inp.get('nullpal') else palblk
    stub('CResMosaic::GetTilePalette', 'gtp', 1, 4,
         default={'ret': gtp_ret})
    stub('CResMosaic::GetTileData', 'gtd', 2, 8, default={'ret': tdata})
    stub('CVidPalette::SetPalette', 'setpal', 3, 12,
         # nType is declared `char` (G): exe 0x7cc8b3 (24bpp sibling)
         # does `mov cx, word ptr [0x85e848]` into a dirty ECX, so the
         # pushed dword's high word is dead garbage -- compare at
         # declared width
         arg_masks=[None, None, None, 0xFF])
    stub('CVidPalette::Realize', 'realize', 5, 20)

    return m
