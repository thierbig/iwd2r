"""0x4EA050 CItem::GetDescriptionPicture: the picture of the description.

From the listing 0x4ea050..0x4ea0d5.  The name at +0x58 of the header; empty for an
item without a name or a resource.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetDescriptionPicture', 0x4EA050, '?GetDescriptionPicture@CItem@@QAE?AVCResRef@@XZ', 'resref',
    headers={'small': header(h58=b'abc\0defg'), 'empty': header(h58=bytes(8)), 'eight': header(h58=b'ISW1H01A')})
