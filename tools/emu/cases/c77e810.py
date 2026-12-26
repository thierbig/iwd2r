"""CResWave::GetWaveFormatPtr (exe 0x77E810).

The wave format once the sound is parsed, otherwise NULL.

The original:

  0x77E810  mov eax,[ecx+0x54]
  0x77E813  test eax,eax
  0x77E815  je 0x77e81b
  0x77E817  mov eax,[ecx+0x64]
  0x77E81A  ret
  0x77E81B  xor eax,eax
  0x77E81D  ret
"""

CASE = {
    'name': 'CResWave::GetWaveFormatPtr',
    'short': 'CResWave::GetWaveFormatPtr',
    'exe': 0x77E810,
    'ours': ('map', '?GetWaveFormatPtr@CResWave@@QAEPAUWAVEFORMATEX@@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'parsed': {'mem': {'m_bParsed': 1, 'm_pWaveFormatEx': 305419896, 'm_pWaveData': 572662306}},
    'not-parsed': {'mem': {'m_bParsed': 0, 'm_pWaveFormatEx': 305419896, 'm_pWaveData': 572662306}},
    'flag-other': {'mem': {'m_bParsed': 256,
                           'm_pWaveFormatEx': 305419896,
                           'm_pWaveData': 572662306}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
