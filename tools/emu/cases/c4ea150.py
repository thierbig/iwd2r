"""0x4EA150 CItem::GetMinLevelRequired: the level needed to use it.

From the listing 0x4ea150..0x4ea1a2.  The header's byte at +0x24.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinLevelRequired', 0x4EA150, '?GetMinLevelRequired@CItem@@QAEEXZ', 'u8')
