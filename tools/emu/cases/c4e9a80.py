"""0x4E9A80 CItem::GetUsedUpItemId: what is left when it is used up.

From the listing 0x4e9a80..0x4e9b05.  The name at +0x10 of the header; empty for an
item without a name or a resource.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetUsedUpItemId', 0x4E9A80, '?GetUsedUpItemId@CItem@@QAE?AVCResRef@@XZ', 'resref',
    headers={'small': header(h10=b'abc\0defg'), 'empty': header(h10=bytes(8)), 'eight': header(h10=b'ISW1H01A')})
