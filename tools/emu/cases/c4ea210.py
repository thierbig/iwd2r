"""0x4EA210 CItem::GetMinINTRequired: the intelligence needed to use it.

From the listing 0x4ea210..0x4ea262.  The header's byte at +0x2a.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinINTRequired', 0x4EA210, '?GetMinINTRequired@CItem@@QAEEXZ', 'u8')
