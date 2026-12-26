"""0x4E8240 CItem::GetItemFile: the item as a saved creature carries it.

From the listing 0x4e8240..0x4e82ae.  Name, wear (+8), the three use counts (+0xa)
and flags (+0x10).
"""
import item_rows
from engine_rows import text8

CASE, build, SETS = item_rows.item(
    'GetItemFile', 0x4E8240, '?GetItemFile@CItem@@QAE?AVCCreatureFileItem@@XZ', 'addr',
    args=[('into', 'val')], given={'into': '&file', 'file': bytes(range(0x40, 0x54))},
    objects={'file': None}, size={'file': 20}, more={'short-name': {'name': text8('AB')}})
