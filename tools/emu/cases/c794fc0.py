"""Case 0x794FC0 CVideo::CVideo.

exe (iwd2.exe 0x794FC0, __thiscall, returns this):
  straight-line member init: this+8 cVidBlitter sub-ctor call 0x7B6780;
  this+0x114 CResRef default ctor call 0x78A960 (zero 8 bytes, ret eax);
  byte/word/dword zero stores for m_bFullscreen 0x163, m_pDirectDraw 0x142,
  m_pDirectDraw2 0x146, m_pDirectDrawClipper 0x14A, m_nBpp 0x10 @0,
  m_nNextBpp 0x10 @2, m_bSupports16/24/32bpp @4/5/6, m_bExclusiveMode
  0x162, m_dwMipMapCount16/24/32 @0x108/10C/110, m_pVidModes[0..3]
  @0x14E-15A, m_pCurrentVidMode 0x15E, m_hDC 0x12A, m_hGLRC 0x12E,
  m_bIs3dAccelerated 0x132, field_136 = 0x1908, field_13A/13E, then
  this+0x114 operator=(const char*) call 0x78AD40 with a dead &temp push
  + push .rdata "" (0x8C5CF8) -- the callee reads only the literal
  ([esp+0xc] after its own pushes), zero-fills this and copies "";
  field_11C = 0xFFFF @0x11C, field_11E/m_doubleSizeData/
  m_doubleSizeDataSize zeros @0x11E/122/126.  No global reads, no input.

ours (CVideo::CVideo 0x825B00):
  same shape and same order.  Documented deltas (write granularity only,
  final state equal):
    * mov dword [edi],0x100010 sets m_nBpp+m_nNextBpp in ONE store where
      the exe uses two word stores (0x794FF9/0x794FFE).
    * mov word [edi+4],0 + byte [edi+6],0 vs exe's three byte stores.
    * mov word [edi+0x162],0 covers m_bExclusiveMode AND m_bFullscreen in
      one store where the exe has two byte stores (0x79500D/0x794FE1).
  ours builds with a stack cookie (reads its own .data, self-consistent).
  callees through ILT thunks: 0x401E74 -> ??0CVidBlitter@@QAE@XZ (0x81B1A0),
  0x40E435 -> ??0CResRef@@QAE@XZ (0x6F0AD0), 0x407347 ->
  ??4CResRef@@QAE?AV0@PBD@Z (0x6F0BD0); same dead &temp + "" push.

Stubs: only the cVidBlitter ctor, no-op on both sides at the real entries
(it stores image-specific constants, e.g. exe 0x7B67E0 -- out-of-scope
callee, abstraction documented here).  The two CResRef callees run REAL on
both sides.
"""

from pathlib import Path

CASE = {
    'name': 'CVideo::CVideo',
    'short': 'CVideo::CVideo',
    'exe': 0x794FC0,
    'ours': 'CVideo::CVideo',
    'convention': 'thiscall',
    'this_class': 'CVideo',
    'this_size': 0x400,
    'members': ('m_nBpp', 'm_nNextBpp', 'm_bSupports16bpp', 'm_bSupports24bpp',
                'm_bSupports32bpp', 'm_dwMipMapCount16', 'm_dwMipMapCount24',
                'm_dwMipMapCount32', 'field_114', 'field_11C', 'field_11E',
                'm_doubleSizeData', 'm_doubleSizeDataSize', 'm_hDC', 'm_hGLRC',
                'm_bIs3dAccelerated', 'field_136', 'field_13A', 'field_13E',
                'm_pDirectDraw', 'm_pDirectDraw2', 'm_pDirectDrawClipper',
                'm_pVidModes', 'm_pCurrentVidMode', 'm_bExclusiveMode',
                'm_bFullscreen'),
    'field_mapped': True,
    'pdb_sizeof': 360,
    'returns': 'void',
    'extra': {
        'vidblitter': 0x7B6780,
        'vidblitter_ours': ('map', '??0CVidBlitter@@QAE@XZ'),
    },
}

SETS = {
    'default': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x400)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # cVidBlitter sub-object ctor: no-op on both sides (see docstring).
    m.add_stub({'name': 'CVidBlitter::CVidBlitter', 'kind': 'code',
                'addr': a('vidblitter'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': []})
    return m
