"""Differential case for CGameAIArea::~CGameAIArea (exe 0x45E2D0;
evidence docs/evidence/45E2D0.md).

  45e2d0  jmp 0x44d160

The derived class adds nothing, so the exe jumps straight to the base
destructor.  Ours stores its own vtable pointer first, which the vptr lane
leaves out.
"""

CASE = {
    'name': 'CGameAIArea::~CGameAIArea',
    'short': 'CGameAIArea::~CGameAIArea',
    'exe': 0x45E2D0,
    'ours': ('map', '??1CGameAIArea@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIArea',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x44D160,
        'callee_ours': ('map', '??1CGameAIBase@@UAE@XZ'),
    },
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx), seed=inp['seed'])
    accessor.poke(m, m.this_addr, bytes(4))
    accessor.stub(m, 'CGameAIBase::~CGameAIBase', addrs['callee_' + side])
    return m


SETS = {
    'a': {'seed': 1},
    'b': {'seed': 2},
}
