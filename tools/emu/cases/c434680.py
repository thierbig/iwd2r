"""0x434680 CBaldurMessage::OnCancelDialogRequestToServer(INT, BYTE*, DWORD)

Host only (0x4346AD, 0x4346B9).  When the sender's id (GetPlayerID, 0 for a slot
that is not visible) is the one that holds the dialog permission, the delay, the
flag and the id are cleared (0x4346F8..0x43471C).  The payload is not read.

Real callees, models and what is recorded: tools/emu/message_fixture.py.
"""
import message_fixture
from message_fixture import CLIENT, HOST, message

CASE = {
    **message_fixture.COMMON,
    'name': 'CBaldurMessage::OnCancelDialogRequestToServer',
    'short': 'CBaldurMessage OnCancelDialogRequestToServer',
    'exe': 0x434680,
    'ours': ('map', '?OnCancelDialogRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
}

build = message_fixture.builder([('nMsgFrom', 'u32'), ('pMessage', 'msg'), ('dwSize', 'u32')])

W = dict(nMsgFrom=1, pMessage=message(), dwSize=3, dialog_delay=40, dialog=1)

SETS = {
    'holder': dict(HOST, **W, dialog_id=0x2222),
    'someone_else': dict(HOST, **W, dialog_id=0x3333),
    # a sender that is no longer visible has id 0, which matches "nobody"
    'invisible_sender': dict(HOST, **W, dialog_id=0, visible=(1, 0, 1, 1, 1, 1)),
    'closed': dict(HOST, **W, dialog_id=0x2222, open=0),
    'client': dict(CLIENT, **W, dialog_id=0x2222),
}
