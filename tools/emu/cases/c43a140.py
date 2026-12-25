"""0x43A140 CBaldurMessage::OnAnnounceJournalEntryChange(INT, BYTE*, DWORD)

As OnSendEntryJournalChange 0x439EE0, with the flag at +3 set around
ChangeEntry (0x43A1BB, 0x43A1E2).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnAnnounceJournalEntryChange',
    'short': 'CBaldurMessage OnAnnounceJournalEntryChange',
    'exe': 0x43A140,
    'ours': ('map', '?OnAnnounceJournalEntryChange@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

TEXT = b'Beware the orcs'
TAIL = (b'\x05', 3, 0x2A)
W = dict(nMsgFrom=1, pMessage=message(len(TEXT), TEXT, *TAIL), dwSize=3 + 4 + len(TEXT) + 9)

SETS = {
    'host': dict(HOST, **W),
    'client': dict(CLIENT, **W),
    'empty_text': dict(HOST, nMsgFrom=1, pMessage=message(0, *TAIL), dwSize=7 + 9),
    'closed': {**HOST, **W, 'open': 0},
}
