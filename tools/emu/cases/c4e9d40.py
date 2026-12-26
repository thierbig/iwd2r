"""0x4E9D40 CItem::GetGroundIcon: its picture on the ground.

From the listing 0x4e9d40..0x4e9dea.  The name at +0x44 of the header; empty for an
item without a name or a resource.  "gsack01" when that is empty.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetGroundIcon', 0x4E9D40, '?GetGroundIcon@CItem@@QAE?AVCResRef@@XZ', 'resref',
    headers={'small': header(h44=b'abc\0defg'), 'empty': header(h44=bytes(8)), 'eight': header(h44=b'ISW1H01A')})
