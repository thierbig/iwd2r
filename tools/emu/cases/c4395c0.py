"""0x4395C0 CBaldurMessage::OnSendJournalEntry(INT, BYTE*, DWORD)

Any open session.  Payload {strref, chapter, time} goes to the game's journal:
AddEntry(strref, chapter, time, 0) (0x4395D9..0x439603).  The "inside an
announcement" flags are left alone.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnSendJournalEntry',
    'short': 'CBaldurMessage OnSendJournalEntry',
    'exe': 0x4395C0,
    'ours': ('map', '?OnSendJournalEntry@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

W = dict(nMsgFrom=1, pMessage=message(0x89ABCDEF, 3, -2), dwSize=15)

SETS = {
    'host': dict(HOST, **W),
    'client': dict(CLIENT, **W),
    'closed': {**CLIENT, **W, 'open': 0},
}
