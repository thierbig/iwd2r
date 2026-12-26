"""0x4E99B0 CItem::GetWeight: what it weighs.

From the listing 0x4e99b0..0x4e9a7f.  The dword at +0x4c, times the use count (+0x18, at
least 1) when more than one goes in a slot (+0x38 above 1).  Nothing (0) for an item without a name or a resource.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetWeight', 0x4E99B0, '?GetWeight@CItem@@QAEIXZ', 'u32',
    more={'%s-of-%d' % (n, m): {'use1': n, 'header': header(h38=m.to_bytes(2, 'little'))}
          for n in (0, 1, 2, 40, 0xFFFF) for m in (0, 1, 2, 0x8000)})
