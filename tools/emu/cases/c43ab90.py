"""0x43AB90 CBaldurMessage::AnnounceBiography(BYTE, CString)

Host only, and only with a host name (0x43AC45), though the message goes to
every player: name "", flags 0x300, type 98, subtype 67.  Payload {DWORD
length, text, BYTE party slot}, length + 5 bytes (0x43ACAC..0x43AD20).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::AnnounceBiography',
    'short': 'CBaldurMessage AnnounceBiography',
    'exe': 0x43AB90,
    'ours': ('map', '?AnnounceBiography@CBaldurMessage@@QAEEEVCString@@@Z'),
}

build = message_fixture.builder([('nFixedPartyId', 'u8'), ('szText', 'str')])

W = dict(szText=b'Beware the orcs', nFixedPartyId=5)
OK = HOST

SETS = {
    'send': dict(OK, **W),
    'empty_text': {**OK, **W, 'szText': b''},
    'one_letter': {**OK, **W, 'szText': b'x'},
    # the longest text that still fits the static buffer, and one more
    'static_buffer_full': {**OK, **W, 'szText': b'q' * (0x4000 - 5)},
    'heap_buffer': {**OK, **W, 'szText': b'q' * (0x4001 - 5)},
    'no_host': {**OK, **W, 'host_player': -1},
    'host_without_name': dict(OK, **W, players=(b'', b'Bob', b'', b'', b'', b'')),
    'closed': {**OK, **W, 'open': 0},
    'wrong_side': dict(CLIENT, **W),
}
