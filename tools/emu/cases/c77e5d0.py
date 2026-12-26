"""CRes::GetType (exe 0x77E5D0).

The type of the key table entry, a WORD at +0x12, or 0xFFFF (at 0x77E5E0) when the resource
has no entry. The entry's reference count sits just before it.

The original:

  0x77E5D0  mov eax,[ecx+0x10]
  0x77E5D3  test eax,eax
  0x77E5D5  je 0x77e5e0
  0x77E5D7  xor ecx,ecx
  0x77E5D9  mov cx,word [eax+0x12]
  0x77E5DD  mov eax,ecx
  0x77E5DF  ret
"""

CASE = {
    'name': 'CRes::GetType',
    'short': 'CRes::GetType',
    'exe': 0x77E5D0,
    'ours': ('map', '?GetType@CRes@@UAEGXZ'),
    'convention': 'thiscall',
    'this_class': 'CRes',
    'this_size': 0x50,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}

SETS = {
    'area': {'mem': {'m_pDimmKeyTableEntry': '@key'},
             'blk': {'key': {16: ('H', 7), 18: ('H', 1010), 20: ('I', 1)}}},
    'high-bit': {'mem': {'m_pDimmKeyTableEntry': '@key'},
                 'blk': {'key': {16: ('H', 7), 18: ('H', 32769), 20: ('I', 4294967295)}}},
    'no-entry': {'mem': {'m_pDimmKeyTableEntry': 0}},
}


def build(side, inp, pe, addrs, ctx):
    import cres_model
    return cres_model.build(CASE, side, inp, pe, addrs, ctx)
