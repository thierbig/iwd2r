"""CResMosaic::GetTilePalette (exe 0x780530).

The palette of tile n, 0x400 bytes each; NULL when n is not below columns times rows
(unsigned). The product of two WORDs is 32 bits wide.

The original:

  0x780530  mov eax,[ecx+0x50]
  0x780533  push esi
  0x780534  xor edx,edx
  0x780536  xor esi,esi
  0x780538  mov dx,word [eax+0xe]
  0x78053C  mov si,word [eax+0xc]
  0x780540  imul edx,esi
  0x780543  mov eax,[esp+0x8]
  0x780547  pop esi
  0x780548  cmp eax,edx
  0x78054A  jb 0x780551
  0x78054C  xor eax,eax
  0x78054E  ret 0x4
  0x780551  mov edx,[ecx+0x54]
  0x780554  shl eax,0xa
  0x780557  add eax,edx
  0x780559  ret 0x4
"""

CASE = {
    'name': 'CResMosaic::GetTilePalette',
    'short': 'CResMosaic::GetTilePalette',
    'exe': 0x780530,
    'ours': ('map', '?GetTilePalette@CResMosaic@@QAEPAURGBQUAD@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}

SETS = {
    'first': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
              'blk': {'hdr': {8: ('H', 640),
                              10: ('H', 480),
                              12: ('H', 3),
                              14: ('H', 2),
                              16: ('H', 64)},
                      'pal': {}},
              'args': [0]},
    'last': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
             'blk': {'hdr': {8: ('H', 640),
                             10: ('H', 480),
                             12: ('H', 3),
                             14: ('H', 2),
                             16: ('H', 64)},
                     'pal': {}},
             'args': [5]},
    'past-end': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                 'blk': {'hdr': {8: ('H', 640),
                                 10: ('H', 480),
                                 12: ('H', 3),
                                 14: ('H', 2),
                                 16: ('H', 64)},
                         'pal': {}},
                 'args': [6]},
    'negative': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                 'blk': {'hdr': {8: ('H', 640),
                                 10: ('H', 480),
                                 12: ('H', 3),
                                 14: ('H', 2),
                                 16: ('H', 64)},
                         'pal': {}},
                 'args': [4294967295]},
    'no-tiles': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                 'blk': {'hdr': {8: ('H', 640),
                                 10: ('H', 480),
                                 12: ('H', 0),
                                 14: ('H', 4),
                                 16: ('H', 64)},
                         'pal': {}},
                 'args': [0]},
    'wide-product': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                     'blk': {'hdr': {8: ('H', 640),
                                     10: ('H', 480),
                                     12: ('H', 32768),
                                     14: ('H', 32768),
                                     16: ('H', 64)},
                             'pal': {}},
                     'args': [2]},
    'wide-product-end': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                         'blk': {'hdr': {8: ('H', 640),
                                         10: ('H', 480),
                                         12: ('H', 65535),
                                         14: ('H', 65535),
                                         16: ('H', 64)},
                                 'pal': {}},
                         'args': [4294967295]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
