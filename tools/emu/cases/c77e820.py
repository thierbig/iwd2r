"""CResWave::GetWaveSize (exe 0x77E820).

The uncompressed size once the sound is parsed, otherwise 0; the compressed size is the
next member.

The original:

  0x77E820  mov eax,[ecx+0x54]
  0x77E823  test eax,eax
  0x77E825  je 0x77e82b
  0x77E827  mov eax,[ecx+0x58]
  0x77E82A  ret
  0x77E82B  xor eax,eax
  0x77E82D  ret
"""

CASE = {
    'name': 'CResWave::GetWaveSize',
    'short': 'CResWave::GetWaveSize',
    'exe': 0x77E820,
    'ours': ('map', '?GetWaveSize@CResWave@@QAEIXZ'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}

SETS = {
    'parsed': {'mem': {'m_bParsed': 1, 'm_nWaveNormalSize': 528948, 'm_nWaveCompressedSize': 273}},
    'not-parsed': {'mem': {'m_bParsed': 0,
                           'm_nWaveNormalSize': 528948,
                           'm_nWaveCompressedSize': 273}},
    'flag-other': {'mem': {'m_bParsed': 256,
                           'm_nWaveNormalSize': 528948,
                           'm_nWaveCompressedSize': 273}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
