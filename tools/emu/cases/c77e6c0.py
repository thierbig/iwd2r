"""CResWave::CResWave (exe 0x77E6C0).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.

The original:

  0x77E6C0  push esi
  0x77E6C1  mov esi,ecx
  0x77E6C3  call 0x77e250
  0x77E6C8  xor eax,eax
  0x77E6CA  mov [esi],0x85da94
  0x77E6D0  mov [esi+0x54],eax
  0x77E6D3  mov [esi+0x50],eax
  0x77E6D6  mov [esi+0x58],eax
  0x77E6D9  mov [esi+0x5c],eax
  0x77E6DC  mov [esi+0x60],eax
  0x77E6DF  mov [esi+0x64],eax
  0x77E6E2  mov eax,esi
  0x77E6E4  pop esi
  0x77E6E5  ret
"""

CASE = {
    'name': 'CResWave::CResWave',
    'short': 'CResWave::CResWave',
    'exe': 0x77E6C0,
    'ours': ('map', '??0CResWave@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResWave',
    'this_size': 0x68,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('m_bCompressed', 4), ('m_bParsed', 4), ('m_nWaveNormalSize', 4),
              ('m_nWaveCompressedSize', 4), ('m_pWaveData', 4), ('m_pWaveFormatEx', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x85DA94,
        'vtbl_ours': ('map', '??_7CResWave@@6B@'),
    },
    'returns': 'ptr',
}

SETS = {
    'dirty-a5': {},
    'dirty-ff': {'raw': b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'
                        b'\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff'},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
