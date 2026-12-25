"""0x518710 CMultiplayerSettings::SetCharacterControlledByPlayer(nCharacterSlot, nPlayerSlot, bFlush, bCharacterUpdate)

Gives a party slot to a player.  On the host: a slot whose character is
still being created (status 2, 0x5187F4 je) or a player slot without a
visible player is left alone.  For a new controller in a running game the
character (m_characters by slot, 0x518859, not the portrait order) is sent
CMessage101 and stopped under GetDeny, retried while SHARED or DENIED; a
finished character (status 1) is also passed on when bCharacterUpdate; then
the new id is stored.  Settings go out when bFlush, and without the
arbitration lock the character is offered to its controller (0x518A10).
A client sends the request to the server by player name.

The two orders are planted differently, so taking the id from the wrong
one is a DIFF.  Player slot -1: the exe reads the byte in front of the
visibility flags, ours does not ask; both end with "no player".
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetCharacterControlledByPlayer',
    'short': 'mpset SetCharacterControlledByPlayer',
    'exe': 0x518710,
    'ours': ('map', '?SetCharacterControlledByPlayer@CMultiplayerSettings@@QAEXHHEE@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': mp.EXTRA,
}


def build(side, inp, pe, addrs, ctx):
    return mp.build(side, inp, pe, addrs, [
        ('nCharacterSlot', inp['slot']),
        ('nPlayerSlot', inp['player']),
        ('bFlush', mp.flag(inp['flush'])),
        ('bCharacterUpdate', mp.flag(inp['update'])),
    ])


THIS = mp.fields(m_pnCharacterStatus=(1, 1, 2, 0, 1, 1),
                 m_pnCharacterControlledByPlayer=(0x101, 0x101, 0x101, 0x101, 0x202, 0x101))
W = dict(this=THIS, slot=1, player=1, flush=1, update=1)
LOCKED = {**THIS, **mp.fields(m_bArbitrationLockStatus=1)}

SETS = {
    'hand-over': W,
    'no-update': dict(W, update=0),
    'no-flush': dict(W, flush=0),
    'flush-is-2': dict(W, flush=2, update=2),
    'locked': dict(W, this=LOCKED),
    'not-loaded': dict(W, loaded=0),
    'being-created': dict(W, slot=2),
    'empty-slot': dict(W, slot=3),
    'same-controller': dict(W, slot=4),
    'slot-without-character': dict(W, slot=5),
    'no-player': dict(W, player=4),
    'invisible-player': dict(W, player=3),
    'player-minus-1': dict(W, player=-1),
    'deny-retries': dict(W, deny=(4, 5, 0)),
    'deny-fails': dict(W, deny=(3,)),
    'client': dict(W, host=0),
    'client-invisible': dict(W, host=0, player=3, flush=0),
    'client-minus-1': dict(W, host=0, player=-1, update=0),
    'closed': dict(W, open=0),
    'bad-slot': dict(W, slot=6),
    'bad-slot-negative': dict(W, slot=-1),
    'bad-player': dict(W, player=6),
    'bad-player-negative': dict(W, player=-2),
}
