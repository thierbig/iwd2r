"""0x519040 CMultiplayerSettings::SetListenToJoinOption(bListenToJoin, bFlush)

The host stores the option, passes it to the network (SetJoinEnabled, then
SetInSessionOptions) and sends the settings when bFlush; a client asks the
server.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetListenToJoinOption',
    'short': 'mpset SetListenToJoinOption',
    'exe': 0x519040,
    'ours': ('map', '?SetListenToJoinOption@CMultiplayerSettings@@QAEXEE@Z'),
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
        ('bListenToJoin', mp.flag(inp['listen'])),
        ('bFlush', mp.flag(inp['flush'])),
    ])


W = dict(listen=1, flush=1)

SETS = {
    'on': W,
    'off': dict(W, listen=0, fill=1),
    'no-flush': dict(W, flush=0),
    'flush-is-2': dict(W, flush=2, listen=2),
    'client': dict(W, host=0),
    'client-off': dict(W, host=0, listen=0),
    'closed': dict(W, open=0),
}
