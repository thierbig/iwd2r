"""0x7803A0 CResMosaic::GetTileData(this, nTile, bDouble) -> BYTE*
-- tile pointer, or the doubled-size blit cache in CChitin::cVideo.

exe decode (0x7803a0 listing, this=esi, nTile=edi, bDouble=[esp+0x20]):
hdr = [this+0x50] (m_pHeader) 0x7803ad; ecx = WORD [hdr+0xe] (nYTiles)
* WORD [hdr+0xc] (nXTiles) 0x7803b4-bc; nTile >= product (UNSIGNED jb)
-> xor eax/ret 8 (NULL) 0x7803c3-cc.  !bDouble -> plain path 0x7803d7:
return m_pOffsets[nTile] ([esi+0x5c][edi*4]) + m_pTileData ([esi+0x58]),
ret 8 0x7803e9.  Double path: edx = [0x8cf6d8] (g_pChitin) 0x7803ec,
entry = [this+0x10] (m_pDimmKeyTableEntry) 0x7803f2; cache-hit compare
-- entry.resRef vs [chitin+0x8fe] two dwords 0x780403-40f, WORD
entry.nResType ([eax+0x12]) vs [chitin+0x906] 0x780411-41c, nTile vs
[chitin+0x908] 0x78041e -- all four equal -> return [chitin+0x90c]
(m_doubleSizeData) 0x780426.  Miss 0x780436: CResRef::operator= into
the cache resRef -- `lea edx,[esp+0x10]` hidden by-value-return
buffer, `push eax` (entry = src), `push edx` (dead temp = dst2), ecx
still holds lea [edx+0x8fe] from 0x7803fd, call 0x78ac30 0x78043c (the
dual-write ABI machine.py's copy_ecx2 documents; ours' ??4CResRef
compiles the same ret-8 two-stack-arg shape, one spec both sides, and
the 8-byte copy into the cache lands in the compared write lane).
Refresh: WORD [entry+0x12] -> [chitin+0x906] 0x78044e, nTile ->
[chitin+0x908] 0x78045a.  CVideo::SetDoubleSizeData(4*nTileSize^2)
0x780460-7d -- stubbed no-action both sides (its new[]/delete[]
realloc is un-plantable; the blit target m_doubleSizeData is
pre-planted per set).  Blit 0x780482-50a: src = m_pOffsets[nTile] +
m_pTileData; col/row = nTile % / nXTiles (div ebp 0x7804a8/0x4cd);
nTileWidth = min(WORD nWidth - nTileSize*col, nTileSize)
([esp+0x20] 0x7804b6-c3), nTileHeight = min(WORD nHeight -
nTileSize*row, nTileSize) 0x7804d3-e0; nOffset = 2*nTileWidth
(lea [ebx+ebx] 0x7804e8); per pixel a 2x2 block ([ecx]=al,
[ecx+nOffset]=al twice 0x7804f5-503), row advance ecx += nOffset
0x780507; return [chitin+0x90c] 0x78050c-14.

Fixture: the cVideo sub-block lives INSIDE a planted chitin block --
blk of 0x960 bytes, g_pChitin planted = blk - cv_off so the function's
[chitin+0x8fe/0x906/0x908/0x90c] reads and writes land inside the blk.
cv_off is the exe literal 0x7ea (SetDoubleSizeData call lea
ecx,[eax+0x7ea] 0x780477) for the exe side and
layout.nested_offset('CChitin', ('cVideo',)) for ours, asserted equal
to 0x7ea, with the four CVideo field offsets asserted live too
(field_114 0x114 / field_11C 0x11C / field_11E 0x11E /
m_doubleSizeData 0x122) -- no ours-side layout hard-coded.  g_pChitin
itself: exe literal 0x8cf6d8, ours map-resolved
(?g_pChitin@@3PAVCChitin@@A).  Cache fields are planted fresh per set
(hit: exact match, incl. cached tile; miss: stale values so every
compare arm rejects).  Key entry (resRef 8 bytes @0, nResType WORD
@0x12), MOSAICHEADER (w/h/xt/yt/ts WORDs @8..0x10), tile bytes,
offset dwords and the double buffer are plain blks in fixed order so
both sides' bump addresses match; returns 'u32' compares the raw
pointer values.

Sets: the equal bounds edge (nTile == xTiles*yTiles -> NULL), an
unsigned-large nTile (0xffff), plain tiles 0 and 3, the full
cache-hit return, the miss blit with cache refresh, a clamped blit
(12x12 header, tile 3 of 2x2: width/height clamp to 4), and the
cached-tile-mismatch arm (resref + type match, cached tile differs).
"""

from pathlib import Path

import struct

CASE = {
    'name': 'CResMosaic::GetTileData',
    'short': 'CResMosaic::GetTileData',
    'exe': 0x7803A0,
    'ours': ('map', '?GetTileData@CResMosaic@@QAEPAEIH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x68,
    'members': ('m_pDimmKeyTableEntry', 'm_pHeader', 'm_pTileData',
                'm_pOffsets'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6D8,      # exe g_pChitin
              'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
              'sds_orig': 0x7950F0,         # CVideo::SetDoubleSizeData
              'sds_ours': ('map', '?SetDoubleSizeData@CVideo@@QAEXI@Z'),
              'opassign_orig': 0x78AC30,    # CResRef::operator=(const CResRef&)
              'opassign_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z')},
    'returns': 'u32',
}

CV_OFF = 0x7EA          # CChitin::cVideo, exe-side (asserted live for ours)
CACHE_RESREF = 0x114    # cVideo.field_114 (asserted live for ours)
CACHE_TYPE = 0x11C      # cVideo.field_11C
CACHE_TILE = 0x11E      # cVideo.field_11E
CACHE_DBL = 0x122       # cVideo.m_doubleSizeData
KEY_TYPE = 0x12         # CDimmKeyTableEntry.nResType


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    key = blk_alloc(0x18)
    hdr = blk_alloc(0x20)
    tiles = blk_alloc(0x100)
    offs = blk_alloc(0x10)
    dbl = blk_alloc(0x400)
    chitin = blk_alloc(0x960)
    this = blk_alloc(CASE['this_size'])
    a0 = blk_alloc(4)
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nTile', a0, 4, 'val'), ('bDouble', a1, 4, 'val')])

    nt = inp['nTile']
    rr = inp['resref']
    m.uc.mem_write(key, rr)
    m.uc.mem_write(key + KEY_TYPE, struct.pack('<H', inp['rtype']))
    h = inp['hdr']
    m.uc.mem_write(hdr + 8, struct.pack('<HHHHH', h['w'], h['hh'],
                                        h['xt'], h['yt'], h['ts']))
    for i, o in enumerate(inp['offs']):
        m.uc.mem_write(offs + 4 * i, struct.pack('<I', o))
    m.uc.mem_write(tiles, bytes((0x10 + i) & 0xFF for i in range(0x100)))

    if side == 'orig':
        cv_off = CV_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cv_off = layout.nested_offset(pdb, 'CChitin', ('cVideo',))
        assert cv_off == CV_OFF, f'CChitin::cVideo drift {cv_off:#x}'
        for nm, ex in (('field_114', CACHE_RESREF),
                       ('field_11C', CACHE_TYPE),
                       ('field_11E', CACHE_TILE),
                       ('m_doubleSizeData', CACHE_DBL)):
            live = layout.nested_offset(pdb, 'CVideo', (nm,))
            assert live == ex, f'CVideo::{nm} drift {live:#x}'

    # g_pChitin -> chitin_base = blk - cv_off, so every [chitin+0x8fe..0x90c]
    # access lands inside the planted blk.
    gaddr = addrs['chitin_orig'] if side == 'orig' else addrs['chitin_ours']
    m.uc.mem_write(gaddr, struct.pack('<I', chitin - cv_off))

    # cache plants: hit sets plant an exact match; miss sets plant stale
    # values so each compare arm rejects (set8 matches resref+type but not
    # the cached tile via inp['ctile']).  [chitin_base + cv_off + X] is
    # blk + X, so the cv_off cancels: the cache fields sit at those blk
    # offsets on both sides.
    hit = inp['hit']
    m.uc.mem_write(chitin + CACHE_RESREF, rr if hit else bytes(8))
    m.uc.mem_write(chitin + CACHE_TYPE,
                   struct.pack('<H', inp['rtype'] if hit else 0))
    m.uc.mem_write(chitin + CACHE_TILE,
                   struct.pack('<I', inp['ctile']))
    m.uc.mem_write(chitin + CACHE_DBL, struct.pack('<I', dbl))

    off = ctx['off'][side]
    m.set_this(off['m_pDimmKeyTableEntry'], struct.pack('<I', key))
    m.set_this(off['m_pHeader'], struct.pack('<I', hdr))
    m.set_this(off['m_pTileData'], struct.pack('<I', tiles))
    m.set_this(off['m_pOffsets'], struct.pack('<I', offs))
    m.set_arg('nTile', 0, struct.pack('<I', nt))
    m.set_arg('bDouble', 0, struct.pack('<I', inp['dbl']))

    # -- compared both sides --
    sds = addrs['sds_orig'] if side == 'orig' else addrs['sds_ours']
    m.add_stub({'name': 'CVideo::SetDoubleSizeData', 'kind': 'code',
                'addr': sds, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'inline_ok': True, 'default': {'ret': 0}})
    opa = addrs['opassign_orig'] if side == 'orig' else addrs['opassign_ours']
    m.add_stub({'name': 'CResRef::operator=', 'kind': 'code',
                'addr': opa, 'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'action': 'copy_ecx2', 'inline_ok': True})
    return m


H0 = dict(w=16, hh=16, xt=2, yt=2, ts=8)
RR = b'MOSI0001'


def _s(nTile, dbl=0, hit=0, hdr=H0, offs=(0, 64, 128, 192), rtype=0x6F0,
       ctile=None):
    if ctile is None:
        ctile = nTile if hit else 0xDEAD
    return dict(nTile=nTile, dbl=dbl, hit=hit, hdr=hdr, offs=list(offs),
                resref=RR, rtype=rtype, ctile=ctile)


SETS = {
    'set1-oob-eq':     _s(4),
    'set2-oob-gt':     _s(0xFFFF, dbl=1),
    'set3-plain0':     _s(0),
    'set4-plain3':     _s(3),
    'set5-hit':        _s(2, dbl=1, hit=1),
    'set6-miss-blit':  _s(2, dbl=1),
    'set7-clamp':      _s(3, dbl=1, hdr=dict(w=12, hh=12, xt=2, yt=2, ts=8)),
    'set8-tilediff':   _s(2, dbl=1, hit=1, ctile=1),
}
