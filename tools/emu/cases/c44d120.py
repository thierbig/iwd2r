"""Differential case for CGameAIBase::CompressTime (exe 0x44D120;
evidence docs/evidence/44D120.md).

  44d120  mov eax,0x88888889
  44d125  mul DWORD PTR [esp+0x4]
  44d129  shr edx,0x3
  44d12c  push edx
  44d12d  call 0x44d4b0
  44d132  mov al,0x1
  44d134  ret 0x4

Passes deltaTime / 15 to CheckTimers (0x88888889 multiply and shift: unsigned)
and returns TRUE.
"""

CASE = {
    'name': 'CGameAIBase::CompressTime',
    'short': 'CGameAIBase::CompressTime',
    'exe': 0x44D120,
    'ours': ('map', '?CompressTime@CGameAIBase@@UAEEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': (),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x44D4B0,
        'callee_ours': ('map', '?CheckTimers@CGameAIBase@@QAEXH@Z'),
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx),
                         args=[('deltaTime', inp['delta'])])
    accessor.stub(m, 'CGameAIBase::CheckTimers', addrs['callee_' + side], nargs=1)
    return m


SETS = {
    'zero': {'delta': 0},
    'below': {'delta': 14},
    'one': {'delta': 15},
    'below-two': {'delta': 29},
    'two': {'delta': 30},
    'hour': {'delta': 4500},
    'max': {'delta': 0x7FFFFFFF},
    'unsigned': {'delta': 0x80000000},
    'all-ones': {'delta': 0xFFFFFFFF},
}
