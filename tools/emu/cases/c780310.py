"""CResMosaic::GetMosaicWidth (exe 0x780310).

The width in pixels (WORD at +8 of the MOS header), twice that for the doubled view. A WORD
comes back: twice 0x8001 is 2.

The original:

  0x780310  mov eax,[esp+0x4]
  0x780314  test eax,eax
  0x780316  je 0x780328
  0x780318  mov eax,[ecx+0x50]
  0x78031B  xor ecx,ecx
  0x78031D  mov cx,word [eax+0x8]
  0x780321  mov eax,ecx
  0x780323  shl eax,1
  0x780325  ret 0x4
  0x780328  mov edx,[ecx+0x50]
  0x78032B  mov ax,word [edx+0x8]
  0x78032F  ret 0x4
"""

CASE = {
    'name': 'CResMosaic::GetMosaicWidth',
    'short': 'CResMosaic::GetMosaicWidth',
    'exe': 0x780310,
    'ours': ('map', '?GetMosaicWidth@CResMosaic@@QAEGH@Z'),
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
