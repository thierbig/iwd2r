"""0x4E8440 CItem::GetAbilityCount: how many abilities it has.

From the listing 0x4e8440..0x4e84a1.  The word at +0x68 of the header, kept at +0x14;
0 without a name; what was kept before without a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetAbilityCount', 0x4E8440, '?GetAbilityCount@CItem@@QAEHXZ', 'u32')
