"""0x4E9BE0 CItem::GetFlagsFile: the flags of the item file.

From the listing 0x4e9be0..0x4e9c37.  The header's dword at +0x18.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetFlagsFile', 0x4E9BE0, '?GetFlagsFile@CItem@@QAEIXZ', 'u32')
