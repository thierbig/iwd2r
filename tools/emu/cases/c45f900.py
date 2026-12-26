"""Differential case for CGameAIBase::MoveCursorPoint (exe 0x45F900;
evidence docs/evidence/45F900.md).

  45f900  mov eax,DWORD PTR [ecx+0x52c]
  45f906  mov edx,DWORD PTR [ecx+0x540]
  45f90c  push eax
  45f90d  mov eax,DWORD PTR [ecx+0x544]
  45f913  push eax
  45f914  push edx
  45f915  call 0x45f6d0
  45f91a  ret

Moves to m_curAction.m_dest at speed m_curAction.m_specificID and returns what
MoveCursor returns.  The speed is a SHORT, compared at 16 bits.
"""

CASE = {
    'name': 'CGameAIBase::MoveCursorPoint',
    'short': 'CGameAIBase::MoveCursorPoint',
    'exe': 0x45F900,
    'ours': ('map', '?MoveCursorPoint@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,
    'members': ('m_curAction',),
    'field_mapped': False,
    'extra': {
        'callee_orig': 0x45F6D0,
        'callee_ours': ('map', '?MoveCursor@CGameAIBase@@QAEFVCPoint@@F@Z'),
    },
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    act = ctx['off'][side]['m_curAction']
    if side == 'orig':
        dest, spec = 0xCA, 0xB6
    else:
        dest = layout.our_offsets(ctx['pdb'], 'CAIAction')['m_dest'][0]
        spec = layout.our_offsets(ctx['pdb'], 'CAIAction')['m_specificID'][0]
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    accessor.plant(m, act + dest, inp['x'])
    accessor.plant(m, act + dest + 4, inp['y'])
    accessor.plant(m, act + spec, inp['speed'])
    accessor.stub(m, 'CGameAIBase::MoveCursor', addrs['callee_' + side], nargs=3, ret=inp['ret'],
                  masks=[None, None, None, 0xFFFF])
    return m


SETS = {
    'slow': {'x': 100, 'y': 200, 'speed': 1, 'ret': 0},
    'negative': {'x': -1, 'y': -2, 'speed': -3, 'ret': 0xFFFF},
    'wide-speed': {'x': 0x7FFFFFFF, 'y': 0x80000000, 'speed': 0x12348765, 'ret': 0xFFFE},
    'done': {'x': 0, 'y': 0, 'speed': 0, 'ret': 1},
}
