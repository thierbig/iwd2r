"""Differential case for CNamedCreatureVariableHashEntry::sub_550CF0 (exe 0x550CF0;
evidence docs/evidence/550CF0.md).

  550cf0  mov eax,ecx
  550cf2  mov edx,DWORD PTR [eax+0x54]
  550cf5  test edx,edx
  550cf7  je 0x550d02
  550cf9  mov eax,edx
  550cfb  mov edx,DWORD PTR [eax+0x54]
  550cfe  test edx,edx
  550d00  jne 0x550cf9
  550d02  ret

The last entry of the m_pNext chain, this itself when it has no successor.
"""

CASE = {
    'name': 'CNamedCreatureVariableHashEntry::sub_550CF0',
    'short': 'CNamedCreatureVariableHashEntry::sub_550CF0',
    'exe': 0x550CF0,
    'ours': ('map', '?sub_550CF0@CNamedCreatureVariableHashEntry@@QAEPAV1@XZ'),
    'convention': 'thiscall',
    'this_class': 'CNamedCreatureVariableHashEntry',
    'this_size': 0x58,
    'members': ('m_pNext',),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    from machine import blk_alloc
    size = accessor.size_of(CASE, ctx)
    m = accessor.machine(side, pe, addrs, size)
    nxt = ctx['off'][side]['m_pNext']
    chain = [m.this_addr]
    for i in range(inp['depth']):
        chain.append(blk_alloc(size))
        accessor.poke(m, chain[-1], accessor.noise(size, 10 + i))
    for at, to in zip(chain, chain[1:] + [0]):
        accessor.poke(m, at + nxt, to.to_bytes(4, 'little'))
    m.at_end.append(lambda: ('entry', [chain.index(m.ret)]))
    return m


SETS = {
    'alone': {'depth': 0},
    'two': {'depth': 1},
    'five': {'depth': 4},
}
