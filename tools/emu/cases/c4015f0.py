"""CResItem::GetAbility (exe 0x4015F0).

Ability n of an item, 0x38 bytes each; NULL before the parse, for a negative n, or when n is
not below the header's WORD count at +0x68.

The original:

  0x4015F0  mov eax,[ecx+0x5c]
  0x4015F3  test eax,eax
  0x4015F5  je 0x401620
  0x4015F7  mov eax,[esp+0x4]
  0x4015FB  test eax,eax
  0x4015FD  jl 0x401620
  0x4015FF  mov edx,[ecx+0x58]
  0x401602  push esi
  0x401603  xor esi,esi
  0x401605  mov si,word [edx+0x68]
  0x401609  cmp eax,esi
  0x40160B  pop esi
  0x40160C  jge 0x401620
  0x40160E  lea edx,[eax*8+0x0]
  0x401615  sub edx,eax
  0x401617  mov eax,[ecx+0x50]
  0x40161A  lea eax,[eax+edx*8]
  0x40161D  ret 0x4
"""

CASE = {
    'name': 'CResItem::GetAbility',
    'short': 'CResItem::GetAbility',
    'exe': 0x4015F0,
    'ours': ('map', '?GetAbility@CResItem@@QAEPAUItem_ability_st@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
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
