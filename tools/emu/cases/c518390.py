"""0x518390 CMultiplayerSettings::SetPlayerReady(playerID, bValue, bFlush)

The ready list holds player ids.  TRUE puts the id in the first free entry
unless it is in the list (with no free entry and no match it asserts, "No
blank slot for new player!"); any other value clears every entry with the
id.  Settings go out only when the list changed.  A client sends the mark to
the server.
"""
import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::SetPlayerReady',
    'short': 'mpset SetPlayerReady',
    'exe': 0x518390,
    'ours': ('map', '?SetPlayerReady@CMultiplayerSettings@@QAEXIEE@Z'),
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
        ('playerID', inp['id']),
        ('bValue', mp.flag(inp['value'])),
        ('bFlush', mp.flag(inp['flush'])),
    ])


def ready(*ids):
    return mp.fields(m_pnPlayerReady=tuple(ids) + (0,) * (6 - len(ids)))


FULL = ready(1, 2, 3, 4, 5, 6)
W = dict(id=0x202, value=1, flush=1, this=ready(0x101))

SETS = {
    'add': W,
    'add-first': dict(W, this=ready()),
    'add-into-gap': dict(W, this=ready(0x101, 0, 0x303)),
    'already-after-gap': dict(W, this=ready(0x101, 0, 0x202)),
    'already-before-gap': dict(W, this=ready(0x202, 0, 0x303)),
    'last-entry': dict(W, this=ready(1, 2, 3, 4, 5)),
    'full': dict(W, this=FULL),
    'full-already': dict(W, id=6, this=FULL),
    'add-no-flush': dict(W, flush=0),
    'remove': dict(W, value=0, this=ready(0x101, 0x202)),
    'remove-twice': dict(W, value=0, this=ready(0x202, 0x101, 0x202, 0, 0, 0x202)),
    'remove-absent': dict(W, value=0),
    'remove-no-flush': dict(W, value=0, flush=0, this=ready(0x202)),
    'value-is-2': dict(W, value=2, this=ready(0x202)),
    'flush-is-2': dict(W, flush=2),
    'client': dict(W, host=0),
    'client-off': dict(W, host=0, value=0),
    'closed': dict(W, open=0),
}
