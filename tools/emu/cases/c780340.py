"""CResMosaic::GetMosaicHeight (exe 0x780340).

The height in pixels (WORD at +0xA of the MOS header), twice that for the doubled view.

The original:

  0x780340  mov eax,[esp+0x4]
  0x780344  test eax,eax
  0x780346  je 0x780358
  0x780348  mov eax,[ecx+0x50]
  0x78034B  xor ecx,ecx
  0x78034D  mov cx,word [eax+0xa]
  0x780351  mov eax,ecx
  0x780353  shl eax,1
  0x780355  ret 0x4
  0x780358  mov edx,[ecx+0x50]
  0x78035B  mov ax,word [edx+0xa]
  0x78035F  ret 0x4
"""

CASE = {
    'name': 'CResMosaic::GetMosaicHeight',
    'short': 'CResMosaic::GetMosaicHeight',
    'exe': 0x780340,
    'ours': ('map', '?GetMosaicHeight@CResMosaic@@QAEGH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}

SETS = {
    'plain': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
              'blk': {'hdr': {8: ('H', 640),
                              10: ('H', 480),
                              12: ('H', 10),
                              14: ('H', 8),
                              16: ('H', 64)},
                      'pal': {}},
              'args': [0]},
    'double': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
               'blk': {'hdr': {8: ('H', 640),
                               10: ('H', 480),
                               12: ('H', 10),
                               14: ('H', 8),
                               16: ('H', 64)},
                       'pal': {}},
               'args': [1]},
    'flag-other': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                   'blk': {'hdr': {8: ('H', 640),
                                   10: ('H', 480),
                                   12: ('H', 10),
                                   14: ('H', 8),
                                   16: ('H', 64)},
                           'pal': {}},
                   'args': [256]},
    'double-wraps': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                     'blk': {'hdr': {8: ('H', 32769),
                                     10: ('H', 36866),
                                     12: ('H', 10),
                                     14: ('H', 8),
                                     16: ('H', 64)},
                             'pal': {}},
                     'args': [1]},
    'plain-high': {'mem': {'m_pHeader': '@hdr', 'm_pPalettes': '@pal'},
                   'blk': {'hdr': {8: ('H', 65535),
                                   10: ('H', 65534),
                                   12: ('H', 10),
                                   14: ('H', 8),
                                   16: ('H', 64)},
                           'pal': {}},
                   'args': [0]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
