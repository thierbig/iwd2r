"""0x5C20E0 CInfGame::CanEnterStore: may the party trade now.

From the listing 0x5c20e0..0x5c2243.  The members that are up (Animate) must
all be in one area (+0x1f0 of it); one that cannot be taken counts as
scattered, and the walk stops there.  Then CanSaveGame(error, 1, 1): its 0x4075
becomes 0x4e51, 0x4076 becomes 0x105, any other 0x2a5f.  Only then does a
scattered party give 0x50d2.

Not run: a member that is up but in no area.  The exe reads through the null
pointer there (0x5c2173); ours calls the party scattered.
"""
import accessor
import engine_rows
from engine_rows import take

CASE = engine_rows.case(
    'CInfGame::CanEnterStore', 0x5C20E0, '?CanEnterStore@CInfGame@@QAEHAAI@Z', ret='u32',
    objects={'this': 'CInfGame', 'a': 'CGameSprite', 'b': 'CGameSprite', 'inn': 'CGameArea', 'inn-again': 'CGameArea',
             'wood': 'CGameArea'},
    fields={**engine_rows.PARTY, 'a-area': ('a', 0x12, ('m_pArea',), 4), 'b-area': ('b', 0x12, ('m_pArea',), 4),
            **{n + '-name': (n, 0x1F0, ('m_resRef',), 8) for n in ('inn', 'inn-again', 'wood')}},
    args=[('error', 'dword')],
    callees=['GetDeny', 'ReleaseDeny', ('Animate', 'up', 'thiscall', []),
             ('CanSaveGame', 'can', 'thiscall', ['out', 'u8', 'u8'])],
    extra={'up': 0x728560, 'up_ours': ('map', '?Animate@CGameSprite@@QAEHXZ'),
           'can': 0x5AC110, 'can_ours': ('map', '?CanSaveGame@CInfGame@@QAEEAAIEE@Z')})
build = accessor.builder(CASE)
ref = lambda s: int.from_bytes(s.encode().ljust(8, b'\0'), 'little')


def ask(who=(1, 2), got=('&a', '&b'), a='&inn', b='&inn', up=1, can=1, error=0, deny=0):
    return {**take(who, *got, call='GetDeny', answers=deny, ret={'Animate': up, 'CanSaveGame': can},
                   out={'CanSaveGame': error}),
            'a-area': a, 'b-area': b, 'inn-name': ref('AR1001'), 'inn-again-name': ref('AR1001'),
            'wood-name': ref('AR1000'), 'error': 7}


SETS = {
    'together': ask(), 'same-name': ask(b='&inn-again'), 'apart': ask(b='&wood'), 'other-is-down': ask(b='&wood', up=[1, 0]),
    'first-is-down': ask(a='&wood', up=[0, 1]), 'all-down': ask(up=0), 'nobody': ask((), ()),
    'gone': ask(deny=[1, 0]), 'second-gone': ask(deny=[0, 1]), 'held': ask(got=(0, 0, '&a', '&b'), deny=[4, 5, 0, 0]),
    'stops-at-the-first': ask((1, 2, 3), ('&a', '&b', '&a'), b='&wood'),
    **{'may-not-%#x%s' % (e, '-apart' if b != '&inn' else ''): ask(can=0, error=e, b=b)
       for e in (0x4075, 0x4076, 0x4077, 0x4074, 0) for b in ('&inn', '&wood')},
}
