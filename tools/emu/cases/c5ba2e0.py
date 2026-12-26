"""0x5BA2E0 CInfGame::CanEquipInSlot: may the item go in this slot.

From the listing 0x5ba2e0..0x5bac67 and its two tables (0x5bac68 of 15 places,
0x5baca4 of 51 slots).  The sets put every type each slot takes, and types it
does not take, through every one of the 51 slots, then the hands (two-handed
flag 2, thrown and launcher abilities, shields 0x2f 0x35 0x31 0x29, slot 10 as
the pair of a two-handed one), the quick slots (three refused names, no
ability, not usable, identified or not) and the two immunity lists of the
statistics in use (+0x72a4).  The items' own functions run for real; Demand and
Release of a resource are not in the compared stream, and the ability counts
(+0x14 of an item, stored anew by every GetAbilityCount) are planted right:
the exe also starts its ability loops when the answer is already no, where the
loop does nothing, and ours does not.

Not run: a quick slot with no item, for which the exe reads through the null
pointer at the end (0x5babd8); ours answers that it may.
"""
import accessor
import engine_rows
import item_rows
from item_rows import value

objects, size, fields = item_rows.real('new', 'other')
CASE = engine_rows.case(
    'CInfGame::CanEquipInSlot', 0x5BA2E0, '?CanEquipInSlot@CInfGame@@QAEHPAVCGameSprite@@FPAPAVCItem@@PAI@Z',
    ret='u32', chitin=True, lib=('mem_ours',),
    objects={'this': 'CInfGame', 'who': 'CGameSprite', 'effect': None, **objects}, size={'effect': 0x200, **size},
    fields={'live': ('who', 0x72A4, ('m_bAllowEffectListCall',), 4),
            'stats-item': ('who', 0x920 + 0x258, ('m_derivedStats', 'm_cImmunitiesItemEquip'), 0),
            'stats-type': ('who', 0x920 + 0x274, ('m_derivedStats', 'm_cImmunitiesItemTypeEquip'), 0),
            'temp-item': ('who', 0x1778 + 0x258, ('m_tempStats', 'm_cImmunitiesItemEquip'), 0),
            'temp-type': ('who', 0x1778 + 0x274, ('m_tempStats', 'm_cImmunitiesItemTypeEquip'), 0),
            **{'slot%d' % i: ('who', 0x4AD8 + 4 * i, ('m_equipment', 'm_items', 4 * i), 4) for i in range(51)},
            **fields},
    vtables={'effect': 'vt'}, args=[('sprite', 'val'), ('slot', 'val'), ('item', 'dword'), ('error', 'dword')],
    callees=item_rows.QUIET + ['UtilAssert', ('CheckIfSpriteCanUseItem', 'can', 'thiscall', ['addr', 'addr', 'out', 'u32']),
             ('CheckItemUsable', 'usable', 'thiscall', ['addr', 'addr']),
             ('ItemEquip', 'on-item', 'thiscall', ['resref', 'out', 'out']),
             ('ItemTypeEquip', 'on-type', 'thiscall', ['u32', 'out', 'out']),
             ('delete effect', 'gone', 'thiscall', ['u32'])],
    extra={**item_rows.QUIET_AT, 'vt': 0x8487CC, 'vt_ours': ('map', '??_7CGameEffect@@6B@'),
           'can': 0x5B9D20, 'can_ours': ('map', '?CheckIfSpriteCanUseItem@CInfGame@@QAEHPAVCGameSprite@@PAVCItem@@PAIH@Z'),
           'usable': 0x5BA080, 'usable_ours': ('map', '?CheckItemUsable@CInfGame@@QAEHPAVCGameSprite@@PAVCItem@@@Z'),
           'on-item': 0x4E7460, 'on-item_ours': ('map', '?OnList@CImmunitiesItemEquipList@@QAEHABVCResRef@@AAIAAPAVCGameEffect@@@Z'),
           'on-type': 0x4E7590, 'on-type_ours': ('map', '?OnList@CImmunitiesItemTypeEquipList@@QAEHIAAIAAPAVCGameEffect@@@Z'),
           'gone': 0x4533F0, 'gone_ours': ('map', '??_GCGameEffect@@UAEPAXI@Z')})
build = accessor.builder(CASE)


def ask(slot, new=None, item='&new', other=None, at=None, live=1, can=1, usable=1, by_item=0, by_type=0, **more):
    out = {'slot%d' % i: 0 for i in range(51)}
    for i in ([] if at is None else [at] if isinstance(at, int) else at):
        out['slot%d' % i] = '&other'
    listed = {1: 0x5151, 2: '&effect' if (by_item or by_type) == 2 else 0}
    return {**out, **value('new', **(new or {})), **value('other', **(other or {})), 'live': live,
            'sprite': '&who', 'slot': slot, 'item': item, 'error': 7,
            'out': {'CheckIfSpriteCanUseItem': 0x6161, 'ItemEquip': listed, 'ItemTypeEquip': listed},
            'ret': {'CheckIfSpriteCanUseItem': can, 'CheckItemUsable': usable, 'ItemEquip': by_item, 'ItemTypeEquip': by_type},
            **more}


HAND = [0x10, 0x11, 0x2C, 0x12, 0x13, 0x14, 0x45, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1A, 0x1B, 0x1D, 0x1E, 0x39]
SHIELD = [0x2F, 0x35, 0x31, 0x29]
TYPES = {0: [1, 0x46], 1: [0x3C, 0x3D, 0x42, 0x3E, 0x3F, 0x40, 0x41, 0x43, 0x44], 2: [3], 3: [4], 4: [0x20],
         5: [6, 0x49], 6: [7, 0x48], 7: [10], 8: [10], 11: [5, 0x1F, 0xE], 15: [0, 8, 0x23, 9, 0xB, 0xD, 0x47],
         43: [0xF] + HAND, 44: HAND + SHIELD}
STRANGE = {0: 2, 1: 0x45, 2: 4, 3: 3, 4: 0x1F, 5: 7, 6: 6, 7: 9, 8: 11, 11: 0xF, 15: 10, 43: 0x2F, 44: 0xF}
SWORD, BOW = dict(kind=0x14, abilities=(1,)), dict(kind=0xF, abilities=(4,))
SETS = {}
for slot, types in TYPES.items():
    for t in types + [STRANGE[slot], 0x1C, 0x100 + types[0]]:
        SETS['slot%d-type-%#x' % (slot, t)] = ask(slot, dict(kind=t, abilities=(1,)))
for slot in range(-1, 53):
    if slot not in (15, 16, 17):
        SETS['slot%d-empty-hand' % slot] = ask(slot, item=0, other=SWORD, at=(slot - 1, slot + 1) if 43 <= slot < 50 else None)
    SETS['slot%d-sword' % slot] = ask(slot, SWORD)
for slot in (12, 13, 14, 16, 17):
    first = 11 if slot < 15 else 15
    SETS.update({'slot%d-type-%#x' % (slot, t): ask(slot, dict(kind=t, abilities=(1,))) for t in TYPES[first]})
for slot, main in ((43, 1), (45, 1), (49, 1), (44, 0), (46, 0), (50, 0)):
    beside = slot + 1 if main else slot - 1
    for name, new in (('sword', SWORD), ('great', dict(SWORD, flags=2)), ('thrown', dict(kind=0x10, abilities=(1, 2))),
                      ('launcher', dict(kind=0x1B, abilities=(4,))), ('sling', dict(kind=0x12, abilities=(1, 4))),
                      ('bow', BOW), ('great-bow', dict(BOW, flags=2)), ('shield', dict(kind=0x31)), ('ring', dict(kind=10, abilities=(2,)))):
        for near, other in (('sword', SWORD), ('great', dict(SWORD, flags=2)), ('thrown', dict(kind=0x19, abilities=(1, 2))),
                            ('bow', BOW), ('shield', dict(kind=0x29))):
            if slot in (43, 44) or (name, near) in (('sword', 'great'), ('thrown', 'sword'), ('great', 'shield')):
                SETS['slot%d-%s-beside-%s' % (slot, name, near)] = ask(slot, new, other=other, at=beside)
SETS['fist-pair'] = ask(44, SWORD, other=dict(SWORD, flags=2), at=(10, 43))
SETS['fist-only'] = ask(44, SWORD, other=dict(SWORD, flags=2), at=(10,))
QUICK = dict(kind=9, abilities=(3,))
SETS.update({
    'may-not-use': ask(15, QUICK, can=0), 'bad-slot-first': ask(51, QUICK, can=0),
    'quick-not-usable': ask(15, QUICK, usable=0), 'quick-no-ability': ask(16, dict(kind=9)),
    'quick-dead-ability': ask(16, dict(kind=9, abilities=(0,))),
    **{'quick-' + n: ask(17, dict(QUICK, name=n)) for n in ('SCRL75', 'MISC3P', 'MISC86', 'scrl75', 'SCRL76', 'MISC3')},
    **{'quick-known-%d-flags-%#x' % (k, f): ask(15, dict(QUICK, known=k, flags=f)) for k in (0, 1, 2) for f in (0, 0x100, 0x200, 0x300)},
    **{'armor-immune-%s-%d-live-%d' % (w, v, live): ask(1, dict(kind=0x3C), live=live, **{w: v})
       for w in ('by_item', 'by_type') for v in (1, 2) for live in (0, 1)},
    'immune-and-wrong': ask(1, dict(kind=5), by_item=1),
})
