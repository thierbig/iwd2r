"""0x4EA0E0 CItem::LoadWeaponIdentification: what a weapon counts as.

From the listing 0x4ea0e0..0x4ea147.  Type (+0x1c) to +0, flags (+0x18) to +2, 0 to +6
and attributes (+0x60) to +0xa of the argument; nothing without a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'LoadWeaponIdentification', 0x4EA0E0, '?LoadWeaponIdentification@CItem@@QAEXAAVCWeaponIdentification@@@Z', 'void',
    args=[('into', 'val')], given={'into': '&weapon', 'type': 1, 'id-flags': 2, 'mask': 3, 'attributes': 4},
    objects={'weapon': 'CWeaponIdentification'}, size={'weapon': 16},
    fields={'type': ('weapon', 0, ('m_itemType',), 2), 'id-flags': ('weapon', 2, ('m_itemFlags',), 4),
            'mask': ('weapon', 6, ('m_itemFlagMask',), 4), 'attributes': ('weapon', 0xA, ('m_attributes',), 4)})
