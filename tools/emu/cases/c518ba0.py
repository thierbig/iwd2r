"""0x518BA0 CMultiplayerSettings::SignalCharacterStatus(nCharacterSlot, nStatus, bLocalMessage, bFlush)

The host takes the ready mark off the slot and acts on the signal (jump
table 0x518E98): 8 creation started -> status 2, 9 cancelled and 12 deleted
-> status 0, each clearing the slot when another player controls it; 10
created and 11 imported -> status 1 for its own or a local message, else
the character is asked from its player.  Settings go out when bFlush.  A
client reports the signal only for a slot of its own.  The host's own slot
number is read as a byte (0x518C33, 0x518C7C).
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SignalCharacterStatus',
    'short': 'mpset SignalCharacterStatus',
    'exe': 0x518BA0,
    'ours': ('map', '?SignalCharacterStatus@CMultiplayerSettings@@QAEXHEEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [
        ('nCharacterSlot', inp['slot']),
        ('nStatus', mp.flag(inp['status'])),
        ('bLocalMessage', mp.flag(inp['here'])),
        ('bFlush', mp.flag(inp['flush'])),
    ])


THIS = mp.fields(m_pnCharacterControlledByPlayer=(0x101, 0x202, 0, 0x404, 0x101, 0x303),
                 m_pbCharacterReady=(1,) * 6, m_pnCharacterStatus=(7,) * 6)
W = dict(this=THIS, slot=1, status=8, here=0, flush=1)

SETS = {
    **{f'{who}-{n}': dict(W, slot=slot, status=n)
       for who, slot in (('own', 0), ('other', 1)) for n in (7, 8, 9, 10, 11, 12, 13)},
    'status-0': dict(W, status=0),
    'local-message-10': dict(W, status=10, here=1),
    'local-message-11': dict(W, status=11, here=2),
    'nobody-8': dict(W, slot=2),
    'nobody-10': dict(W, slot=2, status=10),
    'invisible-11': dict(W, slot=3, status=11),
    'no-local-slot-10': dict(W, slot=2, status=10, local=-1, local_id=0x101),
    'no-flush': dict(W, flush=0),
    'client-own': dict(W, host=0, local=1),
    'client-other': dict(W, host=0, local=1, slot=5),
    'client-nobody': dict(W, host=0, local=1, slot=2),
    'host-is-2': dict(W, host=2, slot=0),
    'closed': dict(W, open=0),
    'bad-slot': dict(W, slot=6),
    'bad-slot-negative': dict(W, slot=-1),
}
