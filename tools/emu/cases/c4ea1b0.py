"""0x4EA1B0 CItem::GetMinSTRRequired: the strength needed to use it.

From the listing 0x4ea1b0..0x4ea202.  The header's byte at +0x26.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinSTRRequired', 0x4EA1B0, '?GetMinSTRRequired@CItem@@QAEEXZ', 'u8')
