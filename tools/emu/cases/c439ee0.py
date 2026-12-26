"""0x439EE0 CBaldurMessage::OnSendEntryJournalChange(INT, BYTE*, DWORD)

Any open session.  Payload {length, text, BYTE character, chapter, index} goes
to the game's journal: ChangeEntry(index, text, chapter, character)
(0x439F1C..0x439F82).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnSendEntryJournalChange',
    'short': 'CBaldurMessage OnSendEntryJournalChange',
    'exe': 0x439EE0,
    'ours': ('map', '?OnSendEntryJournalChange@CBaldurMessage@@QAEEHPAEI@Z'),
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
