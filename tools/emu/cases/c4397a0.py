"""0x4397A0 CBaldurMessage::SendJournalUserEntry(CString, BYTE, INT, LONG, DWORD)

Client only.  Payload {DWORD length, text, BYTE character, INT chapter, LONG
time, DWORD index}, length + 17 bytes, to the host: flags 0x200, type 106,
subtype 117 (0x4398BB..0x439935).  No host name: FALSE and nothing sent.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::SendJournalUserEntry',
    'short': 'CBaldurMessage SendJournalUserEntry',
    'exe': 0x4397A0,
    'ours': ('map', '?SendJournalUserEntry@CBaldurMessage@@QAEEVCString@@EHHI@Z'),
}

build = message_fixture.builder([
    ('szText', 'str'), ('nCharacter', 'u8'), ('nChapter', 'u32'), ('nTime', 'u32'), ('nIndex', 'u32')])

W = dict(szText=b'Beware the orcs', nCharacter=5, nChapter=3, nTime=-2, nIndex=0x2A)
OK = {**CLIENT, 'host_player': 0}

SETS = {
    'send': dict(OK, **W),
    'empty_text': {**OK, **W, 'szText': b''},
    'one_letter': {**OK, **W, 'szText': b'x'},
    # the longest text that still fits the static buffer, and one more
    'static_buffer_full': {**OK, **W, 'szText': b'q' * (0x4000 - 17)},
    'heap_buffer': {**OK, **W, 'szText': b'q' * (0x4001 - 17)},
    'no_host': {**OK, **W, 'host_player': -1},
    'host_without_name': dict(OK, **W, players=(b'', b'Bob', b'', b'', b'', b'')),
    'closed': {**OK, **W, 'open': 0},
    'wrong_side': dict(HOST, **W),
}
