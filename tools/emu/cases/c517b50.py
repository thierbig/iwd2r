"""0x517B50 CMultiplayerSettings::Unmarshal(pData, dwSize)

Reads the 207 bytes Marshal wrote, after the 3-byte message header.  In
order: the lock bytes; the default permissions, copied to all six players;
per player his id, his eight permissions (stored at the slot this machine
has for the id, and in the game's own copy when it is the local player),
his ready entry and a kicked id (KickPlayer(id, TRUE)); the refresh mark
(TRUE empties all six slots first); ready marks; status bytes, where a new
character is asked from the host unless this is the first connection without
the lock, and one that is gone is cleared; controllers; options; start
point; the two gore levels, which are reported back when the host's is
higher; the area name (at most 8); the difficulty, also into the game.

The received second gore level is only compared: the exe stores 0
(0x517EBC xor ebx,ebx / 0x517EBE).
"""
import struct

import mpsettings_model as mp

CASE = {
    'name': 'CMultiplayerSettings::Unmarshal',
    'short': 'mpset Unmarshal',
    'exe': 0x517B50,
    'ours': ('map', '?Unmarshal@CMultiplayerSettings@@QAEXPAEI@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': mp.THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': mp.EXTRA,
}


def message(ids=(0x101, 0x202, 0x303, 0, 0, 0), ready=(0x101, 0, 0x303, 0, 0, 0), kicked=(0,) * 6,
            refresh=0, lock=0, status=(1, 1, 1, 1, 0, 0), gore=1, goreopt=0, area=b'AR2000',
            length=None):
    out = b'\x11\x22\x33' + bytes((lock, 1)) + bytes((1, 0, 1, 0, 0, 1, 0, 1))
    for i in range(6):
        perms = bytes((0x35 >> i ^ n * i) & 1 for n in range(8))
        out += struct.pack('<I8s2I', ids[i], perms, ready[i], kicked[i])
    out += bytes((refresh,)) + bytes((1, 0, 1, 1, 0, 1)) + bytes(status)
    out += struct.pack('<6I', 0x202, 0x101, 0x303, 0x202, 0, 0x101) + bytes((3, 0, 1))
    out += struct.pack('<2i2I', 1234, -5, gore, goreopt)
    out += struct.pack('<B8s', len(area) if length is None else length, area)
    return out + struct.pack('<3i', 4, 50, -25)


def build(side, inp, pe, addrs, ctx):
    data = message(**inp.get('msg', {}))
    assert len(data) == 3 + 207
    return mp.build(side, inp, pe, addrs,
                    [('pData&', data), ('dwSize', len(data) + inp.get('size', 0))])


STATUS = mp.fields(m_pnCharacterStatus=(0, 1, 2, 1, 1, 0), m_bRefreshCharacters=1)
W = dict(host=0, hostnum=1, local=2, this=STATUS)
FIRST = {**STATUS, **mp.fields(m_bFirstConnected=1)}

SETS = {
    'plain': W,
    'provided-by-host': dict(W, host=1, hostnum=0, local=0),
    'other-order': dict(W, msg=dict(ids=(0x303, 0x101, 0x202, 0, 0, 0))),
    'unknown-ids': dict(W, msg=dict(ids=(0x999, 0x404, 0x101, 0x303, 0, 0x202))),
    'kicked': dict(W, msg=dict(kicked=(0, 0x101, 0, 0x404, 0, 0x202))),
    'refresh': dict(W, msg=dict(refresh=1)),
    'refresh-is-2': dict(W, msg=dict(refresh=2)),
    'statuses-off': dict(W, msg=dict(status=(0, 0, 0, 2, 5, 0))),
    'first-connected': dict(W, this=FIRST, msg=dict(lock=0)),
    'first-connected-locked': dict(W, this=FIRST, msg=dict(lock=1)),
    'gore-higher': dict(W, msg=dict(gore=2)),
    'gore-lower': dict(W, gore=5),
    'gore-option': dict(W, msg=dict(goreopt=1)),
    'gore-option-kept': dict(W, goreopt=3, msg=dict(goreopt=1)),
    'gore-both': dict(W, goreopt=1, msg=dict(gore=2, goreopt=2)),
    'gore-top-bit': dict(W, msg=dict(gore=0x80000000)),
    'area-8': dict(W, msg=dict(area=b'ABCDEFGH')),
    'area-empty': dict(W, msg=dict(area=b'')),
    'area-9': dict(W, msg=dict(area=b'ABCDEFGH', length=9), assert_text=False),
    'short': dict(W, size=-1),
    'long': dict(W, size=1),
}
