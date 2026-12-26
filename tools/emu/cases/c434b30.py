"""0x434B30 CBaldurMessage::OnPauseAnnounceStatus(INT, BYTE*, DWORD)

Client only.  The hard pause byte at payload +0 is skipped; +1 is the new state,
+2 the pauser's id.  A world already in that state is first set to the opposite
one (0x434B66..0x434B78, so the toggle lands on it), then toggled with
(0, 0, id) (0x434B8F).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnPauseAnnounceStatus',
    'short': 'CBaldurMessage OnPauseAnnounceStatus',
    'exe': 0x434B30,
    'ours': ('map', '?OnPauseAnnounceStatus@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

W = dict(nMsgFrom=2, dwSize=9)

SETS = {
    'pause': dict(CLIENT, **W, pMessage=message(b'\x00\x01', 0x89ABCDEF)),
    'pause_again': dict(CLIENT, **W, pMessage=message(b'\x00\x01', 0x3333), paused=1),
    'resume': dict(CLIENT, **W, pMessage=message(b'\x01\x00', 0x3333), paused=1),
    'resume_again': dict(CLIENT, **W, pMessage=message(b'\x01\x00', 0x3333)),
    'closed': {**CLIENT, **W, 'pMessage': message(b'\x00\x01', 0x3333), 'open': 0},
    'is_host': dict(HOST, **W, pMessage=message(b'\x00\x01', 0x3333)),
}
