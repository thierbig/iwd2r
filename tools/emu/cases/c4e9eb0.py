"""0x4E9EB0 CItem::GetMaxStackable: how many go in one slot.

From the listing 0x4e9eb0..0x4e9f0a.  The header's word at +0x38.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMaxStackable', 0x4E9EB0, '?GetMaxStackable@CItem@@QAEGXZ', 'u16')
