"""0x5AE020 CInfGame::ApplyPartyRoster, in a made-up world (tools/emu/world.py).

Two rosters, the party's and the one wanted: characters leave, join and swap
places, with and without the overflow list, as host, guest and alone.
"""
import world

GAME = 'chitin.m_pObjectGame'
CASE = world.case(0x5AE020, 4404, 'CInfGame', 'CInfGame::ApplyPartyRoster', self=GAME, clean=True, ret='BYTE',
                  real=('CAITrigger::operator=',))
NONE = 0xFFFFFFFF


def roster(seed, now, want, over=(), over_want=(), **more):
    """The party's six ids and its overflow, and the two lists wanted."""
    s = {f'{GAME}.m_characters[{i}]': v & NONE for i, v in enumerate(now)}
    s.update({f'arg0[{i}]': v & NONE for i, v in enumerate(want)})
    s.update({f'arg2[{i}]': v & NONE for i, v in enumerate(over_want)})
    s.update({f'{GAME}.m_characterOverflow.items[{i}]': v for i, v in enumerate(over)})
    s.update({f'{GAME}.m_characterOverflow.count': len(over), 'arg1': len(over_want),
              'arg0:type': 'array:INT:6', 'arg2:type': f'array:INT:{max(1, len(over_want))}',
              f'{GAME}.m_nCharacters': 3})
    s.update({f'GetDeny#{k}.ret': 0 for k in range(24)})
    s.update({f'{f}#{k}.ret': 1 for f in ('RemoveCharacterFromParty', 'AddCharacterToParty') for k in range(12)})
    s.update(more.pop('set', {}))
    return {'seed': seed, 'set': s}


HOST = 'chitin.cNetwork.m_bIsHost'
ALONE = {'chitin.cNetwork.m_nServiceProvider': 0}
A, B = (11, 22, 33, -1, -1, -1), (22, 33, 44, 55, -1, -1)
SETS = {
    'the same party': roster(1, A, A),
    'one leaves': roster(2, A, (11, 22, -1, -1, -1, -1), set={HOST: 1}),
    'one joins': roster(3, A, (11, 22, 33, 44, -1, -1), set={HOST: 1}),
    'others': roster(4, A, B, set={HOST: 1}),
    'others, guest': roster(5, A, B, set={HOST: 0}),
    'others, alone': roster(6, A, B, set={HOST: 0, **ALONE}),
    'all leave': roster(7, (1, 2, 3, 4, 5, 6), (-1,) * 6, set=ALONE),
    'all join': roster(8, (-1,) * 6, (1, 2, 3, 4, 5, 6), set=ALONE),
    'overflow leaves': roster(9, A, A, over=(7, 8), set=ALONE),
    'overflow joins': roster(10, A, A, over_want=(7, 8), set=ALONE),
    'overflow changes': roster(11, A, B, over=(7, 8, 9), over_want=(8, 10), set={HOST: 1}),
    'overflow kept': roster(12, A, A, over=(7, 8), over_want=(8, 7)),
    'no removal': roster(13, A, B, set={'RemoveCharacterFromParty#0.ret': 0}),
    'no addition': roster(14, A, B, set={'AddCharacterToParty#0.ret': 0}),
    'no removal from the overflow': roster(15, A, A, over=(7,), set={'RemoveCharacterFromParty#0.ret': 0}),
    'busy, then gone': roster(16, A, B, set={'GetDeny#0.ret': 1, 'GetDeny#1.ret': 2, 'GetDeny#2.ret': 3}),
    'joiner gone': roster(17, (-1,) * 6, B, set={'GetDeny#0.ret': 2, 'GetDeny#1.ret': 4}),
    'overflow gone': roster(18, A, A, over=(7,), set={'GetDeny#0.ret': 1, 'GetDeny#1.ret': 3}),
    'overflow joiner gone': roster(19, A, A, over_want=(7,), set={'GetDeny#0.ret': 2, 'GetDeny#1.ret': 3}),
}
SETS.update({f'others {k}': roster(k, A, B, over=(7,), over_want=(9,), set={HOST: k % 2, f'{GAME}.m_nCharacters': k % 7})
             for k in range(30, 46)})


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
