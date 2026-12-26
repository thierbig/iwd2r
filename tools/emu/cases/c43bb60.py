"""0x43BB60 CBaldurMessage::OnMultiplayerSynchRequest(INT, BYTE*, DWORD)

Host only.  Stores the low byte of the sender as the client location (+0xE4),
clears client pending (+0xE0) and server finished (+0xE3), sets server pending
(+0xE2), then asks the main message object for client signal 53
(0x43BB7A..0x43BBAC).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnMultiplayerSynchRequest',
    'short': 'CBaldurMessage OnMultiplayerSynchRequest',
    'exe': 0x43BB60,
    'ours': ('map', '?OnMultiplayerSynchRequest@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

W = dict(nMsgFrom=4, pMessage=message(), dwSize=3)

SETS = {
    'host': dict(HOST, **W),
    'sender_minus_one': {**HOST, **W, 'nMsgFrom': -1},
    'closed': {**HOST, **W, 'open': 0},
    'client': dict(CLIENT, **W),
}
