"""0x5B8040 CInfGame::InventoryInfoGround: what lies in a slot of a container.

From the listing 0x5b8040..0x5b8127.  Description -1, no icon, no name, count 0
first.  With the container in hand (one try): the item of the slot (null too)
goes to `pItem`; when there is one its GetGenericName, GetItemIcon and name
(+0xc), and GetUsageCount(0) when more than one goes in a slot.
"""
import accessor
import engine_rows
from engine_rows import text8

CASE = engine_rows.case(
    'CInfGame::InventoryInfoGround', 0x5B8040,
    '?InventoryInfoGround@CInfGame@@QAEXHFAAPAVCItem@@AAIAAVCResRef@@2AAG@Z',
    objects={'this': 'CInfGame', 'box': 'CGameContainer', 'thing': 'CItem', 'icon': None, 'item-name': None},
    size={'thing': 0x200, 'icon': 8, 'item-name': 8},
    fields={'array': ('this', 0x372C, ('m_cObjectArray',), 0), 'name': ('thing', 0xC, ('cResRef',), 8),
            'icon-text': ('icon', 0, (), 8), 'name-text': ('item-name', 0, (), 8)},
    args=[('id', 'val'), ('slot', 'val'), ('item', 'dword'), ('description', 'dword'), ('icon-at', 'val'),
          ('name-at', 'val'), ('count', 'dword')],
    callees=['GetShare', 'ReleaseShare', ('GetItem', 'item', 'thiscall', ['u16']),
             ('GetGenericName', 'text', 'thiscall', []), ('GetItemIcon', 'icon', 'thiscall', ['out']),
             ('GetMaxStackable', 'stack', 'thiscall', []), ('GetUsageCount', 'uses', 'thiscall', ['u32'])],
    extra={'item': 0x4802B0, 'item_ours': ('map', '?GetItem@CGameContainer@@QAEPAVCItem@@F@Z'),
           'text': 0x4E9B10, 'text_ours': ('map', '?GetGenericName@CItem@@QAEIXZ'),
           'icon': 0x4E9DF0, 'icon_ours': ('map', '?GetItemIcon@CItem@@QAE?AVCResRef@@XZ'),
           'stack': 0x4E9EB0, 'stack_ours': ('map', '?GetMaxStackable@CItem@@QAEGXZ'),
           'uses': 0x4E84B0, 'uses_ours': ('map', '?GetUsageCount@CItem@@QAEGH@Z')})
build = accessor.builder(CASE)


def ask(item='&thing', stack=1, share=0, slot=3):
    return {'name': text8('00MISC01'), 'icon-text': text8('old'), 'name-text': text8('old2'), 'id': 0x30005,
            'slot': slot, 'item': 0x77, 'description': 5, 'icon-at': '&icon', 'name-at': '&item-name',
            'count': 0x99999, 'out': {'GetShare': '&box', 'GetItemIcon': (0x34333231, 0x38373635)},
            'ret': {'GetShare': share, 'GetItem': item, 'GetItemIcon': ('arg', 0), 'GetGenericName': 4711, 'GetMaxStackable': stack,
                    'GetUsageCount': 0x12345}}


SETS = {'one': ask(), 'pile': ask(stack=2), 'pile-word': ask(stack=0x10001), 'pile-high': ask(stack=0x8000),
        'empty-slot': ask(0, 2), 'gone': ask(share=1), 'held-is-not-retried': ask(share=4), 'slot-word': ask(slot=0x10001)}
