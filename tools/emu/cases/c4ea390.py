"""0x4EA390 CItem::GetMinCHRRequired: the charisma needed to use it.

From the listing 0x4ea390..0x4ea3e2.  The header's byte at +0x32.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetMinCHRRequired', 0x4EA390, '?GetMinCHRRequired@CItem@@QAEEXZ', 'u8')
