"""CResWED::~CResWED (exe 0x4010F0).

The destructor: nothing of its own but the jump to the base destructor, CRes::~CRes, on
the same object. The base is stubbed (its own row, c77e2f0); which one is called, once,
and every other store to the object are compared.
This one also clears its flag and five pointers first.

The original:

  0x4010F0  xor eax,eax
  0x4010F2  mov [ecx],0x8475b0
  0x4010F8  mov [ecx+0x68],eax
  0x4010FB  mov [ecx+0x50],eax
  0x4010FE  mov [ecx+0x54],eax
  0x401101  mov [ecx+0x58],eax
  0x401104  mov [ecx+0x60],eax
  0x401107  mov [ecx+0x64],eax
  0x40110A  jmp 0x77e2f0
"""

CASE = {
    'name': 'CResWED::~CResWED',
    'short': 'CResWED::~CResWED',
    'exe': 0x4010F0,
    'ours': ('map', '??1CResWED@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResWED',
    'this_size': 0x6c,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::~CRes', 'base', 0),),
    'watch': (('m_bParsed', 4), ('m_pHeader', 4), ('m_pLayers', 4), ('m_pPolyHeader', 4),
              ('m_pPolyList', 4), ('m_pPolyPoints', 4), ('m_pScreenSectionList', 4)),
    'extra': {
        'base_orig': 0x77E2F0,
        'base_ours': ('map', '??1CRes@@UAE@XZ'),
        'vtbl_orig': 0x8475B0,
        'vtbl_ours': ('map', '??_7CResWED@@6B@'),
    },
    'returns': 'void',
}

SETS = {
    'dirty': {},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
