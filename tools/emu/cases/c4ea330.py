"""0x4EA330 CItem::GetMinCONRequired: the constitution needed to use it.

From the listing 0x4ea330..0x4ea382.  The header's byte at +0x30.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinCONRequired', 0x4EA330, '?GetMinCONRequired@CItem@@QAEEXZ', 'u8')
