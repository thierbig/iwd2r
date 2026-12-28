"""0x6507A0 CUIControlEditMultiPlayerChat::OnEditReturn, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
Every block is reached.

Second read (Task 259): the listing is 12 straight-line instructions and
equals src/CUIControlFactory.cpp: g_pBaldurChitin->m_cBaldurMessage (+0x4888,
GetBaldurMessage inlined) .SendChatMessage(&sText) -> field_868 = "" -> a
temporary CString("") -> SetText through vtable slot 0x70 -> ~CString(sText) ->
ret 4.  Multiplayer chat code: the callee is named, not chased; it runs for
real in the five `real-*` sets, both of its arms (not connected: only the chat
buffer gets "You talking to me?"; connected: "[<player>]:  <text>" is
serialized into the static buffer 0x8D8FE4 and handed to CNetwork::SendMessage_).
Until 53421eaae world.py pointer() labelled the serialized line's "]:  " dword
as an object pointer (and added 0x100000 on our side), so 17 of 230 search
sets read DIFF on that label alone.

Without the fix (commit fa26d04c9) the sets draw-0, draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x6507A0, 130, 'CUIControlEditMultiPlayerChat', 'CUIControlEditMultiPlayerChat::OnEditReturn', real=('CBaldurMessage::SendChatMessage',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},                 # connected, player name empty: "[]:  A"
    'real-name': {'seed': 4},              # "[00TEST01]:  00TEST01"
    'real-default': {'seed': 5},           # "[default]:  00TEST01"
    'real-short': {'seed': 8},             # "[A]:  00TEST01"
    'real-potion': {'seed': 13},           # "[Potion]:  Potion"
}

def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
