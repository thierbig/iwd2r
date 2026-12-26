"""0x5D2350 CInfinity::SwapVRamTiles -- differential emu case.

exe: thiscall, ret 8, (WORD wFromTile, WORD wToTile).  Listing
/tmp/task113/5D2350.asm (end 0x5D23C4); ours src/CInfinity.cpp:
3872-3888 `// 0x5D2350`.  Shape:

  init:    0x5d2351 ebx = [0x84EDDC] -- CVisibilityMap::EXPLORED_FULL
           (TILE_CODE static; src/CVisibility.cpp:59 {0,0,0,0}, exe
           data verified by 0x84EDE0 UNEXPLORED_N=9 comment).  Both
           sides read their real image data: {0,0,0,0} each.
  detach:  0x5d235f ecx = [edi] pTileSets[0], esi = wFromTile masked
           and 0xffff (0x5d2361), push + 0x5d2368 call 0x5cb190
           CInfTileSet::DetachFromVRam -> eax nRet.
  getrc:   the exe has CInfTileSet::GetTileRenderCode INLINED
           (0x5d236f-0x5d2388): guards from >= 0 (jl), from <
           [ecx+0xB8] m_nTiles (jge), res = [ecx+0xB4][from] (NULL
           je), then ebx = [res+0x68] m_renderCode.  NOTE it runs
           BEFORE the nRet gate.  Ours calls the real out-of-line
           GetTileRenderCode ("NOTE: Uninline." -- call stream
           ignores unregistered callees; its tileCode write is a
           stack write, excluded from the diff by default, --strict
           rule), same guards and reads.
  gate:    0x5d238b cmp eax,-1; je 0x5d23be -- nRet == -1 skips the
           whole attach arm.
  attach:  0x5d239a push wToTile masked (and 0xffff at 0x5d2394) +
           0x5d239b call 0x5cb090 CInfTileSet::AttachToVRam; then
           SetTileRenderCode INLINED (0x5d23a6-0x5d23bb): to guards,
           res_to = [tset+0xB4][to], [res_to+0x68] = ebx.  Ours calls
           the real out-of-line SetTileRenderCode (same invisibility).
  tail:    0x5d23c1 ret 8.

Ours matches arm-for-arm; header pins the same offsets
(src/CInfinity.h:48 m_renderCode +0x68 with static_assert;
CInfTileSet m_pResTiles 0xB4 / m_nTiles 0xB8 from c5cb090).

Stubs: DetachFromVRam + AttachToVRam on both sides (receivers and
masked args compared; their stub 'ret' drives the nRet gate per
set).  Get/SetTileRenderCode: unregistered on ours (real out-of-line
calls ignored), inlined on the exe -- no stubs either side.

Fixture: CInfinity this, one CInfTileSet blob (0xC0, no virtuals),
m_pResTiles array, two CResInfTile blobs (0x6C, +0x68 planted on the
from-res; no vptr derefs -- only +0x68 is touched).  EXPLORED_FULL
is read from each side's real image data (both {0,0,0,0}), so the
D-oob-from set pins the global read: the store [res_to+0x68] = ebx
carries the global's zero value.

Sets:
  A-swap        dret=0, from=1, to=2: rc copied from-res -> to-res
  B-detach-fail dret=-1, from=1: getrc still reads, attach arm skipped
  C-masked-high dret=0, from=0x00010001, to=0x00030002: pins and 0xffff
  D-oob-from    dret=0, from=9 (>= m_nTiles), to=2: getrc guard skips,
                ebx keeps EXPLORED_FULL; store writes {0,0,0,0}
"""

CASE = {
    'name': 'CInfinity::SwapVRamTiles',
    'short': 'SwapVRamTiles: EXPLORED_FULL seed, DetachFromVRam, '
             'nRet gate, AttachVRam + renderCode swap',
    'exe': 0x5D2350,
    'ours': 'CInfinity::SwapVRamTiles',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x160,
    'members': ('pTileSets',),
    'field_mapped': True,
    'extra': {
        'dfv_orig': 0x5CB190,         # CInfTileSet::DetachFromVRam
        'afv_orig': 0x5CB090,         # CInfTileSet::AttachToVRam
        'dfv_ours': 'CInfTileSet::DetachFromVRam',
        'afv_ours': 'CInfTileSet::AttachToVRam',
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    tset = blk_alloc(0xC0)
    n = inp.get('ntiles', 4)
    arr = blk_alloc(4 * n)
    res_from = blk_alloc(0x6C)
    res_to = blk_alloc(0x6C)

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_pts, off_res, off_n, off_rc = 0x0, 0xB4, 0xB8, 0x68
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cts = layout.our_offsets(pdb, 'CInfTileSet')
        crt = layout.our_offsets(pdb, 'CResInfTile')
        off_pts = ctx['off'][side]['pTileSets']   # array member: plain int
        off_res = cts['m_pResTiles'][0]
        off_n = cts['m_nTiles'][0]
        off_rc = crt['m_renderCode'][0]

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size,
                [('wFromTile', blk_alloc(4), 4, 'val'),
                 ('wToTile', blk_alloc(4), 4, 'val')])
    m.set_arg('wFromTile', 0, p('<I', inp['frm']))
    m.set_arg('wToTile', 0, p('<I', inp['to']))

    m.uc.mem_write(inf + off_pts, p('<I', tset))
    m.uc.mem_write(tset + off_res, p('<I', arr))
    m.uc.mem_write(tset + off_n, p('<i', n))
    for i in range(n):
        m.uc.mem_write(arr + 4 * i, p('<I', res_from if i == 1 else
                                      (res_to if i == 2 else res_from)))
    m.uc.mem_write(res_from + off_rc, p('<4B', 0x11, 0x22, 0x33, 0x44))
    m.uc.mem_write(res_to + off_rc, p('<4B', 0, 0, 0, 0))

    m.add_stub({'name': 'CInfTileSet::DetachFromVRam', 'kind': 'code',
                'addr': addrs['dfv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': inp['dret']}})
    m.add_stub({'name': 'CInfTileSet::AttachToVRam', 'kind': 'code',
                'addr': addrs['afv_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    'A-swap': dict(dret=0, frm=1, to=2),
    'B-detach-fail': dict(dret=-1, frm=1, to=2),
    'C-masked-high': dict(dret=0, frm=0x00010001, to=0x00030002),
    'D-oob-from': dict(dret=0, frm=9, to=2),
}
