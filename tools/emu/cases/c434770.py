"""0x434770 CBaldurMessage::SendPauseRequestToServer(BOOLEAN, BOOLEAN)

Client only.  No host name (host slot -1, or an empty name): the pending dialog
request flag +0xD3 is cleared and FALSE is returned (0x4347F6).  Otherwise two
payload bytes, visual pause then the state wanted, go to the host: flags 0x200,
type 81, subtype 82 (0x434849..0x434879).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::SendPauseRequestToServer',
    'short': 'CBaldurMessage SendPauseRequestToServer',
    'exe': 0x434770,
    'ours': ('map', '?SendPauseRequestToServer@CBaldurMessage@@QAEEEE@Z'),
}

build = message_fixture.builder([('bVisualPause', 'u8'), ('bPauseToBeSetTo', 'u8')])

W = dict(bVisualPause=1, bPauseToBeSetTo=0)

SETS = {
    'send': dict(CLIENT, **W),
    'swapped': dict(CLIENT, bVisualPause=0, bPauseToBeSetTo=1),
    'no_host': {**CLIENT, **W, 'host_player': -1},
    'host_without_name': dict(CLIENT, **W, players=(b'Anna', b'Bob', b'', b'', b'', b'')),
    'closed': {**CLIENT, **W, 'open': 0},
    'is_host': dict(HOST, **W),
}
