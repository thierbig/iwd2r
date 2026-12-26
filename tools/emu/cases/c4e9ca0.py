"""0x4E9CA0 CItem::GetNotUsableBy2: who else cannot use it (kits).

From the listing 0x4e9ca0..0x4e9d3b.  The bytes at +0x29, +0x2b, +0x2d and +0x2f,
the first one highest.  Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetNotUsableBy2', 0x4E9CA0, '?GetNotUsableBy2@CItem@@QAEIXZ', 'u32')
