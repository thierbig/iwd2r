"""0x71D4B0 CGameSprite::GetQuickWeapon(BYTE, CButtonData&) -- the button of a
quick weapon slot.

The magic weapon (equipment slot 42) comes first: with a usage in the list of
GetItemUsages(42, 1, 0) its first button is copied to the result, the rest and
the list deleted, and the function RETURNS (0x71D5A4 ret 8); only an empty
list goes on (0x71D5B4).  Then the saved quick weapon is copied; for an odd
number (the shield side) with a shield or the like in slot number + 43 its
fields are replaced (type 2, slot, ability -1, target -1, name).

GetItemUsages, RemoveHead, the list's destructor, operator delete and the
three CItem getters are stubbed on both sides; IsEmpty reads the planted count
and the copies of CButtonData run for real.  The result lies in the heap area
and is compared, and the saved quick weapons as part of `this`.

Kept out: a list of more than one button (our build has RemoveHead inline in
the loop that empties it, out of the stub's reach), and the fist look-up (even
numbers, slot 10) with an EMPTY list.  The
exe calls RemoveHead on it all the same; so does ours.
"""

import struct
from pathlib import Path

RESULT = 0x11080000
LIST = 0x11081000
VTABLE = 0x11082000
NODES = 0x11083000
ITEM = 0x11084000
V_DELETE = 0x20

CASE = {
    'name': 'CGameSprite::GetQuickWeapon',
    'short': 'GetQuickWeapon',
    'exe': 0x71D4B0,
    'ours': 'CGameSprite::GetQuickWeapon',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x4C00,
    'members': ('m_equipment', 'm_quickWeapons'),
    'field_mapped': True,
    'vptr_norm': True,
    'strings': [],
    'extra': {
        'usages_orig': 0x717850,
        'usages_ours': ('map', '?GetItemUsages@CGameSprite@@QAEPAVCGameButtonList@@FGF@Z'),
        'head_orig': 0x7FBE77,
        'head_ours': ('map', '?RemoveHead@?$CTypedPtrList@VCPtrList@@PAVCButtonData@@@@QAEPAVCButtonData@@XZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'type_orig': 0x4E97E0,
        'type_ours': ('map', '?GetItemType@CItem@@QAEGXZ'),
        'icon_orig': 0x4E9DF0,
        'icon_ours': ('map', '?GetItemIcon@CItem@@QAE?AVCResRef@@XZ'),
        'name_orig': 0x4E9B10,
        'name_ours': ('map', '?GetGenericName@CItem@@QAEIXZ'),
    },
    'returns': 'void',
}


def _off(v):
    return v[0] if isinstance(v, tuple) else v


def _button(seed):
    """The 0x3C bytes of a CButtonData, all different per seed; the item
    number (+1Ch) is a plain positive one."""
    b = bytearray((seed * 16 + i) & 0x7F for i in range(0x3C))
    b[0x1C:0x1E] = struct.pack('<h', seed)
    return bytes(b)


def _icon(m, raw):
    item, out = raw
    m.uc.mem_write(out, b'SHIELDIC')
    return out, ['item']


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('buttonNum', blk_alloc(4), 4, 'val'),
                 ('buttonData', blk_alloc(4), 4, 'val')])
    m.set_arg('buttonNum', 0, struct.pack('<I', inp['num']))
    m.set_arg('buttonData', 0, struct.pack('<I', RESULT))
    off = {k: _off(v) for k, v in ctx['off'][side].items()}
    if side == 'orig':
        count = 0xC
    else:
        import layout
        count = layout.nested_offset(Path(pe.path).with_suffix('.pdb'),
                                     'CList<void *,void *>', ('m_nCount',))
    for slot in inp['items']:
        m.set_this(off['m_equipment'] + 4 * slot, struct.pack('<I', ITEM))
    for i in range(8):
        m.set_this(off['m_quickWeapons'] + 0x3C * i, _button(i + 1))
    m.uc.mem_write(LIST, struct.pack('<I', VTABLE))
    m.uc.mem_write(LIST + count, struct.pack('<I', inp['usages']))
    # slot 0 or 1, by where the class puts its destructor
    m.uc.mem_write(VTABLE, struct.pack('<II', STUB_PAGE + V_DELETE, STUB_PAGE + V_DELETE))
    for i in range(3):
        m.uc.mem_write(NODES + 0x40 * i, _button(i + 0x20))

    def head(m, raw):
        left = struct.unpack('<I', m.uc.mem_read(LIST + count, 4))[0]
        m.uc.mem_write(LIST + count, struct.pack('<I', left - 1))
        return NODES + 0x40 * (inp['usages'] - left), ['list', left]

    def stub(name, key, nargs, conv='thiscall', **kw):
        m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key + '_' + side],
                    'conv': conv, 'nargs': nargs,
                    'pop': 4 * nargs if conv == 'thiscall' else 0, **kw})

    stub('CGameSprite::GetItemUsages', 'usages', 3,
         arg_masks=[None, 0xFFFF, 0xFFFF, 0xFFFF], default={'ret': LIST})
    stub('CPtrList::RemoveHead', 'head', 0, action=head)
    stub('operator delete', 'del', 1, conv='cdecl', default={'ret': 0})
    stub('CItem::GetItemType', 'type', 0, default={'ret': inp.get('type', 0)})
    stub('CItem::GetItemIcon', 'icon', 1, action=_icon)
    stub('CItem::GetGenericName', 'name', 0, default={'ret': 0x4321})
    m.add_stub({'name': 'delete list', 'kind': 'code', 'addr': STUB_PAGE + V_DELETE,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m


SETS = {
    # the magic weapon answers for every button
    'magic-0': dict(num=0, items=(42,), usages=1),
    'magic-1': dict(num=1, items=(42,), usages=1),
    'magic-2': dict(num=2, items=(42, 46), usages=1, type=47),
    'magic-7': dict(num=7, items=(42, 50), usages=1, type=41),
    # it has no usage: the saved button
    'magic-empty': dict(num=3, items=(42,), usages=0),
    # no magic weapon: the saved buttons
    'saved-1': dict(num=1, items=(), usages=0),
    'saved-6': dict(num=6, items=(), usages=0),
    # the shield side with each of the four types, and with a weapon
    'shield-47': dict(num=1, items=(44,), usages=0, type=47),
    'shield-53': dict(num=3, items=(46,), usages=0, type=53),
    'shield-49': dict(num=5, items=(48,), usages=0, type=49),
    'shield-41': dict(num=7, items=(50,), usages=0, type=41),
    'shield-other': dict(num=1, items=(44,), usages=0, type=16),
}
