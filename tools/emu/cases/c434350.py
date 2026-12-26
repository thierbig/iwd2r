"""0x434350 CBaldurMessage::DialogRequestKillOrUse() -> BOOLEAN.

Host-side follow-up to a granted DIALOG permit (ours
src/CMessage.cpp:6001): the host asks the permitted player for
KILL_OR_USE confirmation.  Bails FALSE unless the session is open AND
hosting (note: plain nonzero test, not == TRUE -- the opposite side of
OnDialogReplyFromServer's client guard); looks up
location = cNetwork.FindPlayerLocationByID(
    GetObjectGame()->GetMultiplayerSettings()->m_idHostPermittedDialog,
    FALSE);
when found, sends MSG_SUBTYPE_DIALOG_KILL_OR_USE (75) to that player
via GetPlayerName + SendSpecificMessage(sPlayerName, SEND_GUARANTEED,
MSG_TYPE_DIALOG, 75, NULL, 0); otherwise calls
CancelDialogRequestToServer(); TRUE either way.
Listing 0x434350..0x434477 (exe, verified; 86 instrs + 3 nops pad):

    SEH prologue (handler 0x808f78); CString temp from the shared-empty
      global [0x8c1758] -> [esp+4] = entry-0x10 (inline, no call)
      edi = this
    dl = [g_pChitin 0x8cf6d8 + 0x1032]; test -> 0x434455 bail (closed)
    cl = [.. + 0x1033]; test -> 0x434455 bail (not hosting -- plain
      nonzero test, hosting-2 set)
    ecx = [0x8cf6dc] g_pBaldurChitin; ecx = [ecx+0x1c54] m_pObjectGame
      /* 1C54 */; ecx = [ecx+0x1c50]  # GetMultiplayerSettings
      (0x1bb2) + m_idHostPermittedDialog (0x9e) inlined into one load
    FindPlayerLocationByID 0x7a7320 on [g_pChitin+0x952]
      (m_idHostPermittedDialog, FALSE); cmp eax, -1 -> found arm
    not-found: call 0x4344d0 CancelDialogRequestToServer (direct)
    found: GetPlayerName 0x7a7240(location, &temp);
      SendSpecificMessage 0x7a84f0(&temp, [0x85e664]=0x200
      SEND_GUARANTEED, byte [0x84cf51]=68 MSG_TYPE_DIALOG,
      byte [0x84cf55]=75 MSG_SUBTYPE_DIALOG_KILL_OR_USE, NULL, 0)
    both arms + bail: dtor 0x7fcc1a(&temp); SEH unwind; ret
    found/not-found: mov al,1; bail: xor al,al

Fixture = c434110 clone minus the permission arithmetic: the session
getters inline on the exe and run as ours-only inline_ok stubs;
GetMultiplayerSettings inlines into the [objgame+0x1c50] load on the
exe and is an ours-only inline_ok stub retting infg + our
m_multiplayerSettings offset (asserted 0x1bb2, with
m_idHostPermittedDialog 0x9e so both sides read the same planted dword
at infg+0x1c50 -- the exe-image fact; 0x1bb2+0x9e == 0x1c50).
g_pBaldurChitin (exe 0x8cf6dc, ours map) is planted at the SAME chitin
block -- one CBaldurChitin instance in the real game -- with
m_pObjectGame (0x1c54, asserted on ours via layout) -> infg, so the
exe's two-hop deref [0x8cf6dc] -> +0x1c54 -> +0x1c50 lands on the same
planted dword.  FindPlayerLocationByID is
stubbed on BOTH sides (exe 0x7a7320 is a real callee, ours out-of-line
?...QAEHIE@Z): its ret drives the found/not-found branch -- the FLIP.
CancelDialogRequestToServer (exe 0x4344d0 direct call, ours
out-of-line) is stubbed both sides, NOT inline_ok, so the not-found
set shows the extra call on both sides.  SendSpecificMessage masks the
CString& slot (idx1) and pData (idx5 -- NULL here); GetPlayerName
masks its CString& out-slot.  CString temp: exe inline shared-empty
copy + real dtor 0x7fcc1a stubbed inline_ok both sides, ours default
ctor inline_ok ours-only (c4333c0 rule).  `this` unused on both
sides.  Constants asserted from real image bytes: MSG_TYPE_DIALOG 68
[0x84CF51], MSG_SUBTYPE_DIALOG_KILL_OR_USE 75 [0x84CF55],
SEND_GUARANTEED 0x200 [0x85E664].

Sets: found (location 3 -> GetPlayerName + SendSpecificMessage),
not-found (FLIP: FindPlayerLocationByID ret 3 -> -1 ->
CancelDialogRequestToServer), closed (bail), client (hosting 0 ->
bail), hosting-2 (hosting 2 passes the plain nonzero test -> proceeds
to the lookup).  Expected verdicts: found/not-found/hosting-2
EQUAL(state) (call-lane differences land in the stub records, not
memory; the temp CString is per-side stack), bails EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::DialogRequestKillOrUse',
    'short': 'host asks the permitted player KILL_OR_USE (75)',
    'exe': 0x434350,
    'ours': ('map', '?DialogRequestKillOrUse@CBaldurMessage@@QAEEXZ'),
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
        'fpli_orig': 0x7A7320,  # exe CNetwork::FindPlayerLocationByID
        'fpli_ours': ('map', '?FindPlayerLocationByID@CNetwork@@QAEHIE@Z'),
        'gpn_orig': 0x7A7240,   # exe CNetwork::GetPlayerName
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'ssm_orig': 0x7A84F0,   # exe CNetwork::SendSpecificMessage
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'cd_orig': 0x4344D0,    # exe CancelDialogRequestToServer (direct)
        'cd_ours': ('map', '?CancelDialogRequestToServer@CBaldurMessage@@QAEEXZ'),
        'dtor_orig': 0x7FCC1A,      # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'ty_orig': 0x84CF51,        # MSG_TYPE_DIALOG
        'ty_ours': ('map', '?MSG_TYPE_DIALOG@CBaldurMessage@@2EB'),
        'st_orig': 0x84CF55,        # MSG_SUBTYPE_DIALOG_KILL_OR_USE
        'st_ours': ('map',
                    '?MSG_SUBTYPE_DIALOG_KILL_OR_USE@CBaldurMessage@@2EB'),
        'sga_orig': 0x85E664,       # SEND_GUARANTEED
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chit = blk_alloc(0x1C58)   # one CBaldurChitin: +0x952 network receiver,
    #                            +0x1032/+0x1033 session bytes, +0x1c54 objgame
    infg = blk_alloc(0x1C60)   # CInfGame: CMultiplayerSettings 0x1bb2,
    #                            m_idHostPermittedDialog at 0x1bb2+0x9e
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # -- image constants (asserted, never planted) ------------------------
    for k, want in (('ty', 68), ('st', 75)):
        got = m.uc.mem_read(a(k), 1)[0]
        assert got == want, f'{k}: {got:#x} != {want:#x}'
    got = struct.unpack('<I', m.uc.mem_read(a('sga'), 4))[0]
    assert got == 0x200, f'sga: {got:#x} != 0x200'

    mps_off = 0
    if side == 'ours':
        import layout
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == 0x1C54   # exe gate chain
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert ig['m_multiplayerSettings'][0] == 0x1BB2
        ms = layout.our_offsets(pdb, 'CMultiplayerSettings')
        assert ms['m_idHostPermittedDialog'][0] == 0x9E
        mps_off = ig['m_multiplayerSettings'][0]

    # -- plants (identical on both sides; ours reaches the session
    #    bytes / mps pointer through the getter stubs instead) ----------
    m.uc.mem_write(a('chitin'), pack('<I', chit))
    m.uc.mem_write(a('gpb'), pack('<I', chit))
    m.uc.mem_write(chit + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, pack('<B', inp['hosting']))
    m.uc.mem_write(chit + 0x1C54, pack('<I', infg))
    m.uc.mem_write(infg + 0x1BB2 + 0x9E, pack('<I', inp['id']))

    # -- stubs -------------------------------------------------------------
    # exe 0x7a7320 is a real callee on the exe side; its ret drives the
    # found/not-found branch (the FLIP).
    m.add_stub({'name': 'CNetwork::FindPlayerLocationByID',
                'kind': 'code', 'addr': a('fpli'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': inp['location'] & 0xFFFFFFFF}})
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': a('gpn'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # idx2 = CString& temp: per-side stack slot
                'arg_masks': [None, None, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # idx1 = CString& slot, idx5 = pData (NULL here)
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    # not inline_ok: the not-found set must show this call on both sides
    m.add_stub({'name': 'CBaldurMessage::CancelDialogRequestToServer',
                'kind': 'code', 'addr': a('cd'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # inline_ok both sides: exe dtors the shared-empty temp on every arm
    # (bail included); ours' ctor/dtor pair is elided from some arms.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe inlines all four getters (byte loads / the single
        # [objgame+0x1c50] load); the stubs ret the pre-planted blocks
        # so ours' out-of-line calls land on the same lanes.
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
        m.add_stub({'name': 'CInfGame::GetMultiplayerSettings',
                    'kind': 'code', 'addr': addrs['gms_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': infg + mps_off}, 'inline_ok': True})
    return m


SETS = {
    # found: permitted player's location resolves -> GetPlayerName +
    # SendSpecificMessage(MSG_TYPE_DIALOG, 75, NULL, 0), TRUE
    'found': dict(open=1, hosting=1, location=3, id=0xDEADBEEF),
    # FLIP: FindPlayerLocationByID ret 3 -> -1 -> the host cannot find
    # the permitted player: CancelDialogRequestToServer instead, TRUE
    'not-found': dict(open=1, hosting=1, location=-1, id=0xDEADBEEF),
    # closed session: FALSE, no calls past the guard
    'closed': dict(open=0, hosting=1, location=3, id=0xDEADBEEF),
    # not hosting (client side): FALSE -- plain zero test, not == TRUE
    'client': dict(open=1, hosting=0, location=3, id=0xDEADBEEF),
    # hosting = 2: exe `test cl,cl` and ours `!hosting` both treat any
    # nonzero hosting as host -> proceeds to the lookup
    'hosting-2': dict(open=1, hosting=2, location=3, id=0xDEADBEEF),
}
