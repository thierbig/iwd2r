"""0x434480 CBaldurMessage::OnDialogRequestKillOrUse() -> BOOLEAN.

Client-side landing for the host's KILL_OR_USE question (ours
src/CMessage.cpp:6024): bails FALSE when the session is closed OR we
are the host (hosting == TRUE -- `cmp byte,1`, the row-9 polarity);
otherwise, when GetGameSave()->m_mode is NEITHER 386 NOR 1282, calls
CancelDialogRequestToServer(); TRUE either way.  The three stack args
(nMsgFrom, pMessage, dwSize) and `this` are unread on both sides.
Listing 0x434480..0x4344c3 (exe, verified; 18 instrs + 10 nops pad,
next function 0x4344d0):

    eax = [0x8cf6d8] g_pChitin
    dl = [eax+0x1032]; test -> 0x4344c1 bail (session closed)
    cmp byte [eax+0x1033], 1 -> je 0x4344c1 bail (hosting == TRUE)
    eax = [0x8cf6dc] g_pBaldurChitin
    edx = [eax+0x1c54] m_pObjectGame /* 1C54 */
    eax = [edx+0x43e2]  # GetObjectGame()->GetGameSave()->m_mode in ONE
                        # load: m_gameSave embedded at CInfGame+0x422c
                        # (src/CInfGame.h:616 static_assert) + m_mode at
                        # CGameSave+0x1b6 (src/CGameSave.h:35) -> 0x43e2
    cmp eax, 0x182 -> je 0x4344bc   (386: skip the cancel)
    cmp eax, 0x502 -> je 0x4344bc   (1282: skip the cancel)
    call 0x4344d0 CancelDialogRequestToServer (direct)
    0x4344bc: mov al,1; ret 0xc     TRUE
    0x4344c1: xor al,al; ret 0xc    bail FALSE

Fixture = c434350 minus the CString machinery (no temp string here):
the same two-global chitin plant (g_pChitin 0x8cf6d8 AND
g_pBaldurChitin 0x8cf6dc at ONE 0x1c58-byte block, chit+0x1c54 ->
infg) so the exe's two-hop deref lands on the same lane ours reaches
through the inline_ok getter stubs (GetObjectGame rets infg;
GetGameSave rets infg+0x422c, asserted via layout along with
CGameSave::m_mode 0x1b6 -- so the mode dword at infg+0x43e2 is read
by both sides, exe as [objgame+0x43e2], ours as
[GetGameSave()+0x1b6]).  CancelDialogRequestToServer (exe 0x4344d0
direct, ours out-of-line) is stubbed both sides, NOT inline_ok: the
mode-other set must show the call on both sides.  `this` and the
stack args are never read; pMessage still points at a real block.

Sets: mode-386 (skip), mode-1282 (skip), mode-other (FLIP: 7 ->
CancelDialogRequestToServer both sides), closed (bail), hosting
(hosting 1 == TRUE -> bail), hosting-2 (hosting 2 -> PROCEEDS past
the cmp-byte,1 guard -> mode gate; proves ours `== TRUE` agrees with
the exe on non-1 hosting).  Expected verdicts: all EQUAL (state
writes only land in this-lane-free fixture: nothing writes memory
except the exe/ours internals -- no member stores here; bails are
plain EQUAL).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnDialogRequestKillOrUse',
    'short': 'client KILL_OR_USE landing gates CancelDialog on m_mode',
    'exe': 0x434480,
    'ours': ('map', '?OnDialogRequestKillOrUse@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x20,           # `this` unused on both sides
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpb_orig': 0x8CF6DC,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'cd_orig': 0x4344D0,    # exe CancelDialogRequestToServer (direct)
        'cd_ours': ('map', '?CancelDialogRequestToServer@CBaldurMessage@@QAEEXZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'ggs_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chit = blk_alloc(0x1C58)   # one CBaldurChitin: session bytes + objgame
    infg = blk_alloc(0x43F0)   # CInfGame: m_gameSave 0x422c + m_mode 0x1b6
    pmsg = blk_alloc(0x10)     # pMessage (unread, but a real block)
    args = [blk_alloc(4) for _ in range(3)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(f'a{i}', args[i - 1], 4, 'val') for i in range(1, 4)])
    # all three stack args are unread on both sides; nType=2 (MSG_TYPE
    # KILL_OR_USE-ish), dwSize=0x51 arbitrary-but-real
    m.set_arg('a1', 0, pack('<I', 2))       # nMsgFrom
    m.set_arg('a2', 0, pack('<I', pmsg))    # pMessage
    m.set_arg('a3', 0, pack('<I', 0x51))    # dwSize

    mps_off = 0
    if side == 'ours':
        import layout
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == 0x1C54   # exe gate chain
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert ig['m_gameSave'][0] == 0x422C      # src/CInfGame.h:616
        gs = layout.our_offsets(pdb, 'CGameSave')
        assert gs['m_mode'][0] == 0x1B6           # src/CGameSave.h:35
        mps_off = ig['m_gameSave'][0]

    # -- plants (identical on both sides; ours reaches the session bytes
    #    / game-save pointer through the getter stubs instead) ----------
    m.uc.mem_write(a('chitin'), pack('<I', chit))
    m.uc.mem_write(a('gpb'), pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, pack('<B', inp['hosting']))
    m.uc.mem_write(chit + 0x1C54, pack('<I', infg))
    # the mode dword: exe reads it as [objgame+0x43e2]; ours as
    # [GetGameSave() + 0x1b6] -- same cell when the asserts hold
    m.uc.mem_write(infg + 0x422C + 0x1B6, pack('<I', inp['mode']))

    # -- stubs -------------------------------------------------------------
    # not inline_ok: the mode-other (FLIP) set must show this call on
    # both sides
    m.add_stub({'name': 'CBaldurMessage::CancelDialogRequestToServer',
                'kind': 'code', 'addr': a('cd'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines all four getters (byte loads / the folded
        # [objgame+0x1c54] and [objgame+0x43e2] loads); the stubs ret
        # the pre-planted blocks so ours' out-of-line calls land on the
        # same lanes.
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['hosting']},
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': infg},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetGameSave', 'kind': 'code',
                    'addr': addrs['ggs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': infg + mps_off}, 'inline_ok': True})
    return m


SETS = {
    # mode 386: in the skip set -> TRUE without CancelDialogRequestToServer
    'mode-386': dict(open=1, hosting=0, mode=386),
    # mode 1282 (0x502): the other skip value -> TRUE without the call
    'mode-1282': dict(open=1, hosting=0, mode=1282),
    # FLIP: any other mode -> CancelDialogRequestToServer on both sides,
    # still TRUE
    'mode-other': dict(open=1, hosting=0, mode=7),
    # closed session: FALSE, no calls past the guard
    'closed': dict(open=0, hosting=0, mode=386),
    # hosting == TRUE: client-only function -> FALSE
    'hosting': dict(open=1, hosting=1, mode=386),
    # hosting 2: exe `cmp byte,1` and ours `== TRUE` both DO NOT bail ->
    # proceeds into the mode gate -> TRUE without the call
    'hosting-2': dict(open=1, hosting=2, mode=386),
}
