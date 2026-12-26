"""0x4E9B10 CItem::GetGenericName: the name to show.

From the listing 0x4e9b10..0x4e9b7d.  The true name (+0xc) for an identified item
(flag 1 of +0x20), else the plain one (+8).  Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetGenericName', 0x4E9B10, '?GetGenericName@CItem@@QAEIXZ', 'u32',
    more={'identified': {'flags': 1}})
