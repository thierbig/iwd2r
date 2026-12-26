"""0x5B9BA0 CInfGame::CheckItemForClassAndKitUsability.

From the listing 0x5b9ba0..0x5b9c55.  Types 11 and 35 may always be used.  With
every class of the mask forbidden, the kits must not all be forbidden too.
Otherwise the item is refused only when some asked kit is forbidden, none of
the classes without a kit (0x39b) is free, and each free kit class (cleric 4,
monk 0x20, paladin 0x40, wizard 0x400) has a forbidden kit of its own.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::CheckItemForClassAndKitUsability', 0x5B9BA0,
    '?CheckItemForClassAndKitUsability@CInfGame@@QAEHIIPAVCItem@@@Z', ret='u32',
    objects={'this': 'CInfGame', 'item': 'CItem'}, size={'item': 0x100},
    args=[('classes', 'val'), ('kits', 'val'), ('what', 'val')],
    callees=[('GetItemType', 'type', 'thiscall', []), ('GetNotUsableBy', 'by', 'thiscall', []),
             ('GetNotUsableBy2', 'by2', 'thiscall', [])],
    extra={'type': 0x4E97E0, 'type_ours': ('map', '?GetItemType@CItem@@QAEGXZ'),
           'by': 0x4E9C40, 'by_ours': ('map', '?GetNotUsableBy@CItem@@QAEIXZ'),
           'by2': 0x4E9CA0, 'by2_ours': ('map', '?GetNotUsableBy2@CItem@@QAEIXZ')})
build = accessor.builder(CASE)


def ask(classes, kits=0, bars=0, bars2=0, kind=5):
    return {'classes': classes, 'kits': kits, 'what': '&item',
            'ret': {'GetItemType': kind, 'GetNotUsableBy': bars, 'GetNotUsableBy2': bars2}}


SETS = {'type%d' % k: ask(1, 0, 1, 0, k) for k in (10, 11, 35, 36, 0x1000B)}
for bit in range(11):
    c = 1 << bit
    for name, kits, bars, bars2 in (
            ('free', 0, 0, 0), ('barred', 0, c, 0), ('barred-kit-free', 0x8009, c, 0x8008),
            ('barred-kit-too', 0x8009, c, 0x8009), ('kit-cleric', 0x8000, 0, 0x8000),
            ('kit-monk', 0x8, 0, 0x38), ('kit-paladin', 0x2, 0, 0x7), ('kit-wizard', 0x40, 0, 0x7FC0),
            ('kit-other', 0x8000, 0, 0x40), ('other-class-barred', 0x40, 0x7FF & ~c, 0x40)):
        SETS['class%d-%s' % (bit, name)] = ask(c, kits, bars, bars2)
for a, b in ((4, 0x400), (4, 0x20), (0x40, 0x20), (4, 0x10), (0x400, 0x100)):
    for kits in (0x8000, 0x8, 0x2, 0x40, 0x8042, 0xFFFFFF):
        for bars in (0, a, b):
            SETS['two-%x-%x-%x-%x' % (a, b, kits, bars)] = ask(a | b, kits, bars, 0xFFFFFF)
