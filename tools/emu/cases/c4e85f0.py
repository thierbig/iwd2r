"""0x4E85F0 CItem::GetMaxUsageCount: the charges a full ability has.

From the listing 0x4e85f0..0x4e8753.  The word at +0x22 of the ability when there is
one with a kind (its first byte), below the count, and only one goes in a slot;
else 0.  The resource is held (Demand, Release) all the while.

Not run: an item without a resource, which both sides take as given.
"""
import item_rows
from item_rows import header

CASE, build, SETS = item_rows.item(
    'GetMaxUsageCount', 0x4E85F0, '?GetMaxUsageCount@CItem@@QAEGH@Z', 'u16',
    args=[('ability', 'val')], callees=['GetDemands', 'GetAbility'], base=False,
    objects={'ability-data': None}, size={'ability-data': 0x38},
    fields={'kind': ('ability-data', 0, (), 2), 'most': ('ability-data', 0x22, (), 2)},
    given={'ability': 1, 'kind': 1, 'most': 0x8123, 'header': header(h68=b'\x03\0', h38=b'\x01\0')},
    more={'plain': {'ret': {'GetAbility': '&ability-data'}}, 'no-ability': {'ret': {'GetAbility': 0}},
          'no-kind': {'kind': 0x100, 'ret': {'GetAbility': '&ability-data'}},
          'no-name': {'name': 0}, 'not-loaded': {'ret': {'Demand': 0}}, 'not-held': {'ret': {'GetDemands': 0}},
          **{'%d-of-%d-stack-%d' % (a, n, s): {'ability': a, 'ret': {'GetAbility': '&ability-data'}, 'header': header(
              h68=n.to_bytes(2, 'little'), h38=s.to_bytes(2, 'little'))}
             for a in (-1, 0, 3) for n in (0, 3, 4) for s in (0, 1, 2)}})
