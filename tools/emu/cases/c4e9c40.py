"""0x4E9C40 CItem::GetNotUsableBy: who cannot use it (classes, alignments).

From the listing 0x4e9c40..0x4e9c97.  The header's dword at +0x1e.
Nothing (0) for an item without a name or a resource.
"""
import item_rows

CASE, build, SETS = item_rows.item(
    'GetNotUsableBy', 0x4E9C40, '?GetNotUsableBy@CItem@@QAEIXZ', 'u32')
