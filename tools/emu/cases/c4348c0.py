"""0x4348C0 CBaldurMessage::OnPauseRequestToServer(INT, BYTE*, DWORD)

Host only.  The payload is the visual flag and the pause state wanted.  The
request is refused in game modes 0x182 and 0x502 (0x434946, 0x434954), while
someone holds the dialog permission (0x43495E), when the sender may not pause
(GetPermission(sender, 4), 0x434979) and when the world is both paused and hard
paused (0x43498F).  If it is allowed and the state differs from the world's, the
world toggles with (visual, 1, sender's id) (0x4349A3..0x4349D0).

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnPauseRequestToServer',
    'short': 'CBaldurMessage OnPauseRequestToServer',
    'exe': 0x4348C0,
    'ours': ('map', '?OnPauseRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

MAY = (0, 0, 0, 0, 1, 0, 0, 0)          # PAUSING is permission 4
MAY_NOT = (1, 1, 1, 1, 0, 1, 1, 1)
W = dict(nMsgFrom=3, pMessage=message(b'\x01\x01'), dwSize=5, perms=MAY, default_perms=MAY_NOT)

SETS = {
    'pause': dict(HOST, **W),
    'resume': {**HOST, **W, 'pMessage': message(b'\x00\x00'), 'paused': 1},
    'already_paused': dict(HOST, **W, paused=1),
    'already_running': {**HOST, **W, 'pMessage': message(b'\x01\x00')},
    'hard_paused': {**HOST, **W, 'pMessage': message(b'\x01\x00'), 'paused': 1, 'hard': 1},
    'hard_flag_alone': dict(HOST, **W, hard=1),
    'mode_182': dict(HOST, **W, mode=0x182),
    'mode_502': dict(HOST, **W, mode=0x502),
    'mode_other': dict(HOST, **W, mode=0x183),
    'dialog_held': dict(HOST, **W, dialog=1),
    'no_permission': {**HOST, **W, 'perms': MAY_NOT, 'default_perms': MAY},
    # a sender without an id is judged by the default permissions
    'invisible_sender': dict(HOST, **W, visible=(1, 1, 1, 0, 1, 1)),
    'invisible_allowed': {**HOST, **W, 'visible': (1, 1, 1, 0, 1, 1), 'default_perms': MAY},
    'closed': {**HOST, **W, 'open': 0},
    'client': dict(CLIENT, **W),
}
