"""0x4E9FD0 CItem::GetDescription: the text to show.

From the listing 0x4e9fd0..0x4ea048.  For an identified item (flag 1) the text at
+0x54 unless that is -1, else the one at +0x50; -1 without a name or a resource.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetDescription', 0x4E9FD0, '?GetDescription@CItem@@QAEIXZ', 'u32',
    more={'identified': {'flags': 1}, 'identified-without-text': {'flags': 1, 'header': header(h54=b'\xff' * 4)},
          'unknown-without-text': {'header': header(h54=b'\xff' * 4)}})
