"""0x434A20 CBaldurMessage::PauseAnnounceStatus(BOOLEAN, BOOLEAN, PLAYER_ID)

Host only.  Payload {BYTE hard, BYTE paused, DWORD id at +2}, 6 bytes, to every
player: name "", flags 0x300, type 81, subtype 65 (0x434A7B..0x434AD7).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::PauseAnnounceStatus',
    'short': 'CBaldurMessage PauseAnnounceStatus',
    'exe': 0x434A20,
    'ours': ('map', '?PauseAnnounceStatus@CBaldurMessage@@QAEEEEI@Z'),
}

build = message_fixture.builder([
    ('bHardPauseStatus', 'u8'), ('bPauseStatus', 'u8'), ('idPauser', 'u32')])

W = dict(bHardPauseStatus=1, bPauseStatus=0, idPauser=0x89ABCDEF)

SETS = {
    'send': dict(HOST, **W),
    'swapped': dict(HOST, bHardPauseStatus=0, bPauseStatus=1, idPauser=2),
    'closed': {**HOST, **W, 'open': 0},
    'client': dict(CLIENT, **W),
}
