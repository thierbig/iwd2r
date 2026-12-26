"""0x439400 CBaldurMessage::SendJournalEntryToServer(STRREF, INT, LONG)

Client only.  Payload {DWORD strref, INT chapter, LONG time}, 12 bytes, to the
host: flags 0x200, type 106, subtype 69 (0x439538..0x439578).  No host name:
FALSE and nothing sent.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::SendJournalEntryToServer',
    'short': 'CBaldurMessage SendJournalEntryToServer',
    'exe': 0x439400,
    'ours': ('map', '?SendJournalEntryToServer@CBaldurMessage@@QAEEIHH@Z'),
}

build = message_fixture.builder([('strText', 'u32'), ('nChapter', 'u32'), ('nTime', 'u32')])

W = dict(strText=0x89ABCDEF, nChapter=3, nTime=-2)

SETS = {
    'send': dict(CLIENT, **W),
    'no_host': {**CLIENT, **W, 'host_player': -1},
    'host_without_name': dict(CLIENT, **W, players=(b'Anna', b'Bob', b'', b'', b'', b'')),
    'closed': {**CLIENT, **W, 'open': 0},
    'is_host': dict(HOST, **W),
}
