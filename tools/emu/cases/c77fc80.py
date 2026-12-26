"""CResCellHeader::CResCellHeader (exe 0x77FC80).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.
m_bParsing sits at +0x76 in the exe and +0x78 in ours, so `this` goes through the field map.

The original:

  0x77FC80  push esi
  0x77FC81  mov esi,ecx
  0x77FC83  call 0x77e250
  0x77FC88  xor eax,eax
  0x77FC8A  mov [esi],0x85db24
  0x77FC90  mov [esi+0x50],eax
  0x77FC93  mov [esi+0x54],eax
  0x77FC96  mov [esi+0x58],eax
  0x77FC99  mov [esi+0x5c],eax
  0x77FC9C  mov [esi+0x60],eax
  0x77FC9F  mov [esi+0x64],eax
  0x77FCA2  mov word [esi+0x68],ax
  0x77FCA6  mov [esi+0x76],eax
  0x77FCA9  mov eax,esi
  0x77FCAB  pop esi
  0x77FCAC  ret
"""

CASE = {
    'name': 'CResCellHeader::CResCellHeader',
    'short': 'CResCellHeader::CResCellHeader',
    'exe': 0x77FC80,
    'ours': ('map', '??0CResCellHeader@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResCellHeader',
    'this_size': 0x80,
    'members': (),
    'field_mapped': True,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('m_bParsed', 4), ('m_pBamHeader', 4), ('m_pBamHeaderCopy', 4), ('m_pFrames', 4),
              ('m_pSequences', 4), ('m_pFrameList', 4), ('m_nFrameListSize', 2), ('m_bParsing', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x85DB24,
        'vtbl_ours': ('map', '??_7CResCellHeader@@6B@'),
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
