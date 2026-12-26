"""CResArea::~CResArea (exe 0x402520).

The destructor: nothing of its own but the jump to the base destructor, CRes::~CRes, on
the same object. The base is stubbed (its own row, c77e2f0); which one is called, once,
and every other store to the object are compared.

The original:

  0x402520  mov [ecx],0x847688
  0x402526  jmp 0x77e2f0
"""

CASE = {
    'name': 'CResArea::~CResArea',
    'short': 'CResArea::~CResArea',
    'exe': 0x402520,
    'ours': ('map', '??1CResArea@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResArea',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::~CRes', 'base', 0),),
    'extra': {
        'base_orig': 0x77E2F0,
        'base_ours': ('map', '??1CRes@@UAE@XZ'),
        'vtbl_orig': 0x847688,
        'vtbl_ours': ('map', '??_7CResArea@@6B@'),
    },
    'returns': 'void',
}

SETS = {
    'dirty': {},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
