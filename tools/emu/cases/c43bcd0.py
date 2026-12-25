"""0x43BCD0 CBaldurMessage::OnMultiplayerSynchReply(INT, BYTE*, DWORD)

Client only: sets the client finished flag (+0xE1) and returns TRUE
(0x43BCD6..0x43BCF4).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnMultiplayerSynchReply',
    'short': 'CBaldurMessage OnMultiplayerSynchReply',
    'exe': 0x43BCD0,
    'ours': ('map', '?OnMultiplayerSynchReply@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

W = dict(nMsgFrom=2, pMessage=message(), dwSize=3)

SETS = {
    'client': dict(CLIENT, **W),
    'closed': {**CLIENT, **W, 'open': 0},
    'is_host': dict(HOST, **W),
}
