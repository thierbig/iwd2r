"""0x4E9DF0 CItem::GetItemIcon: its picture in the backpack.

From the listing 0x4e9df0..0x4e9ea2.  The name at +0x3a of the header; empty
for an item without a name.  A resource whose 0x60 bytes cannot be read
(IsBadReadPtr answers 1; the null pointer does too) is an assertion, "Bad item!",
so the empty answer for no resource needs an IsBadReadPtr that says otherwise.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetItemIcon', 0x4E9DF0, '?GetItemIcon@CItem@@QAE?AVCResRef@@XZ', 'resref',
    callees=[('IsBadReadPtr', 'bad', 'win32', ['addr', 'u32'])],
    extra={'bad': 0x847294, 'bad_ours': ('map', '?IsBadReadPtr@@YAHPBXI@Z')},
    headers={'small': header(h3a=b'abc\0defg'), 'empty': header(h3a=bytes(8)), 'eight': header(h3a=b'ISW1H01A')},
    more={'unreadable': {'ret': {'IsBadReadPtr': 1}}})
