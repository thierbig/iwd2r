"""0x4EA270 CItem::GetMinDEXRequired: the dexterity needed to use it.

From the listing 0x4ea270..0x4ea2c2.  The header's byte at +0x2c.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinDEXRequired', 0x4EA270, '?GetMinDEXRequired@CItem@@QAEEXZ', 'u8')
