"""0x4E9F10 CItem::GetBaseValue: what it is worth.

From the listing 0x4e9f10..0x4e9f62.  The header's dword at +0x34.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetBaseValue', 0x4E9F10, '?GetBaseValue@CItem@@QAEIXZ', 'u32')
