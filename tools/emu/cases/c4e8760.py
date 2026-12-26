"""0x4E8760 CItem::SetUsageCount: sets the charges for an ability.

From the listing 0x4e8760..0x4e885c.  The places of GetUsageCount.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'SetUsageCount', 0x4E8760, '?SetUsageCount@CItem@@QAEXHG@Z', 'void',
    args=[('ability', 'val'), ('count', 'val')], given={'ability': 0, 'count': 0x54321},
    more={'%d-of-%d-stack-%d' % (a, n, s): {'ability': a, 'header': header(
              h68=n.to_bytes(2, 'little'), h38=s.to_bytes(2, 'little'))}
          for a in (-1, 0, 1, 2, 3) for n in (0, 1, 3) for s in ((1, 2) if a == 0 else (2,))})
