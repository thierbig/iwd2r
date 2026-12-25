"""0x43AD80 CBaldurMessage::OnAnnounceBiography(INT, BYTE*, DWORD)

As OnSendBiography 0x43AAD0, with the flag at +5 set around ChangeBiography
(0x43ADE8, 0x43AE0C).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnAnnounceBiography',
    'short': 'CBaldurMessage OnAnnounceBiography',
    'exe': 0x43AD80,
    'ours': ('map', '?OnAnnounceBiography@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

TEXT = b'Beware the orcs'
TAIL = (b'\x05',)
W = dict(nMsgFrom=1, pMessage=message(len(TEXT), TEXT, *TAIL), dwSize=3 + 4 + len(TEXT) + 1)

SETS = {
    'host': dict(HOST, **W),
    'client': dict(CLIENT, **W),
    'empty_text': dict(HOST, nMsgFrom=1, pMessage=message(0, *TAIL), dwSize=7 + 1),
    'closed': {**HOST, **W, 'open': 0},
}
