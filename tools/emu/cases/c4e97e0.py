"""0x4E97E0 CItem::GetItemType: the kind of item.

From the listing 0x4e97e0..0x4e983a.  The header's word at +0x1c.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetItemType', 0x4E97E0, '?GetItemType@CItem@@QAEGXZ', 'u16')
