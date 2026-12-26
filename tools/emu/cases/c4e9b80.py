"""0x4E9B80 CItem::GetIdentifiedName: the true name.

From the listing 0x4e9b80..0x4e9bd7.  The header's dword at +0xc.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetIdentifiedName', 0x4E9B80, '?GetIdentifiedName@CItem@@QAEIXZ', 'u32')
