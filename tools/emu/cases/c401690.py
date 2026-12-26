"""CResItem::GetAbilityEffectNo (exe 0x401690).

The number of effects of ability n (the WORD at +0x1E of its 0x38 bytes, zero-extended);
0 before the parse or outside the ability count at +0x68 of the header.

The original:

  0x401690  mov eax,[ecx+0x5c]
  0x401693  test eax,eax
  0x401695  je 0x4016c6
  0x401697  mov eax,[esp+0x4]
  0x40169B  test eax,eax
  0x40169D  jl 0x4016c6
  0x40169F  mov edx,[ecx+0x58]
  0x4016A2  push esi
  0x4016A3  xor esi,esi
  0x4016A5  mov si,word [edx+0x68]
  0x4016A9  cmp eax,esi
  0x4016AB  pop esi
  0x4016AC  jge 0x4016c6
  0x4016AE  lea edx,[eax*8+0x0]
  0x4016B5  sub edx,eax
  0x4016B7  mov eax,[ecx+0x50]
  0x4016BA  xor ecx,ecx
  0x4016BC  mov cx,word [eax+edx*8+0x1e]
  0x4016C1  mov eax,ecx
  0x4016C3  ret 0x4
  0x4016C6  xor eax,eax
  0x4016C8  ret 0x4
"""

CASE = {
    'name': 'CResItem::GetAbilityEffectNo',
    'short': 'CResItem::GetAbilityEffectNo',
    'exe': 0x401690,
    'ours': ('map', '?GetAbilityEffectNo@CResItem@@QAEHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'first': {'mem': {'m_bParsed': 1,
                      'm_pHeader': '@hdr',
                      'm_pAbilities': '@abil',
                      'm_pEffects': 273},
              'blk': {'hdr': {100: ('I', 119), 104: ('H', 2), 106: ('I', 65535)},
                      'abil': {30: ('H', 4), 32: ('H', 9), 86: ('H', 32773), 88: ('H', 9)}},
              'args': [0]},
    'second': {'mem': {'m_bParsed': 1,
                       'm_pHeader': '@hdr',
                       'm_pAbilities': '@abil',
                       'm_pEffects': 273},
               'blk': {'hdr': {100: ('I', 119), 104: ('H', 2), 106: ('I', 65535)},
                       'abil': {30: ('H', 4), 32: ('H', 9), 86: ('H', 32773), 88: ('H', 9)}},
               'args': [1]},
    'past-end': {'mem': {'m_bParsed': 1,
                         'm_pHeader': '@hdr',
                         'm_pAbilities': '@abil',
                         'm_pEffects': 273},
                 'blk': {'hdr': {100: ('I', 119), 104: ('H', 2), 106: ('I', 65535)},
                         'abil': {30: ('H', 4), 32: ('H', 9), 86: ('H', 32773), 88: ('H', 9)}},
                 'args': [2]},
    'negative': {'mem': {'m_bParsed': 1,
                         'm_pHeader': '@hdr',
                         'm_pAbilities': '@abil',
                         'm_pEffects': 273},
                 'blk': {'hdr': {100: ('I', 119), 104: ('H', 2), 106: ('I', 65535)},
                         'abil': {30: ('H', 4), 32: ('H', 9), 86: ('H', 32773), 88: ('H', 9)}},
                 'args': [4294967295]},
    'no-abilities': {'mem': {'m_bParsed': 1,
                             'm_pHeader': '@hdr',
                             'm_pAbilities': '@abil',
                             'm_pEffects': 273},
                     'blk': {'hdr': {100: ('I', 119), 104: ('H', 0), 106: ('I', 65535)},
                             'abil': {30: ('H', 4), 32: ('H', 9), 86: ('H', 32773), 88: ('H', 9)}},
                     'args': [0]},
    'count-high-bit': {'mem': {'m_bParsed': 1,
                               'm_pHeader': '@hdr',
                               'm_pAbilities': '@abil',
                               'm_pEffects': 273},
                       'blk': {'hdr': {100: ('I', 119), 104: ('H', 32768), 106: ('I', 65535)},
                               'abil': {30: ('H', 4),
                                        32: ('H', 9),
                                        86: ('H', 32773),
                                        88: ('H', 9)}},
                       'args': [1]},
    'not-parsed': {'mem': {'m_bParsed': 0,
                           'm_pHeader': '@hdr',
                           'm_pAbilities': '@abil',
                           'm_pEffects': 273},
                   'blk': {'hdr': {100: ('I', 119), 104: ('H', 2), 106: ('I', 65535)},
                           'abil': {30: ('H', 4), 32: ('H', 9), 86: ('H', 32773), 88: ('H', 9)}},
                   'args': [0]},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
