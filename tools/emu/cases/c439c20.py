"""0x439C20 CBaldurMessage::OnAnnounceJournalUserEntry(INT, BYTE*, DWORD)

As OnSendJournalUserEntry 0x439990, with the flag at +3 set around
InsertEntryAfter (0x439CA6, 0x439CCC).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnAnnounceJournalUserEntry',
    'short': 'CBaldurMessage OnAnnounceJournalUserEntry',
    'exe': 0x439C20,
    'ours': ('map', '?OnAnnounceJournalUserEntry@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

TEXT = b'Beware the orcs'
TAIL = (b'\x05', 3, -2, 0x2A)
W = dict(nMsgFrom=1, pMessage=message(len(TEXT), TEXT, *TAIL), dwSize=3 + 4 + len(TEXT) + 13)

SETS = {
    'host': dict(HOST, **W),
    'client': dict(CLIENT, **W),
    'empty_text': dict(HOST, nMsgFrom=1, pMessage=message(0, *TAIL), dwSize=7 + 13),
    'closed': {**HOST, **W, 'open': 0},
}
