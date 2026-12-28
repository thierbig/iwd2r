"""0x5CB4A0 CInfTileSet::Render -- differential emu case.

exe: thiscall, ret 0x34; (pVidMode, nSurface, nTile, nStencilTile,
&rDest CRect, x, y, &tileCode, dwFlags, nColorKey, nDualTileCode BYTE,
a12).  Dispatch (listing + Ghidra):

  3d gate:   dword [g_pChitin 0x8CF6D8 + 0x91C] != 0 -> tail-call
             Render3d 0x5D29A0(nTile, nStencilTile, &rDest, x, y,
             &tileCode, dwFlags, nDualTileCode, a12), its return IS
             Render's (0x5cb4a0-0x5cb4ad).
  chain:     [g_pChitin + 0x3C4] -> pActiveEngine, [engine + 4] ->
             pVidMode, virtual RenderPointer via vtable slot +0xFC with
             no args -- executed UNCONDITIONALLY before the pVidMode
             parameter is even tested (0x5cb4b0-0x5cb507).
  gates:     pVidMode arg NULL -> ret 0 (0x5cb509); arr = m_pResTiles,
             eax = arr[nTile] read first, NULL -> ret 0 (0x5cb51e);
             nTile < 0 -> ret 0 (0x5cb526 jl); STRICT upper bound
             0x5cb52e `cmp 0xb8(%esi),%edi` / 0x5cb534 `jge` fail --
             nTile == m_nTiles is REJECTED (fail tail 0x5cb61e xor
             eax,eax, ret 0x34).
  code cmp:  4 byte cmps [tile+0x68..0x6b] (m_renderCode) vs the
             tileCode arg bytes (0x5cb542-0x5cb55d); mismatch -> byte
             [tile+0x70] &= 0xfd (m_nVRamFlags, clear cached-upload
             bit) at 0x5cb55f-0x5cb565.
  pool arm:  m_pVRamPool [this+0xB0] != NULL (0x5cb569) and
             m_nVRamTile [tile+0x64] >= 0 SIGNED (0x5cb579 jl) ->
             pSurface = pool->m_pSurfaces[nVRamTile] ([pool+4] array);
             testb $2,0x70(%eax) 0x5cb583 jne skips RenderToPrimary
             when the upload bit is already set (0x5cb5f1 = RTS);
             else RenderToPrimary 0x5CB260(pSurface, nTile,
             nStencilTile, &tileCode, nDualTileCode, a12, dwFlags) at
             0x5cb5a2, then bit |= 2 and [tile+0x68] = tileCode dword.
  else arm:  pSurface = virtual GetFXSurfacePtr(dwFlags) through the
             pVidMode PARAMETER's vtable slot +0xC8 (0x5cb5cb `call
             *0xc8(%edx)`), then RenderToPrimary unconditionally
             (0x5cb5ec).
  tail:      RenderToSecondary 0x5CB780(pSurface, nSurface, &rDest, x,
             y, dwFlags, nColorKey) at 0x5cb612 -- its return IS
             Render's.

FINDING (ours src/CInfinity.cpp GetTileRenderCode ~593, the shared
helper inlined at both exe sites 0x5D29E5 and Render's twin 0x5CB52E):
ours bounds with `nTile > m_nTiles` (accepts nTile == m_nTiles) where
the exe rejects it -- s2 drives nTile == m_nTiles with a non-NULL
out-of-range tile: exe returns 0 with zero calls, ours pre-fix renders
it (ret 1 + RenderToPrimary/RenderToSecondary).  Fix: `>=`, citing
0x5CB52E/0x5CB534 (Render) and 0x5D29E5 (Render3d's copy).  Ours keeps
its bounds-then-NULL order; only the upper-bound strictness differs,
and the reordered tests are outcome-equivalent (both FALSE) for every
negative nTile.  SetTileRenderCode (~605) has the same loose bound but
serves CacheTiles -- flagged for that row, NOT touched here.

Stubs: RenderToPrimary / RenderToSecondary / Render3d are OBSERVED
`code` stubs at the real addresses both sides (all three verified by
their own committed cases c5cb260 / c5cb780 / residue c5d29a0
machinery); RenderToSecondary's stub return (1) is the compared tail
return, Render3d's (7) pins the 3d tail-call propagation.  RenderPointer
(+0xFC) and GetFXSurfacePtr (+0xC8) are `iat` stubs whose call magic
add_stub writes into the synthetic vtable planted at [vmode] -- the
designed path for `call [slot]` targets (c5cb780 SetColorKey, c5d29a0
RenderPointer precedent: slot 63 +0xFC is the same index on both
sides).  GetFXSurfacePtr's stub returns a DISTINCT block (psurfv) from
the pool-arm surface (dstsurf) so the two pSurface sources are
separable in the callee arg tokens.  tileCode&/rDest& are planted
byte-exact both sides; nDualTileCode/a12 kept <= 0xFF so the exe's raw
dword pushes compare against ours' movzx'd bytes.

Layout: CInfTileSet no vptr (this_size 0xC0, c5cb260/c5cb780); ours
member offsets resolved LIVE from the build PDB (CInfTileSet
m_pVRamPool/m_pResTiles/m_nTiles, CChitin pActiveEngine/cVideo, CVideo
m_bIs3dAccelerated, CWarp pVidMode, CResInfTile
m_nVRamTile/m_renderCode/m_nVRamFlags); exe side uses its own pinned
literals (0xB0/0xB4/0xB8, 0x3C4, +4, 0x91C, 0x64/0x68/0x70).  Warp
chain and tile blocks are planted with the SAME block addresses on
both sides (BLK_PTR reset per set), so every pointer token compares
EQUAL.
"""

CASE = {
    'name': 'CInfTileSet::Render',
    'short': 'InfTileSet::Render dispatch',
    'exe': 0x5CB4A0,
    'ours': ('map',
             '?Render@CInfTileSet@@QAEHPAVCVidMode@@HHHABVCRect@@HH'
             'ABUTILE_CODE@@IIEH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfTileSet',
    'this_size': 0xC0,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'extra': {
        'r3d_orig': 0x5D29A0,            # CInfTileSet::Render3d
        'rtp_orig': 0x5CB260,            # CInfTileSet::RenderToPrimary
        'rts_orig': 0x5CB780,            # CInfTileSet::RenderToSecondary
        'gchitin_orig': 0x8CF6D8,        # g_pChitin
        'r3d_ours': ('map',
                     '?Render3d@CInfTileSet@@QAEHHHABVCRect@@HH'
                     'ABUTILE_CODE@@IEH@Z'),
        'rtp_ours': ('map',
                     '?RenderToPrimary@CInfTileSet@@QAEHPAVIDirectDraw'
                     'Surface@@HHABUTILE_CODE@@EHI@Z'),
        'rts_ours': ('map',
                     '?RenderToSecondary@CInfTileSet@@QAEHPAVIDirect'
                     'DrawSurface@@HABVCRect@@HHII@Z'),
        'hdnote_ours': ('map', '?Note@hd_map@render@@YAXAAVCInfTileSet'
                        '@@HHHHABURECT@@ABUTILE_CODE@@@Z'),
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

# rDest/tileCode have no zero bytes so arg reads see exactly the
# planted bytes before the block's zero filler
RDEST = (0x01010101, 0x02020202, 0x03030303, 0x04040404)  # lint: ok fill pattern bytes, not an address
TILECODE = b'ABCD'


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    ch = blk_alloc(0x940)          # CChitin: pActiveEngine + cVideo tail
    wp = blk_alloc(8)              # CWarp: pVidMode
    vm = blk_alloc(0x10)           # active video mode (vptr slot 0)
    vt = blk_alloc(0x140)          # synthetic vtable, +0xC8 and +0xFC
    tablk = blk_alloc(0x40)
    arr = tablk + 0x10             # arr[-1] writable inside the block
    tiles = {i: blk_alloc(0x80) for i in range(5)}
    rblk = blk_alloc(0x10)
    tcblk = blk_alloc(0x10)
    pool = blk_alloc(0x20)
    sarr = blk_alloc(0x10)
    dstsurf = blk_alloc(8)         # pool-arm pSurface token
    psurfv = blk_alloc(8)          # GetFXSurfacePtr pSurface token
    cells = {k: blk_alloc(4) for k in
             ('pvm', 'ns', 'nt', 'nst', 'x', 'y', 'dwf', 'ck', 'dual',
              'a12')}
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                # list order == exe stack order (start() pushes element
                # 0 to [ESP+4]): pVidMode, nSurface, nTile, nStencilTile,
                # &rDest, x, y, &tileCode, dwFlags, nColorKey,
                # nDualTileCode, a12
                [('pvm', cells['pvm'], 4, 'val'),
                 ('ns', cells['ns'], 4, 'val'),
                 ('nt', cells['nt'], 4, 'val'),
                 ('nst', cells['nst'], 4, 'val'),
                 ('rdest', rblk, 0x10, 'ref'),
                 ('x', cells['x'], 4, 'val'),
                 ('y', cells['y'], 4, 'val'),
                 ('tcode', tcblk, 0x10, 'ref'),
                 ('dwf', cells['dwf'], 4, 'val'),
                 ('ck', cells['ck'], 4, 'val'),
                 ('dual', cells['dual'], 4, 'val'),
                 ('a12', cells['a12'], 4, 'val')])
    for n, v in (('ns', inp.get('ns', 2)), ('nt', inp['nt']),
                 ('nst', inp.get('nst', -1)), ('x', inp.get('x', 100)),
                 ('y', inp.get('y', 100)),
                 ('dwf', inp.get('dwf', 0)), ('ck', inp.get('ck', 0x1F)),
                 ('dual', inp.get('dual', 0)), ('a12', inp.get('a12', 7))):
        m.uc.mem_write(cells[n], p('<i', v))
    m.uc.mem_write(cells['pvm'],
                   p('<I', 0 if inp.get('pvmnull') else vm))
    m.uc.mem_write(rblk, p('<4I', *RDEST))
    m.uc.mem_write(tcblk, p('<4s', TILECODE))

    # warp chain + 3d flag: exe literals vs ours' live PDB offsets
    if side == 'orig':
        pea, pvm_off, at3d = 0x3C4, 4, 0x91C
        pv_off = 4
        toff = {'m_nVRamTile': (0x64,), 'm_renderCode': (0x68,),
                'm_nVRamFlags': (0x70,)}
        moff = {'m_pVRamPool': (0xB0,), 'm_pResTiles': (0xB4,),
                'm_nTiles': (0xB8,)}
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        choff = layout.our_offsets(pdb, 'CChitin')
        pea = choff['pActiveEngine'][0]
        at3d = choff['cVideo'][0] + \
            layout.our_offsets(pdb, 'CVideo')['m_bIs3dAccelerated'][0]
        pv_off = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]
        toff = layout.our_offsets(pdb, 'CResInfTile')
        moff = layout.our_offsets(pdb, 'CInfTileSet')
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', ch))
    m.uc.mem_write(ch + pea, p('<I', wp))
    m.uc.mem_write(wp + pv_off, p('<I', vm))
    m.uc.mem_write(vm, p('<I', vt))
    m.uc.mem_write(ch + at3d, p('<i', inp.get('is3d', 0)))

    # CInfTileSet members + tile array (slot == m_nTiles holds the
    # out-of-range sentinel for the bounds set; arr[-1] non-NULL for
    # the exe's early deref on the negative set)
    poolv = 0 if inp.get('poolnull') else pool
    m.uc.mem_write(this + moff['m_pVRamPool'][0], p('<I', poolv))
    m.uc.mem_write(this + moff['m_pResTiles'][0], p('<I', arr))
    m.uc.mem_write(this + moff['m_nTiles'][0], p('<i', inp.get('ntiles', 3)))
    m.uc.mem_write(arr - 4, p('<I', 0x11111111))
    for i in range(4):
        tgt = tiles[i] if i in inp.get('tiles', {}) else 0
        m.uc.mem_write(arr + 4 * i, p('<I', tgt))
    for i, (vram, code, flags) in inp.get('tiles', {}).items():
        m.uc.mem_write(tiles[i] + toff['m_nVRamTile'][0], p('<i', vram))
        m.uc.mem_write(tiles[i] + toff['m_renderCode'][0], p('<4s', code))
        m.uc.mem_write(tiles[i] + toff['m_nVRamFlags'][0], p('<B', flags))
    # pool arm surface array: [pool+4][nVRamTile]
    m.uc.mem_write(pool + 4, p('<I', sarr))
    m.uc.mem_write(sarr, p('<I', dstsurf))

    # virtual callees through the synthetic vtable: call magic is
    # written into the planted slot by add_stub ('iat' kind).
    # RenderPointer() is slot +0xFC on BOTH (exe call *0xfc(%eax) at
    # 0x5cb4ff; ours since 276b1ecd2 declares the 0-arg overload first so
    # MSVC's reverse overload order lands it at +0xFC like the exe).
    # GetFXSurfacePtr is +0xC8 on BOTH (exe 0x5cb5cb
    # `call *0xc8(%edx)`, ours build 0x65F911 `call [eax+0xc8]`).
    # GetFXSurfacePtr returns the psurfv block so the else arm's
    # pSurface token differs from the pool arm's dstsurf.
    m.add_stub({'name': 'RenderPointer',
                'addr': vt + 0xFC,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'kind': 'iat', 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidMode::GetFXSurfacePtr', 'addr': vt + 0xC8,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'kind': 'iat', 'default': {'ret': psurfv}})
    # observed direct callees -- the recorded streams are the check
    m.add_stub({'name': 'Render3d', 'addr': addrs['r3d_' + side],
                'conv': 'thiscall', 'nargs': 9, 'pop': 36,
                'arg_masks': [None] * 10,
                'default': {'ret': 7}})
    m.add_stub({'name': 'RenderToPrimary', 'addr': addrs['rtp_' + side],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [None] * 8,
                'default': {'ret': 1}})
    m.add_stub({'name': 'RenderToSecondary', 'addr': addrs['rts_' + side],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [None] * 8,
                'default': {'ret': 1}})
    if side == 'ours':
        # The HD pack's maps: ours only.
        m.add_stub({'name': 'render::hd_map::Note', 'kind': 'code',
                    'addr': addrs['hdnote_ours'], 'conv': 'cdecl',
                    'nargs': 7, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    # else arm end to end: pool NULL -> GetFXSurfacePtr(psurfv) ->
    # RenderToPrimary -> RenderToSecondary ret 1; tile code MATCH so
    # no flag clear (bit already 0)
    's1-else-poolnull': dict(nt=1, tiles={1: (7, b'ABCD', 0)},
                             poolnull=True),
    # THE BOUNDS SET: nTile == m_nTiles with a non-NULL out-of-range
    # tile -- exe rejects (ret 0, zero calls); ours pre-fix renders it
    's2-at-n-bounds': dict(nt=3, ntiles=3,
                           tiles={3: (7, b'ZZZZ', 0)}, poolnull=True),
    # nTile < 0: arr[-1] planted non-NULL for the exe's early deref;
    # both ret 0, zero calls
    's3-negative': dict(nt=-1, poolnull=True),
    # arr[nTile] NULL -> ret 0 before any bounds/compare work
    's4-tile-null': dict(nt=1, poolnull=True),
    # pool arm cached: vram 0 >= 0, upload bit ALREADY set, code match
    # -> RenderToPrimary SKIPPED, straight to RenderToSecondary
    's5-pool-cached': dict(nt=1, tiles={1: (0, b'ABCD', 0x02)}),
    # pool arm upload: bit clear + code mismatch -> clear (no-op), RTP
    # with dstsurf, bit set, m_renderCode 'WXYZ' -> 'ABCD' in state
    's6-pool-upload': dict(nt=1, tiles={1: (0, b'WXYZ', 0)}),
    # pool arm clear-on-mismatch: bit SET but code mismatch -> cleared
    # first, so RTP fires anyway (0x5cb583 test happens after the
    # clear); end state bit==2, renderCode=='ABCD'
    's7-pool-clear-on-mismatch': dict(nt=1, tiles={1: (0, b'WXYZ', 0x02)}),
    # 3d gate: tail-call Render3d, its stub return 7 IS Render's;
    # no chain walk, no tile reads, zero other calls
    's8-3d-forward': dict(nt=1, tiles={1: (0, b'ABCD', 0)}, is3d=1),
    # pVidMode arg NULL: RenderPointer STILL fires (chain intact),
    # then ret 0 with zero further calls
    's9-pvmode-null': dict(nt=1, tiles={1: (7, b'ABCD', 0)},
                           poolnull=True, pvmnull=True),
    # pool non-NULL but m_nVRamTile -5 (SIGNED jl 0x5cb57b) -> else
    # arm GetFXSurfacePtr + RTP
    's10-vram-negative-else': dict(nt=1, tiles={1: (-5, b'ABCD', 0x02)}),
}
