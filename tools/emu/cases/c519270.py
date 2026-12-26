"""0x519270 CMultiplayerSettings::OnDropPlayer(idDroppedPlayer)

Clears the player's ready marks, gives his party slots to the host and
empties the ones that were being created (status 2) or had no character in
the game (status 1 with m_characters == -1, through the real
GetCharacterSlot 0x5BD650).  On the host the shared screens he controlled
come back: the dialog (mode 0x182 only, to 0x502), the store, and the world
map, where the host's screen also gets m_bInControl (0x51949D).  Last the
viewed-character slot of the player is reset through the real 0x518580.

Not covered: a dropped id the network no longer knows.  The exe then
stores through index -1 (0x518637), ours leaves it out.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::OnDropPlayer',
    'short': 'mpset OnDropPlayer',
    'exe': 0x519270,
    'ours': ('map', '?OnDropPlayer@CMultiplayerSettings@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [('idDroppedPlayer', inp['id'])])


THIS = mp.fields(m_pnPlayerReady=(0x101, 0x202, 0x303, 0x202, 0, 0),
                 m_pnCharacterControlledByPlayer=(0x202, 0x202, 0x101, 0x202, 0x303, 0x202),
                 m_pnCharacterStatus=(2, 1, 2, 0, 1, 1), m_nHostPermittedDialogDelay=9,
                 field_AC=(1, 2, 3, 4, 5, 6))
W = dict(this=THIS, id=0x202)


def held(**kw):
    return dict(W, this={**THIS, **mp.fields(**kw)})


DIALOG = held(m_bHostPermittedDialog=1, m_idHostPermittedDialog=0x202)
STORE = held(m_bHostPermittedStore=1, m_idHostPermittedStore=0x202)

SETS = {
    'slots': W,
    'client': dict(W, host=0, hostnum=2, local=0),
    'client-no-host': dict(W, host=0, hostnum=-1),
    'other-host-slot': dict(W, hostnum=2, local=2),
    'invisible': dict(W, id=0x404),
    'dialog': dict(DIALOG, mode=0x182),
    'dialog-other-mode': dict(DIALOG, mode=0x183),
    'dialog-not-permitted': dict(held(m_idHostPermittedDialog=0x202), mode=0x182),
    'dialog-other-player': dict(held(m_bHostPermittedDialog=1, m_idHostPermittedDialog=0x303),
                                mode=0x182),
    'dialog-client': dict(DIALOG, mode=0x182, host=0),
    'store': dict(STORE, active='store'),
    'store-closed': STORE,
    'store-not-permitted': dict(held(m_idHostPermittedStore=0x202), active='store'),
    'world-map': dict(W, active='map', pending=0x202),
    'world-map-other-player': dict(W, active='map', pending=0x303),
    'world-map-closed': dict(W, pending=0x202),
    'dialog-and-store': dict(held(m_bHostPermittedDialog=1, m_idHostPermittedDialog=0x202,
                                  m_bHostPermittedStore=1, m_idHostPermittedStore=0x202),
                             mode=0x182, active='store'),
}
