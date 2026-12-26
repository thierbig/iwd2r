"""0x4E84B0 CItem::GetUsageCount: the charges left for an ability.

From the listing 0x4e84b0..0x4e85e8.  After GetAbilityCount: ability 1 +0x1a,
2 +0x1c, any other below the count +0x18; ability 0 of an item without abilities
+0x18 when more than one goes in a slot; else 0.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetUsageCount', 0x4E84B0, '?GetUsageCount@CItem@@QAEGH@Z', 'u16',
    args=[('ability', 'val')], given={'ability': 0},
    more={'%d-of-%d-stack-%d' % (a, n, s): {'ability': a, 'header': header(
              h68=n.to_bytes(2, 'little'), h38=s.to_bytes(2, 'little'))}
          for a in (-1, 0, 1, 2, 3) for n in (0, 1, 3) for s in ((1, 2) if a == 0 else (2,))})
