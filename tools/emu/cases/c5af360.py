"""0x5AF360 CInfGame::UpdatePortrait: has a portrait redrawn.

From the listing 0x5af360..0x5af416.  Place -1 does nothing, nor does any of the
screens without portraits (g_pBaldurChitin +0x1c5c, +0x1c94, +0x1c9c, +0x1c7c) while it is the active engine (+0x3c4).  Otherwise the
control with the place's number in the asked panel of that engine's manager, or
in panel 1 when there is no such panel, gets the virtual call at +0x50.

Not run: a fifth screen, +0x1c90 (the multiplayer lobby, built at 0x423c53),
that the exe also passes over; ours does not have that screen.
"""
import accessor
import engine_rows

CASE = engine_rows.case(
    'CInfGame::UpdatePortrait', 0x5AF360, '?UpdatePortrait@CInfGame@@QAEXFI@Z', chitin=True,
    objects={'this': 'CInfGame', 'screen': 'CBaldurEngine', 'panel': 'CUIPanel', 'control': 'CUIControlButton'},
    size={'screen': 0x200, 'panel': 0x200, 'control': 0x200},
    fields={'active': ('chitin', 0x3C4, ('pActiveEngine',), 4),
            'manager': ('screen', 0x30, ('m_cUIManager',), 0),
            **{name: ('chitin', at, (member,), 4) for name, at, member in (
                ('projector', 0x1C5C, 'm_pEngineProjector'), ('single', 0x1C94, 'm_pEngineSinglePlayer'), ('map', 0x1C9C, 'm_pEngineWorldMap'),
                ('save', 0x1C7C, 'm_pEngineSave'))}},
    vtables={'screen': 'vt', 'control': 'vtc'}, args=[('place', 'val'), ('panel-id', 'val')],
    callees=[('GetPanel', 'panel', 'thiscall', ['u32']), ('GetControl', 'control', 'thiscall', ['u32']),
             ('InvalidateRect', 'call', 'thiscall', [])],
    # the real tables of CScreenWorld and CUIControlButton
    extra={'vt': 0x85A250, 'vt_ours': ('map', '??_7CScreenWorld@@6B@'),
           'vtc': 0x84C984, 'vtc_ours': ('map', '??_7CUIControlButton@@6B@'),
           'panel': 0x4D4000, 'panel_ours': ('map', '?GetPanel@CUIManager@@QAEPAVCUIPanel@@I@Z'),
           'control': 0x4D2CA0, 'control_ours': ('map', '?GetControl@CUIPanel@@QAEPAVCUIControlBase@@I@Z'),
           'call': 0x004D56A0, 'call_ours': ('map', '?InvalidateRect@CUIControlButton@@UAEXXZ')})
build = accessor.builder(CASE)


def ask(place=2, panel_id=5, panels='&panel', control='&control', **who):
    return {'active': '&screen', 'projector': 0, 'single': 0, 'map': 0, 'save': 0,
            **who, 'place': place, 'panel-id': panel_id,
            'ret': {'GetPanel': panels, 'GetControl': control}}


SETS = {
    'plain': ask(), 'first': ask(0, 1), 'word': ask(0x30002), 'no-place': ask(-1), 'no-place-word': ask(0xFFFF),
    'panel-one-instead': ask(panels=[0, '&panel']), 'no-panel': ask(panels=0), 'no-control': ask(control=0),
    'panel-one-no-control': ask(panels=[0, '&panel'], control=0),
    **{'on-' + n: ask(**{n: '&screen'}) for n in ('projector', 'single', 'map', 'save')},
}
