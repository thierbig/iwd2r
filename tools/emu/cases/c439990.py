"""0x439990 CBaldurMessage::OnSendJournalUserEntry(INT, BYTE*, DWORD)

Any open session.  Payload {length, text, BYTE character, chapter, time, index}
goes to the game's journal: InsertEntryAfter(text, index, chapter, time,
character, 0) (0x4399CC..0x439A41).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnSendJournalUserEntry',
    'short': 'CBaldurMessage OnSendJournalUserEntry',
    'exe': 0x439990,
    'ours': ('map', '?OnSendJournalUserEntry@CBaldurMessage@@QAEEHPAEI@Z'),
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
