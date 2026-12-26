"""CResUI::GetControlNo (exe 0x401520).

The number of controls of panel n (the WORD at +0xE, zero-extended); 0 before the parse or
when n is not below the panel count (unsigned).
The exe adds the header's panel offset (+0x10) each time; ours reads m_pPanels, which Demand
(0x401400) sets to the same address.

The original:

  0x401520  mov eax,[ecx+0x5c]
  0x401523  test eax,eax
  0x401525  jne 0x40152c
  0x401527  xor eax,eax
  0x401529  ret 0x4
  0x40152C  mov eax,[ecx+0x50]
  0x40152F  mov ecx,[esp+0x4]
  0x401533  cmp ecx,[eax+0x8]
  0x401536  jb 0x40153d
  0x401538  xor eax,eax
  0x40153A  ret 0x4
  0x40153D  lea edx,[ecx*8+0x0]
  0x401544  sub edx,ecx
  0x401546  xor ecx,ecx
  0x401548  mov ecx,[eax+0x10]
  0x40154B  lea edx,[ecx+edx*4]
  0x40154E  xor ecx,ecx
  0x401550  mov cx,word [edx+eax*1+0xe]
  0x401555  mov eax,ecx
  0x401557  ret 0x4
"""

CASE = {
    'name': 'CResUI::GetControlNo',
    'short': 'CResUI::GetControlNo',
    'exe': 0x401520,
    'ours': ('map', '?GetControlNo@CResUI@@QAEHI@Z'),
    'convention': 'thiscall',
    'this_class': 'CResUI',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'first': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr', 'm_pPanels': ('@hdr', 32)},
              'blk': {'hdr': {8: ('I', 3),
                              12: ('I', 144),
                              16: ('I', 32),
                              46: ('H', 11),
                              74: ('H', 22),
                              102: ('H', 32819),
                              130: ('H', 44)}},
              'args': [0]},
    'second': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr', 'm_pPanels': ('@hdr', 32)},
               'blk': {'hdr': {8: ('I', 3),
                               12: ('I', 144),
                               16: ('I', 32),
                               46: ('H', 11),
                               74: ('H', 22),
                               102: ('H', 32819),
                               130: ('H', 44)}},
               'args': [1]},
    'last': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr', 'm_pPanels': ('@hdr', 32)},
             'blk': {'hdr': {8: ('I', 3),
                             12: ('I', 144),
                             16: ('I', 32),
                             46: ('H', 11),
                             74: ('H', 22),
                             102: ('H', 32819),
                             130: ('H', 44)}},
             'args': [2]},
    'past-end': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr', 'm_pPanels': ('@hdr', 32)},
                 'blk': {'hdr': {8: ('I', 3),
                                 12: ('I', 144),
                                 16: ('I', 32),
                                 46: ('H', 11),
                                 74: ('H', 22),
                                 102: ('H', 32819),
                                 130: ('H', 44)}},
                 'args': [3]},
    'negative': {'mem': {'m_bParsed': 1, 'm_pHeader': '@hdr', 'm_pPanels': ('@hdr', 32)},
                 'blk': {'hdr': {8: ('I', 3),
                                 12: ('I', 144),
                                 16: ('I', 32),
                                 46: ('H', 11),
                                 74: ('H', 22),
                                 102: ('H', 32819),
                                 130: ('H', 44)}},
                 'args': [4294967295]},
    'not-parsed': {'mem': {'m_bParsed': 0, 'm_pHeader': '@hdr', 'm_pPanels': ('@hdr', 32)},
                   'blk': {'hdr': {8: ('I', 3),
                                   12: ('I', 144),
                                   16: ('I', 32),
                                   46: ('H', 11),
                                   74: ('H', 22),
                                   102: ('H', 32819),
                                   130: ('H', 44)}},
                   'args': [0]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
