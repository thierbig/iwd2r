"""CResMosaic::CResMosaic (exe 0x780240).

The constructor: the base constructor on the same object, the class's own vtable, and
the members below; EAX is `this`. The base (CRes::CRes) is stubbed, the object is
dirty beforehand, so a member left out keeps its garbage.
field_18 = 1 marks a resource that CRes::Demand may have to uncompress.

The original:

  0x780240  push esi
  0x780241  mov esi,ecx
  0x780243  call 0x77e250
  0x780248  xor eax,eax
  0x78024A  mov [esi],0x85db48
  0x780250  mov [esi+0x60],eax
  0x780253  mov [esi+0x58],eax
  0x780256  mov [esi+0x50],eax
  0x780259  mov [esi+0x54],eax
  0x78025C  mov [esi+0x5c],eax
  0x78025F  mov [esi+0x18],0x1
  0x780266  mov eax,esi
  0x780268  pop esi
  0x780269  ret
"""

CASE = {
    'name': 'CResMosaic::CResMosaic',
    'short': 'CResMosaic::CResMosaic',
    'exe': 0x780240,
    'ours': ('map', '??0CResMosaic@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResMosaic',
    'this_size': 0x64,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::CRes', 'base', 0),),
    'watch': (('field_18', 4), ('m_pHeader', 4), ('m_pPalettes', 4), ('m_pTileData', 4),
              ('m_pOffsets', 4), ('m_bParsed', 4)),
    'extra': {
        'base_orig': 0x77E250,
        'base_ours': ('map', '??0CRes@@QAE@XZ'),
        'vtbl_orig': 0x85DB48,
        'vtbl_ours': ('map', '??_7CResMosaic@@6B@'),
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
