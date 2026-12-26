"""0x43BBC0 CBaldurMessage::MultiplayerSynchReply()

Host only.  Sends an empty message (NULL, 0) to the player at the stored client
location: flags 0x200, type 115, subtype 80 (0x43BC3A..0x43BC67); then clears
server pending and finished and sets the location to 0xFF.  A player without a
name (or no longer visible): FALSE, and nothing changes.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::MultiplayerSynchReply',
    'short': 'CBaldurMessage MultiplayerSynchReply',
    'exe': 0x43BBC0,
    'ours': ('map', '?MultiplayerSynchReply@CBaldurMessage@@QAEEXZ'),
}

build = message_fixture.builder([])

W = dict(m_nMultiplayerSynchClientLocation=4)

SETS = {
    'send': dict(HOST, **W),
    'invisible_player': dict(HOST, **W, visible=(1, 1, 1, 1, 0, 1)),
    'nameless_player': dict(HOST, **W, players=(b'Anna', b'Bob', b'Cy', b'Dee', b'', b'Fay')),
    'closed': {**HOST, **W, 'open': 0},
    'client': dict(CLIENT, **W),
}
