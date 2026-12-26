"""0x4EA2D0 CItem::GetMinWISRequired: the wisdom needed to use it.

From the listing 0x4ea2d0..0x4ea322.  The header's byte at +0x2e.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinWISRequired', 0x4EA2D0, '?GetMinWISRequired@CItem@@QAEEXZ', 'u8')
