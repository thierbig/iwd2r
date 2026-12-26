"""0x4E9910 CItem::GetCriticalHitMultiplier: times damage of a critical hit.

From the listing 0x4e9910..0x4e9994.  3 for item types (+0x1c) 5, 15, 21, 25, 29 and
30, else 2.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetCriticalHitMultiplier', 0x4E9910, '?GetCriticalHitMultiplier@CItem@@QAEIXZ', 'u32',
    headers={'type-%d' % t: header(h1c=t.to_bytes(2, 'little')) for t in (*range(40), 0x105, 0xFFFF)})
