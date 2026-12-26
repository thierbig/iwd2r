"""0x5AF160 CInfGame::SwapCharacters: two characters change places in marching order.

From the listing 0x5af160..0x5af350.  Both places must be inside the party
(unsigned), else it asserts.  The ids at +0x382e change places; then the
character now at the second place and the one now at the first have their tool
tips set, each held meanwhile.  A character that is missing ends it there.
When place 0 took part, the new leader says his "selected" line:
CMessagePlaySound 2 (the byte at 0x85bb65), text on, circle off.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::SwapCharacters', 0x5AF160, '?SwapCharacters@CInfGame@@QAEXII@Z', chitin=True,
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite'}, fields=engine_rows.PARTY,
    args=[('one', 'val'), ('two', 'val')],
    messages={0x84C348: ('CMessagePlaySound', {
        **engine_rows.FROM_TO, 'text': (0xC, ('m_showText',), 4), 'circle': (0x10, ('m_showCircle',), 4),
        'sound': (0x14, ('m_soundId',), 1)})},
    callees=['UtilAssert', 'GetDeny', 'ReleaseDeny', 'AddMessage',
             ('FetchCommonStrings', 'fetch', 'thiscall', []), ('GetNameRef', 'name', 'thiscall', []),
             ('UpdatePortraitToolTip', 'tip', 'thiscall', ['u32', 'u32'])],
    extra={'fetch': 0x70EC00, 'fetch_ours': ('map', '?FetchCommonStrings@CGameSprite@@QAEXXZ'),
           'name': 0x71F820, 'name_ours': ('map', '?GetNameRef@CGameSprite@@QAEIXZ'),
           'tip': 0x5AFE90, 'tip_ours': ('map', '?UpdatePortraitToolTip@CInfGame@@QAEXII@Z')})
CASE['fields']['handler'] = ('chitin', 0x4980, ('m_cMessageHandler',), 0)
build = accessor.builder(CASE)


def ask(one, two, *got, answers=0, who=(1, 2, 3, 4)):
    return {**take(who, *(got or ('&a', '&b')), call='GetDeny', answers=answers,
                   ret={'GetNameRef': lambda seen: {'a': 501, 'b': 502}[seen[0]]}), 'one': one, 'two': two}


SETS = {
    'leader-and-second': ask(0, 1), 'second-and-leader': ask(1, 0), 'behind': ask(2, 3), 'far': ask(3, 0),
    'same-place': ask(2, 2), 'leader-himself': ask(0, 0), 'past-the-party': ask(1, 4), 'minus-one': ask(-1, 0),
    'held': ask(0, 1, 0, '&a', 0, '&b', answers=[4, 0, 5, 0]), 'first-gone': ask(0, 1, 0, answers=[1]),
    'second-gone': ask(0, 1, '&a', 0, answers=[0, 2]),
}
