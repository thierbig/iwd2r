"""0x4E91F0 CItem::GetAnimationType: the two letters of its animation.

From the listing 0x4e91f0..0x4e9250.  The byte at +0x22 above the byte at +0x23.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetAnimationType', 0x4E91F0, '?GetAnimationType@CItem@@QAEGXZ', 'u16')
