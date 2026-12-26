"""CVidFont::LoadToTexture -- 0x7A0B20 (exe) vs ours.

exe 0x7A0B20 (108 instrs, ret 4): loads the font BAM into up to 8 256x256
RGBA textures.

  early:  if (m_bLoaded) ret 1; if (!m_posRegistryList) ret 2;
          node = REGISTRY.GetAt(m_posRegistryList); if (REGISTRY empty) ret 2;
          if (!bDemanded) Demand() ON this->pRes(+0xA8) (ret tested, not
          stored); GetFontHeight/GetBaseLineHeight;
  setup:  nSeq = node->GetNumberSequences(); widths = new int[nSeq];
          coords = new POINT[nSeq]; if (m_bPaletteChanged(+0xCC)) fill
          rgbTempPal white (SSE) else SetPalette(pal,256,0)+Realize(static,32,0,0,255);
          pData = new int[0x40000]; SetRect; zero pData
  loop:   FrameSet(nSeq); for each glyph i: SequenceSet(i);
          size = GetCurrentFrameSize(&pt, 0); w = widths[i];
          pt.y -= frame->nCenterY (+6, FRAMEENTRY); Blt8To32(pData, pitch,
          pt, rClip, 0, {0,0}, 0); x += w; on x-wrap y += h; on y-overflow
          node->m_aFirstGlyph[nTexture] = i; CreateTexture(this+8, pData,
          &node->texSize); repeat while nTexture < 8; success: node->bLoaded
          (+8) = 1, restore m_bDoubleSize(+0xD6), ret 1.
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
  * UTIL_ASSERT(nIndex < 12) cold block never fires on either side (free
    tripwire, unstubbed).
  * compared pairs: CResCell::Demand (THE flip: ret block vs ret 0 in s4) /
    Release / CVidFont::GetFontHeight / GetBaseLineHeight /
    CVidCell::GetNumberSequences / SequenceSet (THE flip: rets [1,0] in
    s2/s3 vs default 1) / FrameSet / GetCurrentFrameSize (writes the CSize
    at slot 0 -- exe sret vs ours CSize& is the same pointer arg) /
    CVidFont::CreateTexture / CVidPalette::SetPalette / CVidPalette::Realize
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

# fake vtable slot target: CVidCell::GetFrame vcall (exe 0x7a0db4)
STUB_GETFRAME = 0x61000000 + 0x100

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
    'extra': {
        'byte_flags_ours': ('map', '?byte_8FB974@CVidFont@@2PAEA'),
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
    m.set_this(off['pframe'], p('<I', frame))             # m_pFrame
    m.set_this(off['palchg'], p('<I', 0))                 # m_bPaletteChanged
    m.set_this(off['pres'], p('<I', pres))                # pRes: Demand rcvr
    # fake CVidCell vtable (c7b1f70 pattern): exe 0x7a0db4 call [eax+0x18] =
    # GetFrame(bDemanded=1) (src/CVidCell.h:61 slot 0x18); all-slots fill so
    # ours' slot order is absorbed; ret 1 -> blit path (test eax,eax at 0x7a0db7)
    vtblk = blk_alloc(0x100)
    for _i in range(0x40):
        m.uc.mem_write(vtblk + 4 * _i, p('<I', STUB_GETFRAME))
    m.set_this(0, p('<I', vtblk))
    # (0x7a0b83 mov ecx,[ebp+0xa8]; 0x7a0c80 mov edx,[ecx+0x6a])

    # image-lane statics: flag array zeroed, registry count per set
    if orig:
        flags = EXE['byte_flags']
        cnt = EXE['count']
    else:
        flags = addrs['byte_flags_ours']
        cnt = addrs['registry_ours'] + 0xC
    m.uc.mem_write(flags, b'\0' * 12)
    m.uc.mem_write(cnt, p('<I', inp['count']))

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
    m.add_stub(_s(name='CVidCell::GetFrame (vtable)', addr=STUB_GETFRAME,
                  nargs=1, pop=4, arg_masks=[None, None],
                  default={'ret': 1}))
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
    m.add_stub(_s(name='CVidCell::SequenceSet', addr=seqset_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFFFF],
                  rets=[1, 0] if inp['seqfail'] else None,
                  default={'ret': 1}))
    # exe zeroes m_pCurrentFrame after each blt (0x7a0dff mov [ebp+0xd0],0)
    # and FrameSet re-plants it per glyph row: action store_this writes
    # frame back through ECX so iteration 2+ survives (writes land in the
    # tracked this-lane -> compared)
    m.add_stub(_s(name='CVidCell::FrameSet', addr=frameset_addr,
                  nargs=1, pop=4, arg_masks=[None, 0xFFFF],
                  action='store_this', stores=[(0xD0, 4, frame)],
                  ret=1, default={'ret': 1}))
    # exe returns CSize by value (sret = stack arg 0); ours takes CSize&
    # -- same pointer arg, same writes
    m.add_stub(_s(name='CVidCell::GetCurrentFrameSize', addr=gcurfs_addr,
                  nargs=2, pop=8, arg_masks=[None, 0, 0xFF],
                  default={'ret': 1, 'writes': [
                      (0, [(inp['fw'], 4), (inp['fh'], 4)])]}))
    # &pt / &rClip / &ptSrc are per-side STACK addresses -> masked; pData
    # (heap) and pitch (int value) compare for real
    m.add_stub(_s(name='CVidCell::Blt8To32', addr=blt_addr,
                  nargs=7, pop=28,
                  arg_masks=[None, None, None, 0, 0, None, 0, None],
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
        # exe-only inline SetRect (import thunk); ours inlines it
        m.add_stub(_s(name='SetRect', kind='iat', addr=EXE['setrect_iat'],
                      nargs=5, pop=20, default={'ret': 1}, inline_ok=True))

    return m
