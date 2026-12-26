"""0x4E9F70 CItem::GetLoreValue: the lore needed to know it.

From the listing 0x4e9f70..0x4e9fc5.  The header's word at +0x42.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetLoreValue', 0x4E9F70, '?GetLoreValue@CItem@@QAEGXZ', 'u16')
