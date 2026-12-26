"""0x439610 CBaldurMessage::AnnounceJournalEntry(STRREF, INT, LONG)

Host only.  Payload {DWORD strref, INT chapter, LONG time}, 12 bytes, to every
player: name "", flags 0x300, type 106, subtype 65 (0x43969B..0x4396F7).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::AnnounceJournalEntry',
    'short': 'CBaldurMessage AnnounceJournalEntry',
    'exe': 0x439610,
    'ours': ('map', '?AnnounceJournalEntry@CBaldurMessage@@QAEEIHH@Z'),
}

build = message_fixture.builder([('strText', 'u32'), ('nChapter', 'u32'), ('nTime', 'u32')])

W = dict(strText=0x89ABCDEF, nChapter=3, nTime=-2)

SETS = {
    'send': dict(HOST, **W),
    'closed': {**HOST, **W, 'open': 0},
    'client': dict(CLIENT, **W),
}
