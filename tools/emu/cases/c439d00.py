"""0x439D00 CBaldurMessage::SendJournalEntryChangeToServer(CString, BYTE, INT, DWORD)

Client only.  Payload {DWORD length, text, BYTE character, INT chapter, DWORD
index}, length + 13 bytes, to the host: flags 0x200, type 106, subtype 99
(0x439E1B..0x439E89).  Ours left out the character byte (0x439E46), so the
chapter and the index sat one byte early and the last byte was whatever the
buffer held.  No host name: FALSE and nothing sent.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::SendJournalEntryChangeToServer',
    'short': 'CBaldurMessage SendJournalEntryChangeToServer',
    'exe': 0x439D00,
    'ours': ('map', '?SendJournalEntryChangeToServer@CBaldurMessage@@QAEEVCString@@EHI@Z'),
}

build = message_fixture.builder([
    ('szText', 'str'), ('nCharacter', 'u8'), ('nChapter', 'u32'), ('nIndex', 'u32')])

W = dict(szText=b'Beware the orcs', nCharacter=5, nChapter=3, nIndex=0x2A)
OK = {**CLIENT, 'host_player': 0}

SETS = {
    'send': dict(OK, **W),
    'empty_text': {**OK, **W, 'szText': b''},
    'one_letter': {**OK, **W, 'szText': b'x'},
    # the longest text that still fits the static buffer, and one more
    'static_buffer_full': {**OK, **W, 'szText': b'q' * (0x4000 - 13)},
    'heap_buffer': {**OK, **W, 'szText': b'q' * (0x4001 - 13)},
    'no_host': {**OK, **W, 'host_player': -1},
    'host_without_name': dict(OK, **W, players=(b'', b'Bob', b'', b'', b'', b'')),
    'closed': {**OK, **W, 'open': 0},
    'wrong_side': dict(HOST, **W),
}
