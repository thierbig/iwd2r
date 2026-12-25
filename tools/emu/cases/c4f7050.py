"""CMessageWeaponImmumityUpdate::~CMessageWeaponImmumityUpdate (exe 0x4F7050) - void thiscall().

Destroys the weapon immunity list at +0xC.
Each list's destructor clears it (0x4E71B0: operator delete of every element in
list order, then RemoveAll) before CPtrList's own (0x7FB298), and the vtable goes
back to CMessage's.  Everything runs for real on both sides except operator
delete, which records the element it frees.  List nodes are not recorded: the
exe keeps them in CPlex blocks (0x7FB7C8, none planted here), ours frees each.
"""
import struct
from pathlib import Path

import lib_model

CASE = {
    'name': 'CMessageWeaponImmumityUpdate::~CMessageWeaponImmumityUpdate',
    'short': 'CMessageWeaponImmumityUpdate dtor',
    'exe': 0x4F7050,
    'ours': ('map', '??1CMessageWeaponImmumityUpdate@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': lib_model.extra('mem'),
    'returns': 'void',
}

LISTS = {'m_weaponImmunities': 12}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc
    at, head, tail, count = LISTS, 4, 8, 0xC
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        at = {n: layout.our_offsets(pdb, 'CMessageWeaponImmumityUpdate')[n][0] for n in LISTS}
        ptrlist = layout.our_offsets(pdb, 'CPtrList')
        head, tail, count = (ptrlist[n][0] for n in ('m_pNodeHead', 'm_pNodeTail', 'm_nCount'))
    this = blk_alloc(0x28)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28, [])
    lib = lib_model.Lib(m, side, addrs)
    for name, n in inp.items():
        items = [m._bump(8) for _ in range(n)]
        nodes = [m._bump(12) for _ in range(n)]           # next, previous, data
        for i, node in enumerate(nodes):
            m.uc.mem_write(node, struct.pack('<III', nodes[i + 1] if i + 1 < n else 0,
                                             nodes[i - 1] if i else 0, items[i]))
            lib.blocks[items[i]] = f'{name}[{i}]'
            lib.quiet.add(node)
        if n:
            m.uc.mem_write(this + at[name] + head, struct.pack('<I', nodes[0]))
            m.uc.mem_write(this + at[name] + tail, struct.pack('<I', nodes[-1]))
            m.uc.mem_write(this + at[name] + count, struct.pack('<I', n))
    return m


SETS = {
    'empty': dict(m_weaponImmunities=0),
    'one': dict(m_weaponImmunities=1),
    'several': dict(m_weaponImmunities=3),
}
