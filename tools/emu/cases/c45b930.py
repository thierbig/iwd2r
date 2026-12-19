"""Case 0x45B930 -- CGameContainer::GetNumItems().

Exe disasm 0x45B930: `mov ax,[ecx+0x5BA]; ret` -- the WORD CPtrList
m_nCount inside m_lstItems (m_lstItems at +0x5AE, m_nCount nested +0xC).
Ours src/CGameContainer.cpp:1814 returns static_cast<SHORT>(
m_lstItems.GetCount()); the nested offset is resolved live through the
build PDB and asserted against the exe 0x5AE+0xC. returns 'u16' pins AX.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameContainer::GetNumItems',
    'short': 'CGameContainer::GetNumItems',
    'exe': 0x45B930,
    'ours': '?GetNumItems@CGameContainer@@QAEFXZ',
    'convention': 'thiscall',
    'this_class': 'CGameContainer',
    'this_size': 0x8EE,
    'members': ('m_lstItems',),
    'field_mapped': False,
    'extra': {},
    'returns': 'u16',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    lst = off['m_lstItems']
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cnt = layout.nested_offset(pdb, 'CGameContainer',
                                   ('m_lstItems', 'm_nCount'))
        assert cnt == lst + 0xC
    else:
        cnt = lst + 0xC
        assert cnt == 0x5BA
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(cnt, struct.pack('<H', inp['count'] & 0xFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'empty': dict(count=0),
    'one': dict(count=1),
    'five': dict(count=5),
    'max-short': dict(count=0x7FFF),
    'sign-bit': dict(count=0x8000),
    'minus-one': dict(count=0xFFFF),
}
