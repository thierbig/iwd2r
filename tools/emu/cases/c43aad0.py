"""0x43AAD0 CBaldurMessage::OnSendBiography(INT, BYTE*, DWORD)

Any open session.  Payload {length, text, BYTE party slot}:
CInfGame::ChangeBiography(slot, text) (0x43AB0E..0x43AB60).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnSendBiography',
    'short': 'CBaldurMessage OnSendBiography',
    'exe': 0x43AAD0,
    'ours': ('map', '?OnSendBiography@CBaldurMessage@@QAEEHPAEI@Z'),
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
