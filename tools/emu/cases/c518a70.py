"""0x518A70 CMultiplayerSettings::SetCharacterReady(nCharacterSlot, bReady, bFlush)

The host stores the ready byte and sends the settings when bFlush; a client
asks the server.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetCharacterReady',
    'short': 'mpset SetCharacterReady',
    'exe': 0x518A70,
    'ours': ('map', '?SetCharacterReady@CMultiplayerSettings@@QAEXHEE@Z'),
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
        ('bReady', mp.flag(inp['ready'])),
        ('bFlush', mp.flag(inp['flush'])),
    ])


W = dict(slot=2, ready=1, flush=1)

SETS = {
    'ready': W,
    'not-ready': dict(W, ready=0, fill=1),
    'ready-is-2': dict(W, ready=2, slot=5),
    'no-flush': dict(W, flush=0),
    'client': dict(W, host=0),
    'client-off': dict(W, host=0, ready=0, slot=0),
    'closed': dict(W, open=0),
    'bad-slot': dict(W, slot=6),
    'bad-slot-negative': dict(W, slot=-1),
}
