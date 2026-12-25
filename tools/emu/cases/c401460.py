"""CResUI::GetPanel (exe 0x401460).

Panel n of a CHU file, 0x1C bytes each; NULL before the parse or when n is not below the
panel count (unsigned).
The exe adds the header's panel offset (+0x10) each time; ours reads m_pPanels, which Demand
(0x401400) sets to the same address.

The original:

  0x401460  mov eax,[ecx+0x5c]
  0x401463  test eax,eax
  0x401465  jne 0x40146c
  0x401467  xor eax,eax
  0x401469  ret 0x4
  0x40146C  mov ecx,[ecx+0x50]
  0x40146F  mov eax,[esp+0x4]
  0x401473  cmp eax,[ecx+0x8]
  0x401476  jb 0x40147d
  0x401478  xor eax,eax
  0x40147A  ret 0x4
  0x40147D  lea edx,[eax*8+0x0]
  0x401484  sub edx,eax
  0x401486  mov eax,[ecx+0x10]
  0x401489  lea eax,[eax+edx*4]
  0x40148C  add eax,ecx
  0x40148E  ret 0x4
"""

CASE = {
    'name': 'CResUI::GetPanel',
    'short': 'CResUI::GetPanel',
    'exe': 0x401460,
    'ours': ('map', '?GetPanel@CResUI@@QAEPAUUI_PanelHeader_st@@I@Z'),
    'convention': 'thiscall',
    'this_class': 'CResUI',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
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
