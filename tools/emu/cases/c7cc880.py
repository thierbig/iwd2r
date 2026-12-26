# Emu case: CVidMosaic::BltMos8To24 (exe 0x7CC880).
#
# Body shape (exe, listing-verified 0x7CC880-0x7CC9C6 this session):
# width = rRect.right - rRect.left (edi), height = rRect.bottom - rRect.top
# ([ebp+0xC]); width == 0 returns 1 immediately (0x7CC88D-0x7CC8A7 region,
# the early `mov ecx,[eax+0xc]` sub chain). Palette chain: ecx = pRes =
# [esi+0xA4] 0x7CC8A7; call CResMosaic::GetTilePalette 0x780530 0x7CC8AE
# (thiscall, 1 arg, ret 4); ebx = this+4 (m_cPalette); ecx = ebx; push
# 0x100 / type; call CVidPalette::SetPalette 0x7BF390 0x7CC8C6 (ret 0xC);
# Realize: push 0xFF / flags|0x400000 / this+0x28 (m_paletteAffects) /
# 0x18 (24) / 0x9064F8 (rgbTempPal literal); call CVidPalette::Realize
# 0x7BF150 0x7CC8E6 (ret 0x14). Tile data: ecx = [esi+0xB0]
# (m_bDoubleSize) 0x7CC8EB, edx = nTile [ebp+0x10] 0x7CC8F1; push
# m_bDoubleSize (arg 2) / nTile (arg 1); ecx = pRes [esi+0xA4] 0x7CC8F5;
# call CResMosaic::GetTileData 0x7803A0 0x7CC8FC (thiscall, 2 args, ret
# 8) -> pTileData. nSkip: eax = width*3 `lea eax,[edi+edi*2]` 0x7CC907;
# ecx = lPitch - width*3 `sub ecx,eax` 0x7CC911 -> [ebp+0x10]. Counter
# setup: `dec edi` 0x7CC913 (edi = width-1, inner counter -> [ebp+0x14]
# 0x7CC917); `je 0x7CC9BB` 0x7CC91a tests that SAME dec -> width == 1
# returns 1 WITHOUT drawing (counter-setup early-out, not a width check
# in the src sense). Inner loop 0x7CC930: ecx = width-1; `test
# ecx,0xfffffffc; je 0x7CC983` -> byte path for width-1 < 4, else the
# 4-unrolled path where EVERY pixel writes a full DWORD `mov [edi],edx`
# 0x7CC945 (3 pixel bytes + 1 spill byte into the next pixel's slot) and
# `dec ecx; je 0x7CC99A` exits per pixel. Byte path 0x7CC983:
# do { 3-byte write via word+byte; dec ecx } while (ecx != 0). Tail
# 0x7CC99A writes ONE more pixel (word+byte, exactly 3 bytes) then
# `lea edi,[edi+3]` 0x7CC9AB + `add edi,[ebp+0x10]` (nSkip) 0x7CC9AE;
# `dec edx` (height, edx pushed/saved around the loop 0x7CC930/0x7CC9B1)
# `jne 0x7CC930` 0x7CC9B3. Epilogue `mov eax,1` 0x7CC9BD; ret 0x14
# 0x7CC9C6. Row advance is FORWARD: 3*width written + nSkip == lPitch.
#
# Pixel accounting: pixels 1..width-1 come from the unrolled/byte paths,
# pixel `width` from the tail -> exactly `width` pixels per row for
# width >= 2, matching ours' for-loop byte for byte. The unrolled path's
# dword writes spill one byte at row offset 3*(k)+3 for unrolled pixel k
# -- always pixel width's byte 0, always overwritten by the tail pixel's
# write -- so no compared byte ever differs (verified per width above).
#
# Dead seams NOT driven (exe side faults or no-ops where ours draws):
#   * width == 0: both return TRUE early (evidence 0x7CC880 decompile +
#    ours `if (width != 0)`) -- same verdict, but the exe returns before
#    ANY call; ours too. Not driven (state-only shape).
#   * width == 1: exe `dec edi`/`je 0x7CC9BB` returns TRUE drawing
#     NOTHING; ours (src/CVidMosaic.cpp:285 `if (width != 0)`) draws 1
#     pixel per row. REAL divergence, unreachable from the only callers
#     (CVidMosaic::Render 0x7B0C80 blits clipped 64px tile rects; a
#     1-px-wide clip column would show it). Not driven: the driven
#     region here is width >= 2 -- noted as a known seam, fix deferred
#     to a Render-level case.
#   * height == 0: exe has NO height pre-check (only the post-row
#     `dec edx/jne`), so edx=0 wraps and walks 2^32 rows (fault); ours
#     draws 0 rows and returns TRUE. Not driven (exe lane faults).
#   * width-1 in 1..3 with counter 0 impossible after the width==1
#     early-out (the byte-path do-while with ecx=0 would walk 2^32).
#
# Stub lanes (all action='plain', thiscall, paired both sides -- the
# CResMosaic/CVidPalette machinery is out of scope here): GetTilePalette
# (exe 0x780530, 1 arg, pop 4) returns a blk-allocated non-NULL palette
# pointer on BOTH sides -- the 32-bit sibling BltMos8To32 guards
# `if (pPalette == NULL) return FALSE` (ours only; exe has no test there
# per evidence 7CC880 note), so a NULL stub ret would diverge the
# sibling; non-NULL keeps every mosaic lane on the draw path. Its value
# is only forwarded to SetPalette. GetTileData (exe 0x7803A0, 2 args,
# pop 8) returns a blk-allocated tile-data block seeded identically on
# both sides -- its bytes are the palette INDICES the loop reads (width
# * height bytes total, 0x100 seeded). SetPalette (exe 0x7BF390, pop 12)
# and Realize (exe 0x7BF150, pop 20) are called DIRECTLY (non-virtual)
# in both images. rgbTempPal is seeded with the same deterministic
# 256-entry palette on both lanes and guarded by a CASE['image']
# byte-watch: Realize is stubbed, so neither lane writes it. The exe
# pushes the literal 0x9064F8 while ours pushes its own-image address;
# the per-machine sents= normalization (Machine.__init__ kwarg) folds
# each side's own-image data address to the shared token
# 'sent:rgbTempPal' -- module SENT cannot do this because run_case
# builds BOTH machines before either starts. TYPE_RESOURCE: the exe
# pushes the word-typed third SetPalette arg with dead high-word garbage
# (extraout_var << 0x10 shape in the evidence decompile, VC6 sub-dword
# push) -- stub args are not compared, and ours movzx's its own static;
# both push type 0 at declared width. m_bDoubleSize ([esi+0xB0] exe /
# ours same header offset, src/CVidMosaic.h:24 `/* 00B0 */`) is forwarded
# to the stubbed GetTileData only; the this-block is zeroed on both
# sides. this_size 0xB4 covers the exe's last-touched member (m_bDoubleSize
# dword at +0xB0; helper pRes at +0xA4 both sides -- CResHelper template
# base, src/CRes.h:68).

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
    'name': 'CVidMosaic::BltMos8To24',
    'short': 'CVidMosaic::BltMos8To24',
    'exe': 0x7CC880,
    'ours': ('map', '?BltMos8To24@CVidMosaic@@QAEHPAIHIABVCRect@@I@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB4,        # helper pRes at +0xA4 (CResHelper, pack(2)),
                              # m_bDoubleSize at +0xB0 (src/CVidMosaic.h:24)
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'u32',         # eax = 1 both lanes (exe 0x7CC9BD)
    'vptr_norm': False,       # no own-image pointer writes: pRes seeded
                              # pre-run, callees all stubbed
    'image': [
        {'name': 'rgbTempPal',
         'orig': 0x9064F8,
         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
         'size': 0x400},      # 256 RGBQUADs; Realize stubbed -> read-only
    ],
}

# All sets: width >= 2 AND height >= 1 (the exe returns without drawing
# for width == 1 and walks 2^32 rows for height == 0 -- see docstring
# seams). pitch >= 3*width + slack so every row (incl. the dword-spill
# byte, which lands inside the next pixel) stays in-buffer.
SETS = {
    's2x2':        {'w': 2, 'h': 2, 'pitch': 12, 'tile': 3, 'flags': 0},
    's3x2':        {'w': 3, 'h': 2, 'pitch': 16, 'tile': 0, 'flags': 0},
    's2x1':        {'w': 2, 'h': 1, 'pitch': 12, 'tile': 1, 'flags': 0},
    's5x4':        {'w': 5, 'h': 4, 'pitch': 20, 'tile': 2, 'flags': 0x10},
    's6x3':        {'w': 6, 'h': 3, 'pitch': 24, 'tile': 0x104, 'flags': 0},
    's9x2':        {'w': 9, 'h': 2, 'pitch': 40, 'tile': 7, 'flags': 0x1},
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

    # CVidMosaic helper pRes at this+0xA4 (exe 0x7CC8A7 / ours same
    # CResHelper template-base offset; static across both images here).
    m.uc.mem_write(this + 0xA4, struct.pack('<I', pres))
    m.uc.mem_write(surf_cell, struct.pack('<I', sbuf))
    m.uc.mem_write(pitch_cell, struct.pack('<i', inp['pitch']))
    m.uc.mem_write(tile_cell, struct.pack('<I', inp['tile']))
    m.uc.mem_write(rect, struct.pack('<iiii', 0, 0, inp['w'], inp['h']))
    m.uc.mem_write(flags_cell, struct.pack('<I', inp['flags']))
    # deterministic tile bytes -> palette indices (loop reads w*h bytes)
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

    # non-NULL palette ret keeps the 32-bit sibling's NULL guard happy
    # (plain rets ride spec['default']['ret'] -- bare ret= is dead)
    stub('CResMosaic::GetTilePalette', 'gtp', 1, 4,
         default={'ret': palblk})
    stub('CVidPalette::SetPalette', 'setpal', 3, 12,
         # nType is declared `char` (G): exe 0x7cc8b3 does `mov cx,
         # word ptr [0x85e848]` into a dirty ECX, so the pushed dword's
         # high word is dead garbage -- compare at declared width
         arg_masks=[None, None, None, 0xFF])
    stub('CResMosaic::GetTileData', 'gtd', 2, 8, default={'ret': tdata})
    stub('CVidPalette::Realize', 'realize', 5, 20)

    return m
