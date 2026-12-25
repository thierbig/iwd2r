"""0x439740 CBaldurMessage::OnAnnounceJournalEntry(INT, BYTE*, DWORD)

As OnSendJournalEntry 0x4395C0, with the flag at +3 set around AddEntry
(0x439772, 0x439791) so that the journal does not send the entry back.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnAnnounceJournalEntry',
    'short': 'CBaldurMessage OnAnnounceJournalEntry',
    'exe': 0x439740,
    'ours': ('map', '?OnAnnounceJournalEntry@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

W = dict(nMsgFrom=1, pMessage=message(0x89ABCDEF, 3, -2), dwSize=15)

SETS = {
    'host': dict(HOST, **W),
    'client': dict(CLIENT, **W),
    'closed': {**CLIENT, **W, 'open': 0},
}
