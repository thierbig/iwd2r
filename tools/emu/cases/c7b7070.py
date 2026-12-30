"""CVidBlitter::SoftColorFill (0x7B7070) - DDBLT_COLORFILL software path.

Runs the exe's fill against ours on one locked destination surface with a
planted DDSURFACEDESC (lpSurface -> fill block at this+0x2a, lPitch 0x80 at
this+0x16, what a real Lock fills in), a DDBLTFX with dwFillColor at +0x50
(exe reads the word there at 0x7b71ae), and a 5x3 destination rect (odd
width exercises the exe's dword-plus-word-tail row fill, 0x7b7185-0x7b71ff;
rows advance by lPitch).

Findings checked against the exe:
  F1  Lock flags: exe pushes 0x21 (DDLOCK_WAIT|DDLOCK_WRITEONLY) at
      0x7b70de; ours pushed the DDSD_* desc mask 0x7.
  F2  Lock rect: exe CopyRects lpDestRect into a stack local and locks
      &rDest (0x7b70bc IAT 0x8474d8, 0x7b70d9-0x7b70ee); ours locked the
      caller's lpDestRect pointer directly.
  F3  Lock-failure mapping: exe switches hr (0x7b712b-0x7b7182: OOM ->
      0x88760037, INVP/INVO/WASSTILLDRAWING/0x8876021c -> raw, else
      DDERR_GENERIC -- the MapLockFailure shape shared with 0x7B6B20);
      ours returned hr raw.
  F4  Unlock mapping: exe (0x7b720e-0x7b7265) returns DD_OK for 0, raw hr
      for BUSY (0x7b7215), then the MapLockFailure switch (OOM ->
      0x88760037 at 0x7b723a, 0 -> 0 at 0x7b7256-0x7b7268, else GENERIC);
      ours folded INVO into INVP, returned OOM raw and GENERIC for
      BUSY/WASSTILLDRAWING.

Deliberate divergence, not copied (the original is UB here): the
NULL-rect path SetRects (0,0,dwHeight,dwWidth) -- transposed -- at
0x7b7088-0x7b70ba and then fills dwWidth columns x dwHeight rows through
it, running past the surface end whenever width > height.  Ours locks the
whole surface and fills the true w x h; no set exercises the NULL path
(the call shape differs too: GetSurfaceDesc + SetRect vs Lock(NULL)).
(Ours passed &rDest with a zeroed rect rather than NULL until the
Lock(lpDestRect ? &rDest : NULL) fix -- an empty rect is not whole-surface
Lock semantics; no set can pin it down either way, the call shape differs.)

Further findings from the re-read:
  G1  Fill colour width: exe reads the WORD at DDBLTFX+0x50 (0x7b71ae
      mov cx,WORD PTR [edx+0x50]); every base set plants 0x7BEF, so a
      dword read in ours would pass.  fillcolor-highword plants
      0x12347BEF.
  G2  Row stride: exe advances rows by 2*(lPitch>>1) (0x7b718b
      sar eax,1, 0x7b7197 lea edx,[eax+eax*1]) -- an odd lPitch loses its
      low bit; ours advanced the raw lPitch (odd-pitch, 0x81; pitch-42 is
      the even control).
  G3  Even width: the dword/word split (0x7b71cd shr ecx,1, 0x7b71d3
      and edx,1) is only half-exercised by the odd-width base sets;
      even-width (rect_w 6) proves the tail is skipped both sides.

The exe-only USER32!CopyRect goes through IAT slot 0x8474d8 (kind 'iat',
copy_n 16, inline_ok -- ours inlines `rDest = *lpDestRect`); the stub
performs the copy so &rDest content matches what the exe pushes to Lock.
Retry loops (WASSTILLDRAWING -> g_pChitin->GetCurrentVideoMode()->
RestoreSurfaces, then a bare BUSY retry) use the row-6 plant chain:
[chi+0x3c4]=engine, [engine+4]=vidmode, [vidmode]=vtable, slot 0x100 =
intercept; ours calls its real GetCurrentVideoMode body, the exe inlines
the chain -- both end at the same thiscall stub.

Expected: DIFF pre-fix on every set (F1/F2 flags+rect), mapping-only
DIFFs post-fix-exposing F3/F4; after the src fix, EQUAL on all sets.
"""

CASE = {
    'name': 'CVidBlitter::SoftColorFill',
    'short': 'blitter-softcolorfill',
    'exe': 0x7B7070,
    'ours': ('map', '?SoftColorFill@CVidBlitter@@QAEHPAVIDirectDrawSurface@@PAURECT@@PAUDDBLTFX@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'vptr_norm': True,
    'extra': {
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'copyrect_iat': 0x8474D8,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path

    import layout
    from layout import our_offsets
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = our_offsets(pdb, 'CVidBlitter')
        assert oo['m_destDesc'][0] == 0x06
        assert oo['m_pDestSurface'][0] == 0xE2
        och = our_offsets(pdb, 'CChitin')
        assert och['pActiveEngine'][0] == 0x3C4
        off_eng = och['pActiveEngine'][0]
        off_vmode = our_offsets(pdb, 'CWarp')['pVidMode'][0]
        assert off_vmode == 4
        off_fill = layout.nested_offset(pdb, 'DDBLTFX', ('dwFillColor',))
        assert off_fill == 0x50
    else:
        off_eng = 0x3C4
        off_vmode = 4
        # exe reads the fill colour at [lpDDBltFx+0x50] (0x7b71ae)
        off_fill = 0x50

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x100)
    d_rect = blk_alloc(16)
    fx = blk_alloc(0x80)
    d_surf = blk_alloc(0x40)
    d_vtbl = blk_alloc(0x100)
    fill = blk_alloc(0x400)
    engine = blk_alloc(0x40)
    vmode = blk_alloc(0x40)
    r_vtbl = blk_alloc(0x120)
    chi = blk_alloc(0x1000)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x100,
                [('lpDDSurface', d_surf, 0x40, 'ref'),
                 ('lpDestRect', d_rect, 16, 'ref'),
                 ('lpDDBltFx', fx, 0x80, 'ref')])

    m.uc.mem_write(a('chitin'), struct.pack('<I', chi))
    m.uc.mem_write(chi + off_eng, struct.pack('<I', engine))
    m.uc.mem_write(engine + off_vmode, struct.pack('<I', vmode))
    m.uc.mem_write(vmode, struct.pack('<I', r_vtbl))
    # RestoreSurfaces is vtable slot +0x100; the intercept is scratch space
    # in the same block, so any other slot dispatch faults.
    m.uc.mem_write(r_vtbl + 0x100, struct.pack('<I', r_vtbl + 0x110))
    m.uc.mem_write(d_surf, struct.pack('<I', d_vtbl))
    # Lock/Unlock slots: exe COM +0x64/+0x80, our shim +8/+0xc -- all four
    # planted identically; each side dispatches through its own compiled
    # offset (the other slots are never read).
    for slot, v in ((8, 0x90), (0xC, 0x94), (0x64, 0x90), (0x80, 0x94)):
        m.uc.mem_write(d_vtbl + slot, struct.pack('<I', d_vtbl + v))
    # m_destDesc.lpSurface (this+0x06+0x24) and .lPitch (this+0x06+0x10,
    # DDSURFACEDESC order dwSize/dwFlags/dwHeight/dwWidth/lPitch): what a
    # real Lock fills in, preseeded so the fill loop, the m_pDestSurface
    # store (this+0xe2, exe 0x7b7185) and the Unlock argument are observed
    # without modelling the stub's writes.
    m.uc.mem_write(this + 0x06 + 0x24, struct.pack('<I', fill))
    m.uc.mem_write(this + 0x06, struct.pack('<I', 0x6c))
    m.uc.mem_write(fx, struct.pack('<I', 0x64))
    # Deciding-set overrides; defaults keep the documented 5x3 / lPitch
    # 0x80 / 0x7BEF shape.  fillhi plants the upper half of DDBLTFX's
    # dwFillColor dword, which the exe's WORD read (0x7b71ae) must ignore.
    rect_w = inp.get('rect_w', 5)
    rect_h = inp.get('rect_h', 3)
    pitch = inp.get('pitch', 0x80)
    fillcol = inp.get('fillcol', 0x7BEF)
    fillhi = inp.get('fillhi', 0)
    m.uc.mem_write(this + 0x06 + 0x10, struct.pack('<i', pitch))
    # rect (0,0,rect_w,rect_h): rows of rect_w pixels at fill+0 / +pitch /
    # +2*pitch.
    m.uc.mem_write(d_rect, struct.pack('<4i', 0, 0, rect_w, rect_h))
    m.uc.mem_write(fx + off_fill, struct.pack('<I', fillcol | (fillhi << 16)))

    lock = {'kind': 'code', 'conv': 'stdcall' if side == 'orig' else 'thiscall',
            'nargs': 5 if side == 'orig' else 4,
            'pop': 20 if side == 'orig' else 16,
            'default': {'ret': 0}}
    m.add_stub(dict(lock, name='IDDSurf::Lock(dest)', addr=d_vtbl + 0x90,
                    rets=list(inp['lock'])))
    m.add_stub({'name': 'IDDSurf::Unlock(dest)', 'kind': 'code',
                'addr': d_vtbl + 0x94,
                'conv': 'stdcall' if side == 'orig' else 'thiscall',
                'nargs': 2 if side == 'orig' else 1,
                'pop': 8 if side == 'orig' else 4,
                'default': {'ret': 0},
                'rets': list(inp['unlock'])})
    m.add_stub({'name': 'CVidMode::RestoreSurfaces', 'kind': 'code',
                'addr': r_vtbl + 0x110, 'conv': 'thiscall', 'nargs': 0,
                'default': {'ret': 0}})
    if side == 'orig':
        # exe-only: user32!CopyRect(&rDest, lpDestRect) through the IAT
        # slot (import table: USER32.dll CopyRect, stdcall, pops 8); ours
        # inlines `rDest = *lpDestRect`, so inline_ok drops the call from
        # the compared stream.  arg 0 is the exe's stack local (per-side);
        # copy_n performs the 16-byte copy so &rDest content is what the
        # exe's Lock pushes.
        m.add_stub({'name': 'user32!CopyRect', 'kind': 'iat',
                    'addr': addrs['copyrect_iat'],
                    'conv': 'stdcall', 'nargs': 2, 'pop': 8,
                    'arg_masks': [0, 0],
                    'action': 'copy_n', 'n': 16,
                    'inline_ok': True})
    return m


W2, BUSY = 0x887601C2, 0x887601AE
OOM, INVP, INVO, E21C = 0x8007000E, 0x80070057, 0x88760082, 0x8876021C
UNK, D37 = 0x12345678, 0x88760037

SETS = {
    'ok':               dict(lock=[0], unlock=[0]),
    'lock-w2-retry':    dict(lock=[W2, 0], unlock=[0]),
    'lock-w2x2-retry':  dict(lock=[W2, W2, 0], unlock=[0]),
    'lock-busy-retry':  dict(lock=[BUSY, 0], unlock=[0]),
    'lock-busy-w2':     dict(lock=[BUSY, W2, 0], unlock=[0]),
    'lock-oom':         dict(lock=[OOM], unlock=[0]),
    'lock-invparams':   dict(lock=[INVP], unlock=[0]),
    'lock-invobject':   dict(lock=[INVO], unlock=[0]),
    'lock-21c-raw':     dict(lock=[E21C], unlock=[0]),
    'lock-unknown':     dict(lock=[UNK], unlock=[0]),
    'unlock-oom':       dict(lock=[0], unlock=[OOM]),
    'unlock-invparams': dict(lock=[0], unlock=[INVP]),
    'unlock-invobject': dict(lock=[0], unlock=[INVO]),
    'unlock-busy':      dict(lock=[0], unlock=[BUSY]),
    'unlock-w2':        dict(lock=[0], unlock=[W2]),
    'unlock-21c':       dict(lock=[0], unlock=[E21C]),
    'unlock-unknown':   dict(lock=[0], unlock=[UNK]),
    # G1 fill colour width: exe reads the WORD at +0x50 (0x7b71ae), so the
    # 0x1234 upper half of the planted dwFillColor must not reach the fill.
    'fillcolor-highword': dict(lock=[0], unlock=[0], fillhi=0x1234),
    # G2 row stride: exe advances 2*(lPitch>>1) (0x7b718b sar eax,1,
    # 0x7b7197 lea edx,[eax+eax*1]) -- odd lPitch loses its low bit; ours
    # advanced the raw lPitch.  odd-pitch plants 0x81 so row 1 lands at
    # fill+0x80 (exe) vs fill+0x81 (ours); pitch-42 is the even control.
    'odd-pitch':          dict(lock=[0], unlock=[0], pitch=0x81),
    'pitch-42-control':   dict(lock=[0], unlock=[0], pitch=0x42),
    # G3 even width: no word tail, dword stores only.
    'even-width':         dict(lock=[0], unlock=[0], rect_w=6),
}
