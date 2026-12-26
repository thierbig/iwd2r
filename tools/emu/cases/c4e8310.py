"""0x4E8310 CItem::ReleaseAll: lets the resource go as often as it is held.

From the listing 0x4e8310..0x4e8342.  Release while GetDemands is above 0;
0 without a resource, else 1.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'ReleaseAll', 0x4E8310, '?ReleaseAll@CItem@@QAEHXZ', 'u32', callees=['GetDemands'],
    more={'twice': {'ret': {'GetDemands': [2, 1, 0]}}, 'free': {'ret': {'GetDemands': 0}}, 'below': {'ret': {'GetDemands': -1}},
          'once': {'ret': {'GetDemands': [1, 0]}}}, base=False)
