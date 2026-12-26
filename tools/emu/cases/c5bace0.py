"""0x5BACE0 CInfGame::GetNumQuickWeaponSlots: of the character at a place.

From the listing 0x5bace0..0x5bad63: the sprite's own answer (0x71c0a0) as a
word.

Not run: a missing sprite.  Both answer 0; the exe skips the release
(0x5bad2a) that ours still calls, and with this thread number (0) a release
does nothing.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::GetNumQuickWeaponSlots', 0x5BACE0, '?GetNumQuickWeaponSlots@CInfGame@@QAEFF@Z', ret='u16',
    chitin=True, args=[('place', 'val')], objects={'this': 'CInfGame', 'a': 'CGameSprite'},
    fields=engine_rows.PARTY,
    callees=['GetShare', 'ReleaseShare', ('GetNumQuickWeaponSlots', 'slots', 'thiscall', [])],
    extra={'slots': 0x71C0A0, 'slots_ours': ('map', '?GetNumQuickWeaponSlots@CGameSprite@@QAEHXZ')})
build = accessor.builder(CASE)


def ask(place, n, answers=0):
    return {**take([1, 2], *['&a'] * 4, answers=answers, ret={'GetNumQuickWeaponSlots': n}), 'place': place}


SETS = {'four': ask(0, 4), 'eight': ask(1, 8), 'wide': ask(1, 0x12345), 'held': ask(0, 4, [4, 5, 0]),
        'zero': ask(1, 0)}
