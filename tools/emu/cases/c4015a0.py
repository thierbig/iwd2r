"""CResItem::~CResItem (exe 0x4015A0).

The destructor: nothing of its own but the jump to the base destructor, CRes::~CRes, on
the same object. The base is stubbed (its own row, c77e2f0); which one is called, once,
and every other store to the object are compared.

The original:

  0x4015A0  mov [ecx],0x8475f8
  0x4015A6  jmp 0x77e2f0
"""

CASE = {
    'name': 'CResItem::~CResItem',
    'short': 'CResItem::~CResItem',
    'exe': 0x4015A0,
    'ours': ('map', '??1CResItem@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CResItem',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'vtbl': True,
    'stubs': (('CRes::~CRes', 'base', 0),),
    'extra': {
        'base_orig': 0x77E2F0,
        'base_ours': ('map', '??1CRes@@UAE@XZ'),
        'vtbl_orig': 0x8475F8,
        'vtbl_ours': ('map', '??_7CResItem@@6B@'),
    },
    'returns': 'void',
}

SETS = {
    'dirty': {},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
