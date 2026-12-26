"""0x5BA080 CInfGame::CheckItemUsable: may this character use the scroll or wand.

From the listing 0x5ba080..0x5ba222.  Only item types 11 and 35 are looked at
(1 for any other).  1 as soon as one of the character's classes (+0x962) is not
forbidden (GetNotUsableBy); for cleric, monk, paladin and wizard the kit bits
that both the item (GetNotUsableBy2) and the character (+0x9c2) carry must be
empty too.  Else 2 for a rogue or bard with Use Magic Device above 0 (signed
byte +0xa72), else 0.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::CheckItemUsable', 0x5BA080, '?CheckItemUsable@CInfGame@@QAEHPAVCGameSprite@@PAVCItem@@@Z',
    ret='u32', objects={'this': 'CInfGame', 'a': 'CGameSprite', 'item': 'CItem'}, size={'item': 0x100},
    fields={'classes': ('a', 0x962, ('m_derivedStats', 'm_classMask'), 4),
            'kits': ('a', 0x9C2, ('m_derivedStats', 'm_nSpecialization'), 4),
            'device': ('a', 0xA72, ('m_derivedStats', 'm_nSkills', 14), 1)},
    args=[('who', 'val'), ('what', 'val')],
    callees=[('GetItemType', 'type', 'thiscall', []), ('GetNotUsableBy', 'by', 'thiscall', []),
             ('GetNotUsableBy2', 'by2', 'thiscall', [])],
    extra={'type': 0x4E97E0, 'type_ours': ('map', '?GetItemType@CItem@@QAEGXZ'),
           'by': 0x4E9C40, 'by_ours': ('map', '?GetNotUsableBy@CItem@@QAEIXZ'),
           'by2': 0x4E9CA0, 'by2_ours': ('map', '?GetNotUsableBy2@CItem@@QAEIXZ')})
build = accessor.builder(CASE)


def ask(classes, kits=0, bars=0x7FF, bars2=0, device=0, kind=11):
    return {'classes': classes, 'kits': kits, 'device': device, 'who': '&a', 'what': '&item',
            'ret': {'GetItemType': kind, 'GetNotUsableBy': bars, 'GetNotUsableBy2': bars2}}


SETS = {'type%d' % k: ask(1, kind=k) for k in (0, 10, 11, 12, 34, 35, 36)}
SETS['type-high-bits'] = ask(1, kind=0x10000 + 11)
for bit in range(11):
    c = 1 << bit
    SETS['class%d-free' % bit] = ask(c, bars=~c)
    SETS['class%d-barred' % bit] = ask(c, bars=c)
    SETS['class%d-kit-barred' % bit] = ask(c, 0xFFFFFF, ~c, 0xFFFFFF)
    SETS['class%d-other-kit' % bit] = ask(c, 0x8009, ~c, 0x7FF6)
    SETS['class%d-low-kits' % bit] = ask(c, 0x7F, ~c, 0x7F)
    SETS['class%d-high-kits' % bit] = ask(c, 0x1FFFF << 7, ~c, 0x1FFFF << 7)
    SETS['class%d-device' % bit] = ask(c, device=1)
SETS.update({'device-negative': ask(0x102, device=0x80), 'device-none': ask(0x102),
             'one-class-free': ask(0x11, bars=0x7EF), 'no-class': ask(0, bars=0)})
