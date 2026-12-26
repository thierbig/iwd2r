"""0x5BD070 CInfGame::AddCharacterToParty: a creature joins the party.

From the listing 0x5bd070..0x5bd26a.  False for one that is already in it, for
a seventh and for one that cannot be taken.  Otherwise it leaves the allies
(+0x38a8), the familiars (+0x38c4) and the global creatures (+0x3848, the first
entry with its id); gets the asked place in marching order (the next one for -1
or past 5) and the first free slot (+0x3816); its portrait gets the tool tip and
is enabled; a dead one (0x800 of +0x5bc) stays visible for 4 * 8 ticks
(+0x60); the count goes up and panel 22/0 of the world screen is redrawn.
"""
import accessor
import engine_rows
from engine_rows import ids

CASE = engine_rows.case(
    'CInfGame::AddCharacterToParty', 0x5BD070, '?AddCharacterToParty@CInfGame@@QAEHHF@Z', ret='u32',
    chitin=True, objects={'this': 'CInfGame', 'a': 'CGameSprite', 'world': 'CScreenWorld', 'panel': 'CUIPanel'},
    fields={**engine_rows.PARTY, **engine_rows.portraits(**engine_rows.FIXED),
            'state': ('a', 0x5BC, ('m_baseStats', 'm_generalState'), 4),
            'visible': ('a', 0x60, ('m_canBeSeen',), 2), 'manager': ('world', 0x30, ('m_cUIManager',), 0),
            'world-screen': ('chitin', 0x1C88, ('m_pEngineWorld',), 4)},
    lists={'allies': ('this', 0x38A8, ('m_allies',)), 'familiars': ('this', 0x38C4, ('m_familiars',)),
           'creatures': ('this', 0x3848, ('m_lstGlobalCreatures',))},
    vtables={'world': 'vt'}, args=[('id', 'val'), ('place', 'val')],
    callees=['GetDeny', 'ReleaseDeny', ('GetNameRef', 'name', 'thiscall', []),
             ('UpdatePortraitToolTip', 'tip', 'thiscall', ['u32', 'u32']),
             ('SetFootstepChannel', 'foot', 'thiscall', []), ('EnablePortrait', 'enable', 'thiscall', ['u8', 'u32']),
             ('GetPanel_22_0', 'which', 'thiscall', []), ('GetPanel', 'panel', 'thiscall', ['u32']),
             ('InvalidateRect', 'redraw', 'thiscall', ['addr'])],
    extra={'vt': 0x85A250, 'vt_ours': ('map', '??_7CScreenWorld@@6B@'),
           'name': 0x71F820, 'name_ours': ('map', '?GetNameRef@CGameSprite@@QAEIXZ'),
           'tip': 0x5AFE90, 'tip_ours': ('map', '?UpdatePortraitToolTip@CInfGame@@QAEXII@Z'),
           'foot': 0x703270, 'foot_ours': ('map', '?SetFootstepChannel@CGameSprite@@QAEXXZ'),
           'enable': 0x5AFD90, 'enable_ours': ('map', '?EnablePortrait@CInfGame@@QAEXEH@Z'),
           'which': 0x693000, 'which_ours': ('map', '?GetPanel_22_0@CScreenWorld@@QAEIXZ'),
           'panel': 0x4D4000, 'panel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
           'redraw': 0x4D3810, 'redraw_ours': ('map', '?InvalidateRect@CUIPanel@@QAEXPBVCRect@@@Z')})
build = accessor.builder(CASE)


def ask(place=-1, ident=9, party=(1, 2), slots=None, allies=(), familiars=(), creatures=(), state=0, deny=0):
    return {**ids('portrait', *party), **ids('slot', *(party if slots is None else slots)), 'party': len(party),
            'allies': list(allies), 'familiars': list(familiars), 'creatures': list(creatures), 'state': state,
            'visible': 3, 'world-screen': '&world', 'id': ident, 'place': place, 'out': {'GetDeny': '&a'},
            'ret': {'GetDeny': deny, 'GetNameRef': 4321, 'GetPanel_22_0': 22, 'GetPanel': '&panel'}}


SETS = {
    'next': ask(), 'first': ask(party=()), 'sixth': ask(party=(1, 2, 3, 4, 5)), 'seventh': ask(party=(1, 2, 3, 4, 5, 6)),
    'in-party': ask(ident=2), 'chosen-place': ask(4), 'over-another': ask(0), 'place-six': ask(6),
    'place-seven': ask(7), 'free-slot-before': ask(slots=(1, -1, 2)), 'no-free-slot': ask(slots=(1, 2, 3, 4, 5, 6)),
    'an-ally': ask(allies=(7, 9, 8)), 'the-only-ally': ask(allies=(9,)), 'a-familiar': ask(familiars=(9, 5)),
    'a-creature': ask(creatures=(4, 9, 5, 9)), 'everywhere': ask(allies=(9, 1), familiars=(2, 9), creatures=(9,)),
    'dead': ask(state=0x800), 'other-states': ask(state=~0x800), 'gone': ask(allies=(9,), deny=2, creatures=(9,)),
    'held': ask(deny=[4, 5, 0]),
}
