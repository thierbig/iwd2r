"""0x718650 CGameSprite::GetLauncher(const ITEM_ABILITY*, SHORT& slot) -> CItem*
(exe end 0x7187BF, ret 8).

An ability of type 2 with launcher type 1/2/3 asks for a bow (item type 15),
a crossbow (27) or a sling (18): first the active set's slot
(2 * m_nWeaponSet + 43), then the eight slots 43..50.  The slot out-param is
the claim: the exe stores 43 + index on EVERY turn of the search (0x7186BA-
0x7186BD, 0x718725, 0x71878C), so it names the slot of the launcher found, or
50 after a failed search.  Ours kept the active set's slot until 2026-12-25
(the 'other-set' and 'none' sets DIFF on that build).

CItem::GetItemType is the only callee; its receiver is compared raw (the
items sit at the same address on both sides), so the visiting order is too.
"""

import struct

CASE = {
    'name': 'CGameSprite::GetLauncher',
    'short': 'GetLauncher',
    'exe': 0x718650,
    'ours': 'CGameSprite::GetLauncher',
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x4C80,
    'members': ('m_equipment', 'm_nWeaponSet'),
    'field_mapped': True,
    'strings': [],
    'extra': {
        'type_orig': 0x4E97E0,
        'type_ours': ('map', '?GetItemType@CItem@@QAEGXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = CASE['this_size']
    this = blk_alloc(size)
    ability = blk_alloc(0x40)
    slot = blk_alloc(4)
    items = {s: blk_alloc(0x10) for s in inp.get('items', {})}
    args = [('ability', ability, 0x40, 'val' if inp.get('null') else 'ref'),
            ('slot', slot, 4, 'ref')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, args)
    off = ctx['off'][side]
    if not inp.get('null'):
        m.set_arg('ability', 0, bytes([inp.get('type', 2)]))
        m.set_arg('ability', 0x10, bytes([inp.get('launcher', 1)]))
    m.set_arg('slot', 0, struct.pack('<I', 0x5A5A5A5A))
    for s, p in items.items():
        m.set_this(off['m_equipment'] + 4 * s, struct.pack('<I', p))
    m.set_this(off['m_nWeaponSet'], bytes([inp.get('set', 0)]))

    def item_type(_m, raw):
        for s, p in items.items():
            if p == raw[0]:
                return inp['items'][s], ['slot %d' % s]
        return 0, ['unknown item']

    m.add_stub({'name': 'CItem::GetItemType', 'kind': 'code',
                'addr': addrs['type_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': item_type})
    return m


SETS = {
    'null-ability': dict(null=1, items={43: 15}),
    'not-ranged': dict(type=1, items={43: 15}),
    'launcher-0': dict(launcher=0, items={43: 15}),
    'launcher-4': dict(launcher=4, items={43: 15}),
    'bow-active-set': dict(set=2, items={47: 15}),
    'bow-other-set': dict(set=0, items={43: 20, 45: 15}),
    'bow-last-slot': dict(set=1, items={50: 15}),
    'bow-none': dict(set=1, items={43: 27, 45: 18}),
    'crossbow-active-set': dict(launcher=2, set=1, items={45: 27}),
    'crossbow-other-set': dict(launcher=2, set=3, items={49: 15, 44: 27}),
    'crossbow-none': dict(launcher=2, set=0),
    'sling-active-set': dict(launcher=3, set=3, items={49: 18}),
    'sling-other-set': dict(launcher=3, set=0, items={43: 1, 48: 18}),
    'sling-none': dict(launcher=3, set=2, items={47: 27}),
}
