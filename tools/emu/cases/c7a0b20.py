"""CVidFont::LoadToTexture -- 0x7A0B20 (exe) vs ours.

exe 0x7A0B20 (281 instrs, ret 4): loads the font BAM into up to 8 256x256
RGBA textures.

  early:  if (!m_posRegistryList) ret 2; registry count 0: ret 2; node =
          list head, NULL: ret 2; scan the 12 registry flag bytes (all
          set: ret 2), the first clear one is taken and set;
          if (!bDemanded) Demand() ON this->pRes(+0xA8) (ret tested, not
          stored); GetFontHeight/GetBaseLineHeight;
  setup:  nSeq = node->GetNumberSequences(); widths = new int[nSeq];
          coords = new POINT[nSeq]; if (m_bPaletteChanged(+0xCC)) fill
          rgbTempPal 1..255 white (entry 0 = 0) else
          SetPalette(pal,256,0)+Realize(static,32,0,0,255);
          pData = new int[0x40000]; SetRect; zero pData
  loop:   texture id = 0x315 + slot*8 + n (0x7a0cf9), zero pData; while
          glyph < nSeq: SequenceSet(glyph) (fail: cleanup, ret 2);
          FrameSet(0); size = GetCurrentFrameSize(&size, 1); w[glyph] = cx;
          if (x + cx > 256) { x = 0; y += h; if (y >= cy) { firstGlyph[n] =
          --glyph (the glyph is redone in the next texture); break; } }
          coords[glyph] = (x, y - baseLine); if (m_pFrame NULL) GetFrame(1),
          FALSE: no blit; Blt8To32(pData, pitch, (x, y - nCenterY), rClip, 0,
          {0,0}, 0); m_pFrame = NULL; x += cx; glyph++.  Then
          CreateTexture(this+8, pData, &node->texSize); next texture while
          n < 8 (head check: glyph >= nSeq leaves the loop); success:
          node->bLoaded (+8) = 1, restore m_bDoubleSize(+0xD6), ret 1.
  fail:   clears byte_8FB974[n], frees widths/coords/pData, ret 2;
          Release() iff !bDemanded.

ours: src/CVidFont.cpp CVidFont::LoadToTexture (address comment 0x7A0B20,
matches the row).  Same structure; deltas absorbed in the case:

  * pitch: exe = dword[0x85E838]<<8 (= 4<<8 = 1024); ours =
    texSize.cx * CVidTile::BYTES_PER_TEXEL (= 256*4 = 1024).  Equal value,
    different mechanism -- both feed the compared Blt8To32 pitch arg, so the
    stub args prove equality; the mechanism delta is NOT observable here
    (CreateTexture is hardcoded 256x256 on both sides).
  * ours zeroes the coords array with an explicit loop; exe leaves it to
    the C runtime -- coords is preseeded zero-content so both converge.
  * ours memsets pData via the CRT import _memset (VCRUNTIME140.dll IAT);
    exe VC6 inlines rep stos -- inline_ok stub, pData preseeded zero anyway.
  * delete shapes: exe routes all frees through one thunk (0x7FC984); ours
    splits unsized array delete (??_V) and sized scalar delete (??3) --
    both inline_ok under one name.
  * ours-only __security_check_cookie and /sdl ___report_rangecheckfailure
    guards never fire (allocs succeed, n < 12) -- inline_ok/tripwire.
  * UTIL_ASSERT for a NULL staging buffer (exe 0x7a0cc3, UtilAssert line
    521) never fires on either side (free tripwire, unstubbed); the NULL
    result of the coords allocation (0x7a0c21) is out-of-memory only.
  * GetFrame (vtable slot 0x18) is only asked when m_pFrame is NULL
    (0x7a0da5): without 'getframe' the planted frame short-circuits it.
    'getframe' 0 = no blit at all (s14), 1 = blit per glyph, the exe's
    m_pFrame = NULL store (0x7a0dff) makes every glyph ask (s15).
  * image lane, compared byte-wise after the run: the 12 flag bytes
    (input nflags) and rgbTempPal (prefilled 0xA5 both sides; 'palchg' 1 =
    the m_bPaletteChanged fill arm, every entry compared -- the FIX:
    exe 0x7a0c45 keeps entry 0 black, ours filled it white).
  * not tested: SetPalette/Realize are stubs (args only; 0x7BF390/0x7BF150
    have their own cases); the exe masks the GetNumberSequences result
    with 0xFF (0x7a0beb) where the callee already returns a BYTE
    (0x7adf9f), so no set can drive the mask against ours' SHORT.
  * compared pairs: CResCell::Demand (THE flip: ret block vs ret 0 in s4) /
    Release / CVidFont::GetFontHeight / GetBaseLineHeight /
    CVidCell::GetNumberSequences (at most 255: it is a BYTE) / SequenceSet
    (THE flip: rets [1,0] in s2/s3, a later call via sfail_at in s17) /
    FrameSet / GetCurrentFrameSize (writes the CSize at slot 0 -- exe sret
    vs ours CSize& is the same pointer arg) / CVidFont::CreateTexture /
    CVidPalette::SetPalette / CVidPalette::Realize
    (arg 1 masked: exe rgbTempPal 0x9064F8 vs ours' own palette static) /
    CVidCell::Blt8To32 (7 args incl. pitch 1024 both sides).
  * preseeded heap lanes (identical per-side order -> equal tokens): the
    Demand return block (widths source), the POSITION block {0,0,node} at
    m_posRegistryList(+0x4F4), the CVidFontRegistryEntry node (texSize
    256/256 at +0x38/+0x3C), a palette block at node->pRes(+0x6A), the
    FRAMEENTRY at m_pFrame(+0xD0) with nCenterY=3 at +6.
  * byte_8FB974 flag array and the REGISTRY count live in the image lane on
    both sides (exe 0x8FB974/0x8FB98C, ours' own statics) -> write-seq
    demotion to EQUAL(state) expected on sets that touch the flags.
"""

import struct

# fake vtable slot target: CVidCell::GetFrame vcall (exe 0x7a0db4).
# Well above the stub page's low 0x200: an iat stub's magic address is
# STUB_PAGE + 0x10 * (1 + stubs so far), and a magic equal to this address
# replaced the GetFrame spec in the stub dict (SetRect's nargs/pop then ran
# on the GetFrame call -> write through address 1 -> WRITE_UNMAPPED)
STUB_GETFRAME = 0x61000000 + 0x800

CASE = {
    'name': 'CVidFont::LoadToTexture',
    'short': 'VidFont::LoadToTexture',
    'exe': 0x7A0B20,
    'ours': ('map', '?LoadToTexture@CVidFont@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    # image-globals lane: the 12 slot flags and the palette the fill arm
    # writes are re-read after the run and compared byte-wise per side
    'image': [
        {'name': 'CVidFont::byte_8FB974', 'orig': 0x8FB974, 'size': 12,
         'ours': ('map', '?byte_8FB974@CVidFont@@2PAEA')},
        {'name': 'CVidImage::rgbTempPal', 'orig': 0x9064F8, 'size': 0x400,
         'ours': ('map', '?rgbTempPal@CVidImage@@2PAIA')},
    ],
    'extra': {
        'byte_flags_ours': ('map', '?byte_8FB974@CVidFont@@2PAEA'),
        'rgbpal_ours': ('map', '?rgbTempPal@CVidImage@@2PAIA'),
        'registry_ours': ('map', '?REGISTRY@CVidFont@@2V?$CTypedPtrList@VCPtrList@@PAVCVidFontRegistryEntry@@@@A'),
        'memset_ours': ('map', '_memset'),
        'delarr_ours': ('map', '??_V@YAXPAX@Z'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
        'opnew_ours': ('map', '??_U@YAPAXI@Z'),
        'demand_ours': ('map', '?Demand@CResCell@@QAEPAXXZ'),
        'release_ours': ('map', '?Release@CResCell@@QAEHXZ'),
        'gfonth_ours': ('map', '?GetFontHeight@CVidFont@@QAEFE@Z'),
        'gbaseh_ours': ('map', '?GetBaseLineHeight@CVidFont@@QAEFE@Z'),
        'gnumseq_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'gcurfs_ours': ('map', '?GetCurrentFrameSize@CVidCell@@QAEHAAVCSize@@E@Z'),
        'blt_ours': ('map', '?Blt8To32@CVidCell@@QAEHPAIHABVCPoint@@ABVCRect@@I1H@Z'),
        'crtex_ours': ('map', '?CreateTexture@CVidFont@@QAEXPAIHABVCSize@@@Z'),
        'setpal_ours': ('map', '?SetPalette@CVidPalette@@QAEXPAURGBQUAD@@HG@Z'),
        'realize_ours': ('map', '?Realize@CVidPalette@@QAEXPAIHIPAUCVIDIMG_PALETTEAFFECT@@I@Z'),
    },
}

# exe pins (disasm 0x7A0B20-0x7A0E9F)
EXE = {
    'demand': 0x77F4E0,     # CResCell::Demand (void*)
    'release': 0x77F820,    # CResCell::Release
    'gfonth': 0x793050,     # CVidFont::GetFontHeight
    'gbaseh': 0x792FB0,     # CVidFont::GetBaseLineHeight
    'gnumseq': 0x7ADF40,    # CVidCell::GetNumberSequences
    'seqset': 0x7AE290,     # CVidCell::SequenceSet
    'frameset': 0x7ADFF0,   # CVidCell::FrameSet
    'gcurfs': 0x7AD800,     # CVidCell::GetCurrentFrameSize (CSize sret)
    'blt': 0x7CFDF0,        # CVidCell::Blt8To32
    'crtex': 0x7A0F00,      # CVidFont::CreateTexture
    'setpal': 0x7BF390,     # CVidPalette::SetPalette
    'realize': 0x7BF150,    # CVidPalette::Realize
    'opnew': 0x7FC95B,      # operator new[] (cdecl thunk)
    'opdel': 0x7FC984,      # operator delete thunk (all frees)
    'setrect_iat': 0x8474CC,
    'byte_flags': 0x8FB974,
    'count': 0x8FB98C,
}

SETS = {
    # clean load, callee demanded -> widths read, glyphs blitted, texture
    # created, node->bLoaded = 1, ret 1, no Release
    's1-load-ok-demanded': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # second SequenceSet call fails -> fail path: flags cleared, 3 frees,
    # m_bDoubleSize restored, ret 2; demanded -> no Release
    's2-seqset-fail-demanded': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 1, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # same failure, !bDemanded -> Release fires too
    's3-seqset-fail-nondemanded': {
        'demanded': 0, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 1, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # !bDemanded and Demand() returns 0 -> early ret 2 (flags clear only)
    's4-demand-fail': {
        'demanded': 0, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 1,
        'pos0': 0, 'count': 1,
    },
    # m_posRegistryList == 0 -> ret 2 before anything else
    's5-pos-null': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 1, 'count': 1,
    },
    # REGISTRY empty (count 0) -> ret 2
    's6-registry-empty': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 0,
    },
    # glyph overflow: 40 glyphs, cx=32, h=128 -> repeated x-wraps and a
    # y-overflow texture break (aFirstGlyph write + extra CreateTexture)
    's7-glyph-overflow': {
        'demanded': 1, 'nseq': 40, 'ws': [16] * 40,
        'fw': 16, 'fh': 128, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # full load with !bDemanded -> success AND Release (flip vs s1/s4)
    's8-load-ok-nondemanded': {
        'demanded': 0, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # ---- the loops' later rounds and the arms no set above turns ----------
    # all 12 slots taken: the scan runs 12 rounds, ret 2 before anything else
    's9-flags-full': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'nflags': 12,
    },
    # slots 0..2 taken (third font of the game): nIndex 3 -> texture id
    # 789 + 8*3 = 813, slot 3 set and kept
    's10-flags-3-set': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'nflags': 3,
    },
    # slots 0..10 taken (last free slot): texture ids 877..880
    's11-flags-11-set': {
        'demanded': 0, 'nseq': 6, 'ws': [16, 16, 16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'nflags': 11,
    },
    # m_bPaletteChanged: rgbTempPal filled white (alpha = index), no
    # SetPalette / Realize
    's12-palette-changed': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'palchg': 1,
    },
    # same arm on the fail path (palette kept white, ret 2)
    's13-palette-changed-seqset-fail': {
        'demanded': 0, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 1, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'palchg': 1,
    },
    # m_pFrame NULL and FrameSet plants nothing: GetFrame(TRUE) answers 0 ->
    # no blit, the glyph still gets its width / coords and x advances
    's14-getframe-fail': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'getframe': 0,
    },
    # GetFrame(TRUE) answers 1 and plants the frame -> blit every glyph
    's15-getframe-ok': {
        'demanded': 1, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'getframe': 1,
    },
    # 8 texture rounds: 16 glyphs a row at cx 16, 2 rows a texture at h 128
    # (the 33rd glyph only breaks the round and is redone in the next), so
    # textures 1..7 place 7*32 = 224 glyphs and the 225th is alone in
    # texture 8: the loop stops at 8, bLoaded set, ret 1.  225 is also the
    # ceiling: the exe's GetNumberSequences reads the BAM header's BYTE
    # (0x7adf9f), so the stub may not return more
    's16-eight-textures': {
        'demanded': 1, 'nseq': 225, 'ws': [16] * 225,
        'fw': 16, 'fh': 128, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # SequenceSet fails in the SECOND texture round (call 34, glyph 33):
    # m_aFirstGlyph[0] already written, slot cleared, ret 2
    's17-seqset-fail-round-2': {
        'demanded': 0, 'nseq': 40, 'ws': [16] * 40,
        'fw': 16, 'fh': 128, 'sfail_at': 33, 'demandfail': 0,
        'pos0': 0, 'count': 1, 'nflags': 5,
    },
    # glyph 100 wide: a wrap after two glyphs (x 100, 200, then 300 > 256)
    # and the y-overflow break on the third row
    's18-wide-glyphs': {
        'demanded': 1, 'nseq': 10, 'ws': [100] * 10,
        'fw': 100, 'fh': 128, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
    # Demand fails with slots 0..1 taken: only slot 2 is cleared
    's19-demand-fail-flags-2': {
        'demanded': 0, 'nseq': 4, 'ws': [16, 16, 16, 16],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 1,
        'pos0': 0, 'count': 1, 'nflags': 2,
    },
    # no sequence at all: three empty arrays, no texture round, bLoaded
    # set, ret 1
    's20-nseq-0': {
        'demanded': 0, 'nseq': 0, 'ws': [],
        'fw': 16, 'fh': 16, 'seqfail': 0, 'demandfail': 0,
        'pos0': 0, 'count': 1,
    },
}

EXE_OFF = {'pos': 0x4F4, 'dbl': 0xD6, 'pframe': 0xD0, 'palchg': 0xCC,
           'pres': 0xA8}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    orig = side == 'orig'

    BLK_PTR[0] = BLK_LO
    if orig:
        off = dict(EXE_OFF)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'pos': layout.our_offsets(pdb, 'CVidFont')['m_posRegistryList'][0],
            'dbl': layout.nested_offset(pdb, 'CVidCell', ('m_bDoubleSize',)),
            'pframe': layout.nested_offset(pdb, 'CVidCell', ('m_pFrame',)),
            'palchg': layout.nested_offset(pdb, 'CVidCell', ('m_bPaletteChanged',)),
            'pres': layout.nested_offset(pdb, 'CVidCell', ('pRes',)),
        }
        assert off['pos'] == 0x4F4, hex(off['pos'])
        assert off['dbl'] == 0xD6, hex(off['dbl'])
        assert off['pframe'] == 0xD0, hex(off['pframe'])
        assert off['palchg'] == 0xCC, hex(off['palchg'])
        assert off['pres'] == 0xA8, hex(off['pres'])

    # identical per-side allocation order -> identical addresses -> the raw
    # return/heap tokens compare equal
    dblk = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('bDemanded', dblk, 4, 'val')])
    m.set_arg('bDemanded', 0, p('<I', inp['demanded']))
    # the optional switches default to 0 / 1
    inp = dict(inp)
    inp['seqfail'] = inp.get('seqfail', 0)
    inp['demandfail'] = inp.get('demandfail', 0)

    # ---- compared heap lanes (order matters: keep identical) ----
    nseq = inp['nseq']
    dres = m.preseed_heap(nseq * 4, p('<%dI' % nseq, *inp['ws']), 1)
    posb = m.preseed_heap(16, b'', 1)
    node = m.preseed_heap(0x54, b'', 1)
    pal = m.preseed_heap(16, b'', 1)
    pres = m.preseed_heap(0x80, b'', 1)
    frame = m.preseed_heap(16, b'', 1)
    # fill the lane contents AFTER all allocs (addresses are now fixed)
    m.uc.mem_write(posb, p('<III', 0, 0, node))
    m.uc.mem_write(node + 0x38, p('<II', 256, 256))       # texSize
    m.uc.mem_write(pres + 0x6A, p('<I', pal))             # pRes->pal
    m.uc.mem_write(frame + 6, p('<h', 3))                 # nCenterY

    # new[] blocks the body allocates mid-run; the operator_new stub hands
    # these out in call order (widths, coords, pData -- both sides).  These
    # live in the compared heap snapshot (blk area is only 32KB, too small
    # for the 256KB pData arena).
    wblk = m.preseed_heap(nseq * 4, b'', 1)
    cblk = m.preseed_heap(nseq * 8, b'', 1)
    pblk = m.preseed_heap(0x40000, b'', 1)

    m.set_this(off['pos'], p('<I', 0 if inp['pos0'] else posb))
    m.set_this(off['dbl'], p('<I', 1))                    # m_bDoubleSize
    # m_pFrame: planted unless the set drives the GetFrame arm
    gf = inp.get('getframe')
    m.set_this(off['pframe'], p('<I', 0 if gf is not None else frame))
    m.set_this(off['palchg'], p('<I', inp.get('palchg', 0)))   # m_bPaletteChanged
    m.set_this(off['pres'], p('<I', pres))                # pRes: Demand rcvr
    # fake CVidCell vtable (c7b1f70 pattern): exe 0x7a0db4 call [edx+0x18] =
    # GetFrame(bDemanded=1) (src/CVidCell.h:61 slot 0x18); all-slots fill so
    # ours' slot order is absorbed; ret 1 -> blit path (test eax,eax at 0x7a0db7)
    vtblk = blk_alloc(0x100)
    for _i in range(0x40):
        m.uc.mem_write(vtblk + 4 * _i, p('<I', STUB_GETFRAME))
    m.set_this(0, p('<I', vtblk))
    # nCenterY 3 in the planted frame (nCenterX stays 0)
    m.uc.mem_write(frame + 4, p('<h', 0))
    # (0x7a0b83 mov ecx,[ebp+0xa8]; 0x7a0c80 mov edx,[ecx+0x6a])

    # image-lane statics: flag array zeroed, registry count per set
    if orig:
        flags = EXE['byte_flags']
        cnt = EXE['count']
    else:
        flags = addrs['byte_flags_ours']
        cnt = addrs['registry_ours'] + 0xC
    # slots 0..nflags-1 taken before the call (the later fonts of a game)
    nflags = inp.get('nflags', 0)
    m.uc.mem_write(flags, b'\1' * nflags + b'\0' * (12 - nflags))
    m.uc.mem_write(cnt, p('<I', inp['count']))
    # rgbTempPal starts as the same garbage on both sides: a fill, and the
    # absence of one, both show in the image lane
    m.uc.mem_write(0x9064F8 if orig else addrs['rgbpal_ours'], b'\xa5' * 0x400)

    def _s(**kw):
        sp = {'kind': 'code', 'conv': 'thiscall'}
        sp.update(kw)
        return sp

    if orig:
        demand_addr = EXE['demand']
        release_addr = EXE['release']
        gfonth_addr = EXE['gfonth']
        gbaseh_addr = EXE['gbaseh']
        gnumseq_addr = EXE['gnumseq']
        seqset_addr = EXE['seqset']
        frameset_addr = EXE['frameset']
        gcurfs_addr = EXE['gcurfs']
        blt_addr = EXE['blt']
        crtex_addr = EXE['crtex']
        setpal_addr = EXE['setpal']
        realize_addr = EXE['realize']
        opnew_addr = EXE['opnew']
        opdel_addr = EXE['opdel']
    else:
        demand_addr = addrs['demand_ours']
        release_addr = addrs['release_ours']
        gfonth_addr = addrs['gfonth_ours']
        gbaseh_addr = addrs['gbaseh_ours']
        gnumseq_addr = addrs['gnumseq_ours']
        seqset_addr = addrs['seqset_ours']
        frameset_addr = addrs['frameset_ours']
        gcurfs_addr = addrs['gcurfs_ours']
        blt_addr = addrs['blt_ours']
        crtex_addr = addrs['crtex_ours']
        setpal_addr = addrs['setpal_ours']
        realize_addr = addrs['realize_ours']
        opnew_addr = addrs['opnew_ours']
        opdel_addr = None

    # ---- compared callees ----
    # a set with 'getframe' starts with m_pFrame NULL and FrameSet plants
    # nothing, so every glyph asks GetFrame: 0 (no blit) or 1 with the frame
    # planted (blit).  The store lands in the compared this-lane.
    m.add_stub(_s(name='CVidCell::GetFrame (vtable)', addr=STUB_GETFRAME,
                  nargs=1, pop=4, arg_masks=[None, None],
                  **({'action': 'store_this', 'ret': 1,
                      'stores': [(off['pframe'], 4, frame)]} if gf else {}),
                  default={'ret': 1 if gf is None else gf}))
    # THE control-flow-driving ret #1: Demand succeeds (s1/s2/s3/s7/s8) vs
    # fails (s4, early ret 2)
    m.add_stub(_s(name='CResCell::Demand', addr=demand_addr,
                  nargs=0, pop=0, arg_masks=[0],
                  default={'ret': 0 if inp['demandfail'] else dres}))
    m.add_stub(_s(name='CResCell::Release', addr=release_addr,
                  nargs=0, pop=0, arg_masks=[0], default={'ret': 1}))
    # font metrics: short/bool params pushed with dead high-word garbage ->
    # mask the param at declared width
    m.add_stub(_s(name='CVidFont::GetFontHeight', addr=gfonth_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFF],
                  default={'ret': inp['fh']}))
    m.add_stub(_s(name='CVidFont::GetBaseLineHeight', addr=gbaseh_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFF], default={'ret': 4}))
    m.add_stub(_s(name='CVidCell::GetNumberSequences', addr=gnumseq_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFF],
                  default={'ret': nseq}))
    # THE control-flow-driving ret #2: rets [1, 0] -> the SECOND SequenceSet
    # call fails (s2/s3); default 1 elsewhere
    # the call that fails: 'seqfail' = the 2nd call (s2/s3/s13), 'sfail_at' =
    # the (0-based) nth call (a later texture round)
    sfail = inp.get('sfail_at', 1 if inp['seqfail'] else None)
    assert not ('sfail_at' in inp and inp['seqfail']), \
        'sfail_at and seqfail are exclusive'
    m.add_stub(_s(name='CVidCell::SequenceSet', addr=seqset_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFFFF],
                  rets=None if sfail is None else [1] * sfail + [0],
                  default={'ret': 1}))
    # exe zeroes m_pCurrentFrame after each blt (0x7a0dff mov [ebp+0xd0],0)
    # and FrameSet re-plants it per glyph row: action store_this writes
    # frame back through ECX so iteration 2+ survives (writes land in the
    # tracked this-lane -> compared)
    m.add_stub(_s(name='CVidCell::FrameSet', addr=frameset_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFFFF],
                  **({} if gf is not None else
                     {'action': 'store_this',
                      'stores': [(off['pframe'], 4, frame)]}),
                  ret=1, default={'ret': 1}))
    # exe returns CSize by value (sret = stack arg 0); ours takes CSize&
    # -- same pointer arg, same writes.  'fsz' scripts a size per glyph
    # (rets_writes, lockstep with the call counter); without it every glyph
    # has (fw, fh).  Every texture round after the first redoes one glyph
    # (firstGlyph = --nSequence), so pad the script: an exhausted script
    # leaves the exe's reused CSize slot stale and ours' fresh one at 0.
    fsz = inp.get('fsz') or [(inp['fw'], inp['fh'])] * max(inp['nseq'], 1)
    fsz = fsz + [fsz[-1]] * 16
    m.add_stub(_s(name='CVidCell::GetCurrentFrameSize', addr=gcurfs_addr,
                  nargs=2, pop=8, arg_masks=[None, 0, 0xFF],
                  rets_writes=[[(0, [cx, cy])] for cx, cy in fsz],
                  ret=1, default={'ret': 1}))
    # &pt / &rClip / &ptSrc are per-side STACK addresses -> their pointer
    # tokens masked, the POINTED-TO dwords compared (arg_dwords); pData
    # (heap) and pitch (int value) compare for real
    m.add_stub(_s(name='CVidCell::Blt8To32', addr=blt_addr,
                  nargs=7, pop=28,
                  arg_masks=[None, None, None, 0, 0, None, 0, None],
                  arg_dwords={3: [0, 4], 4: [0, 4, 8, 12], 6: [0, 4]},
                  default={'ret': 1}))
    m.add_stub(_s(name='CVidFont::CreateTexture', addr=crtex_addr,
                  nargs=3, pop=12, arg_masks=[None] * 4, default={'ret': 0}))
    m.add_stub(_s(name='CVidPalette::SetPalette', addr=setpal_addr,
                  nargs=3, pop=12, arg_masks=[0, None, None, 0xFFFF],
                  default={'ret': 0}))
    # arg 1 = per-side palette static (exe rgbTempPal vs ours') -> masked
    m.add_stub(_s(name='CVidPalette::Realize', addr=realize_addr,
                  nargs=5, pop=20,
                  arg_masks=[0, 0, None, None, None, None],
                  default={'ret': 0}))

    # COMPARED: the size arg proves widths/coords/pData sizing both sides;
    # the rets hand out the pre-sized blocks in call order.  All frees go
    # through operator_delete below.
    m.add_stub(_s(name='operator_new', addr=opnew_addr, conv='cdecl',
                  nargs=1, pop=0,
                  rets=None if inp['demandfail'] or inp['pos0'] or inp['count'] == 0
                  else [wblk, cblk, pblk],
                  default={'ret': 0}))
    # ---- absorbed shape deltas (inline_ok, dropped from compared lists) ----
    # exe frees through ONE thunk; ours splits ??_V (unsized array) and ??3
    # (sized scalar) -- same name, all dropped
    m.add_stub(_s(name='operator_delete', addr=opdel_addr, conv='cdecl',
                  nargs=1, pop=0, default={'ret': 0}, inline_ok=True))
    if not orig:
        m.add_stub(_s(name='operator_delete', addr=addrs['delarr_ours'],
                      conv='cdecl', nargs=1, pop=0, default={'ret': 0},
                      inline_ok=True))
        m.add_stub(_s(name='operator_delete', addr=addrs['del_ours'],
                      conv='cdecl', nargs=2, pop=0, default={'ret': 0},
                      inline_ok=True))
        # ours memsets pData through the VCRUNTIME140.dll IAT import; exe
        # VC6 inlines rep stos
        m.add_stub(_s(name='memset', addr=addrs['memset_ours'],
                      conv='cdecl', nargs=3, pop=0, default={'ret': 0},
                      inline_ok=True))
        m.add_stub(_s(name='__security_check_cookie',
                      addr=addrs['scc_ours'], conv='cdecl', nargs=0, pop=0,
                      rets=[0], keep_eax=True, inline_ok=True))
    else:
        # exe-only SetRect (import thunk); ours inlines it.  Emulated
        # (write_args), so rClip holds (0,0,256,256) and the rect Blt8To32
        # receives is compared by content
        m.add_stub(_s(name='SetRect', kind='iat', addr=EXE['setrect_iat'],
                      nargs=5, pop=20, action='write_args', ret=1,
                      default={'ret': 1}, inline_ok=True))

    return m
