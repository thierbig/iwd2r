"""0x7805D0 CResMosaic::Parse(this, pData) -> BOOL -- lay out the three
MOS sub-blocks from the MOSAICHEADER and mark the resource parsed.

exe decode (0x7805d0 listing, this=ecx, pData=[esp+4], ret 4):
pData NULL -> return [ecx+0x60] (the CURRENT m_bParsed) 0x7805d8 --
controller-ruled kept divergence (c4022e0 precedent; ours returns
FALSE), NOT driven here.  m_pHeader [ecx+0x50] = pData 0x7805de; dword
[pData] vs 0x20534f4d ("MOS ") 0x7805e3, dword [pData+4] vs
0x20203156 ("V1  ") 0x7805f0, each failure xor eax/ret 4.  Then
edx = [pData+0x14] (nPaletteOffset) + pData 0x7805fe-603 ->
m_pPalettes [ecx+0x54] 0x780609; esi = WORD [pData+0xe] * WORD
[pData+0xc] (imul 0x780614) << 0xa 0x780617 -> m_pOffsets [ecx+0x5c]
0x780620 (palettes + xy*0x400: one 256-entry RGBQUAD palette per
tile); xy recomputed 0x780623-2b, m_pTileData [ecx+0x58] = lea
[edx + esi*4] 0x78062f-33 (offsets + xy*4); m_bParsed [ecx+0x60] = 1
0x780636-3b, ret 4 0x78063e (end 0x780641).  Pure function: no calls,
no reads past the 0x16-byte header, all three sub-block pointers are
pure address arithmetic (the blocks are never dereferenced here).

Ours (map ?Parse@CResMosaic@@QAEHPAX@Z 0x6f0a50, src/CResMosaic.cpp)
writes the same five fields in the same order; its two memcmps of the
4-byte literals fold to the same dword compares at -O2 (this case
proves that: no stubs exist for memcmp, so any real call would fault).
The multiplication chain ours-side is unsigned (sizeof products),
so the 16-bit read + 32-bit wrap arithmetic is defined and bit-equal
to the exe's movzx/imul/shl/lea.

Fixture: one 0x18-byte header blk (full MOSAICHEADER pack, nFileType/
nFileVersion/nWidth/nHeight/nXTiles/nYTiles/nTileSize/pad/nPaletteOffset)
and the zeroed this; m_bParsed presets 0 via the ctor state.  The
m_pPalettes/m_pOffsets/m_pTileData lanes carry the whole address
arithmetic comparison; returns 'u32' compares eax raw.

Sets: bad magic (ver ok, -> m_pHeader written, return 0), bad version,
a valid 4x7 grid with a non-zero palette offset, the 0x0 degenerate
grid (all three pointers = pData + nPaletteOffset), and the full-16-bit
0xffff x 0xffff grid whose intermediate products wrap 32 bits.
"""

import struct

CASE = {
    'name': 'CResMosaic::Parse',
    'short': 'CResMosaic::Parse',
    'exe': 0x7805D0,
    'ours': ('map', '?Parse@CResMosaic@@QAEHPAX@Z'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x68,
    'members': ('m_pHeader', 'm_pPalettes', 'm_pTileData', 'm_pOffsets',
                'm_bParsed'),
    'field_mapped': True,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    data = blk_alloc(0x18)
    this = blk_alloc(CASE['this_size'])
    a0 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', a0, 4, 'val')])

    h = inp['hdr']
    m.uc.mem_write(data, struct.pack('<IIHHHHHBB2xI',
                                     h['magic'], h['ver'], h['w'], h['hh'],
                                     h['xt'], h['yt'], h['ts'], 0, 0,
                                     h['paloff']))
    m.set_arg('pData', 0, struct.pack('<I', data))
    return m


def _s(magic=0x20534F4D, ver=0x20203156, w=640, hh=480, xt=2, yt=2, ts=32,
       paloff=0x1C):
    return dict(hdr=dict(magic=magic, ver=ver, w=w, hh=hh, xt=xt, yt=yt,
                         ts=ts, paloff=paloff))


SETS = {
    'set1-badmagic': _s(magic=0x20745354),
    'set2-badver':   _s(ver=0x20203256),
    'set3-ok':       _s(xt=4, yt=7, paloff=0x40),
    'set4-zero':     _s(xt=0, yt=0, paloff=0x18),
    'set5-wrap':     _s(xt=0xFFFF, yt=0xFFFF, paloff=0x14),
}
