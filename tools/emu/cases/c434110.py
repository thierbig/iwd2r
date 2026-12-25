"""0x434110 CBaldurMessage::OnDialogRequestToServer(INT, BYTE*, DWORD)
-> BOOLEAN.

Handles the host side of a client DIALOG permission request (ours
src/CMessage.cpp:5902).  Bails FALSE unless the session is open AND
hosting; fetches the sender name; computes
bPermitDialog = (m_bInHandleBlockingMessages != TRUE); clears it for
paused world, save modes 386/1282, or an already-permitted dialog;
reads the permission-test byte at pMessage[SPEC_MSG_HEADER_LENGTH]
and, when set, folds CGamePermission::DIALOG through
CMultiplayerSettings::GetPermission into DIALOG_NOT_PERMITTED (3) on
denial; on final permit stores {delay=0, bHostPermittedDialog=TRUE,
id=GetPlayerID(nMsgFrom)} into the CMultiplayerSettings; replies with
a 1-byte BOOLEAN payload via SendSpecificMessage(name,
SEND_GUARANTEED, MSG_TYPE_DIALOG=68,
MSG_SUBTYPE_DIALOG_PERMIT_REPLY=114, buf, 1); TRUE.
Listing 0x434110..0x4342f9 (exe, verified; 134 instrs incl. the
0x4342d6..0x4342f9 bail tail):

    SEH prologue (handler 0x808f58); empty-CString temp from the
      shared-empty global [0x8c1758] -> [esp+8] (inline, no call)
    al = [g_pChitin 0x8cf6d8 + 0x1032]; test -> closed arm: dtor
      0x7fcc1a, xor al,al, ret 0xc
    cl = [.. + 0x1033]; test -> same bail (hosting)
    edi = [esp+0x1c] (nMsgFrom); edx = [esp+0x24] (pMessage)
    GetPlayerName 0x7a7240 on [g_pChitin+0x952] (nMsgFrom, &temp)
    dl = [g_pBaldurChitin 0x8cf6dc + 0x488e]  # CBaldurMessage
      m_bInHandleBlockingMessages (embedded, /* 0006 */) read inline;
      cmp 1 -> bl = 0 else bl = 1
    bl = 0 if [g_pb+0x1c88] -> m_pEngineWorld /* 1C88 */ [0x13e]==1
    bl = 0 if [g_pb+0x1c54] -> m_pObjectGame /* 1C54 */ [0x43e2]
      (CGameSave 0x422c + m_mode 0x1b6) == 0x182 or == 0x502
    bl = 0 if [g_pb+0x1c54][0x1bb2+0xa6] (CMultiplayerSettings
      m_bHostPermittedDialog /* 00A6 */) == 1
    if pMessage[SPEC_MSG_HEADER_LENGTH 0x85e670=3] == 1:
      GetPermission 0x517fe0 on objgame+0x1bb2 (nMsgFrom,
        byte [0x84c537] CGamePermission::DIALOG=2); al==0 ->
        bl = byte [0x84cf57] DIALOG_NOT_PERMITTED=3
    if bl == 1: [objgame+0x1bb2+0xa2]/*00A2*/ = 0,
      [..+0xa6] = bl, GetPlayerID 0x7a7220(nMsgFrom) ->
      [..+0x9e]/*009E*/ = eax
    CreateBuffer(1) inline: pool [0x8abe0c] >= 1 -> static 0x8d8fe4,
      else operator new(1) 0x7fc95b; NULL -> bail FALSE
    one-iteration zero loop + [esi] = bl  # matches ours' FIXME
      redundant `*p = 0` then `*p = bPermitDialog`
    SendSpecificMessage 0x7a84f0 on [g_pChitin+0x952]:
      (&temp, [0x85e664]=0x200 SEND_GUARANTEED, byte [0x84cf51]=68,
       byte [0x84cf53]=114, esi, 1)
    DestroyBuffer inline: esi == 0x8d8fe4 -> skip, else operator
      delete 0x7fc984
    dtor 0x7fcc1a; mov al,1; ret 0xc.  `this` unused on both sides.

Fixture = c433be0 clone (row 6), except that the three big exe-fact
structures (CChitin span 0x1034, CBaldurChitin stand-in 0x4890 for the
+0x488e blocking byte, CInfGame 0x43e8) sit in preseed_heap blocks in
the 1MB scratch heap instead of the 64KB block area: their combined
span exceeds the 0x8000 block budget (Task 149 rule for mutated
structures; the whole heap is snapshot into final_state, so the
permit-store writes still compare byte-exact, and the per-machine bump
makes the addresses identical on both sides).  Exe pool gate planted
0x12 (>= the 1-byte request -> static arm, no new/delete stubs); ours
folds its CreateBuffer to the static arm for every len <= 0x4000
(src/CMessage.cpp:57 -- absorbed asymmetry, buffer identity compared
through the watched 1-byte STATICBUFFER lane, zero-planted both
sides; the lane byte ends up bPermitDialog on both sides).  CString
temp: exe inline shared-empty copy, ours default-ctor -- inline_ok
asymmetry (c4333c0 rule); dtor stub inline_ok both sides (exe runs it
on the closed arm too, ours' elision absorbed).  SendSpecificMessage
stub masks the CString& slot (idx1) and pData (idx5, each side passes
its own STATICBUFFER); flags/type/subtype/dwSize lanes compare
unmasked.

Exe-only inline loads absorbed by ours-only stubs (inline_ok):
GetSessionOpen/GetSessionHosting ([chit+0x1032]/[+0x1033] byte reads,
c433be0 rule), GetBaldurMessage ([g_pb+0x488e] single deref -- exe
never calls it; stub rets the balmsg block, byte /* 0006 */),
GetObjectGame (exe re-derives [g_pb+0x1c54] at every gate; ours calls
the stub six times), GetGameSave/GetMultiplayerSettings (exe inlines
them into +0x43e2 / +0x1bb2 loads; stub rets infg+our m_gameSave /
infg+our m_multiplayerSettings, offsets resolved via layout and
asserted against the exe-image facts 0x422c/0x1bb2).

Constants asserted from real image bytes both sides: MSG_TYPE_DIALOG
68 [0x84CF51], MSG_SUBTYPE_DIALOG_PERMIT_REPLY 114 [0x84CF53],
DIALOG_NOT_PERMITTED 3 [0x84CF57], CGamePermission::DIALOG 2
[0x84C537], SEND_GUARANTEED 0x200 [0x85E664],
SPEC_MSG_HEADER_LENGTH 3 [0x85E670]; ours via map statics.

Sets: full permit (stores land in the CMultiplayerSettings lanes),
the GetPermission ret 1->0 FLIP (denial folds bl to 3: permit stores
vanish, payload byte 1 -> 3 -- proven with --verbose), the
no-permission-test byte set (GetPermission never called, permit still
granted), the all-gates set (blocking/paused/mode-386/hostPermitted
all true: no stores, payload 0), the second save-mode immediate
(1282), and the closed-session bail.
Expected verdicts: reaching sets EQUAL(state) (CMultiplayerSettings +
STATICBUFFER lanes carry the per-set outcome), bail EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CBaldurMessage::OnDialogRequestToServer',
    'short': 'host dialog-permit gate + 1-byte BOOLEAN permit reply',
    'exe': 0x434110,
    'ours': ('map', '?OnDialogRequestToServer@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x20,           # `this` unused on both sides
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [{'name': 'wxbuf', 'orig': 0x8D8FE4,
               'ours': ('map', '?STATICBUFFER@@3PAEA'), 'size': 1}],
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gpb_orig': 0x8CF6DC,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpn_orig': 0x7A7240,   # exe CNetwork::GetPlayerName
        'gpn_ours': ('map', '?GetPlayerName@CNetwork@@QAEXHAAVCString@@@Z'),
        'gpid_orig': 0x7A7220,  # exe CNetwork::GetPlayerID
        'gpid_ours': ('map', '?GetPlayerID@CNetwork@@QAEIH@Z'),
        'gperm_orig': 0x517FE0,  # exe CMultiplayerSettings::GetPermission
        'gperm_ours': ('map', '?GetPermission@CMultiplayerSettings@@QAEEHH@Z'),
        'ssm_orig': 0x7A84F0,   # exe CNetwork::SendSpecificMessage
        'ssm_ours': ('map',
                     '?SendSpecificMessage@CNetwork@@QAEEABVCString@@IEEPAXI@Z'),
        'dtor_orig': 0x7FCC1A,      # exe CString_Destruct
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'gso_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gsh_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'gbm_ours': ('map', '?GetBaldurMessage@CBaldurChitin@@QAEPAVCBaldurMessage@@XZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'ggs_ours': ('map', '?GetGameSave@CInfGame@@QAEPAVCGameSave@@XZ'),
        'gms_ours': ('map',
                     '?GetMultiplayerSettings@CInfGame@@QAEPAVCMultiplayerSettings@@XZ'),
        'staticbuf_ours': ('map', '?STATICBUFFER@@3PAEA'),
        'pool_orig': 0x8ABE0C,      # CreateBuffer pool free count
        'ty_orig': 0x84CF51,        # MSG_TYPE_DIALOG
        'ty_ours': ('map', '?MSG_TYPE_DIALOG@CBaldurMessage@@2EB'),
        'st_orig': 0x84CF53,        # MSG_SUBTYPE_DIALOG_PERMIT_REPLY
        'st_ours': ('map',
                    '?MSG_SUBTYPE_DIALOG_PERMIT_REPLY@CBaldurMessage@@2EB'),
        'dnp_orig': 0x84CF57,       # DIALOG_NOT_PERMITTED
        'dnp_ours': ('map', '?DIALOG_NOT_PERMITTED@CBaldurMessage@@2EB'),
        'pdlg_orig': 0x84C537,      # CGamePermission::DIALOG
        'pdlg_ours': ('map', '?DIALOG@CGamePermission@@2EB'),
        'sga_orig': 0x85E664,       # SEND_GUARANTEED
        'sga_ours': ('map', '?SEND_GUARANTEED@CNetwork@@2HB'),
        'sph_orig': 0x85E670,       # SPEC_MSG_HEADER_LENGTH
        'sph_ours': ('map', '?SPEC_MSG_HEADER_LENGTH@CNetwork@@2HB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    pack = struct.pack
    a = lambda n: addrs[n + '_' + side]
    pdb = Path(pe.path).with_suffix('.pdb')

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    ew = blk_alloc(0x200)      # CScreenWorld, m_bPaused at 0x13e
    balmsg = blk_alloc(0x20)
    pmsg = blk_alloc(0x10)
    args = [blk_alloc(4) for _ in range(3)]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(f'a{i}', args[i - 1], 4, 'val') for i in range(1, 4)])
    # The 64KB block area cannot hold the CChitin / CBaldurChitin /
    # CInfGame spans (0x1034 + 0x4890 + 0x43e8 > the 0x8000 budget), so
    # the three big exe-fact structures live in the 1MB scratch heap
    # (preseed_heap: Task 149 rule for mutated structures).  final_state
    # snapshots the whole heap after build() and replays runtime writes
    # onto it, so the permit stores into CMultiplayerSettings compare
    # byte-exact; the per-machine bump starts at the same HEAP_BUMP0, so
    # all three land at identical addresses on both sides.
    chit = m.preseed_heap(0x1034, b'', 0)   # +0x1032/+0x1033 session bytes
    gpb = m.preseed_heap(0x4890, b'', 0)    # +0x488e inline blocking byte
    infg = m.preseed_heap(0x43E8, b'', 0)   # CMultiplayerSettings +0x1bb2
    #                                         (CGameSave m_mode at
    #                                         0x422c+0x1b6 = 0x43e2)
    m.set_arg('a1', 0, pack('<I', inp['nfrom'] & 0xFFFFFFFF))
    m.set_arg('a2', 0, pack('<I', pmsg))
    m.set_arg('a3', 0, pack('<I', 1))   # dwSize, unread on both sides

    # -- image constants (asserted, never planted) ------------------------
    for k, want in (('ty', 68), ('st', 114), ('dnp', 3), ('pdlg', 2)):
        got = m.uc.mem_read(a(k), 1)[0]
        assert got == want, f'{k}: {got:#x} != {want:#x}'
    for k, want in (('sga', 0x200), ('sph', 3)):
        got = struct.unpack('<I', m.uc.mem_read(a(k), 4))[0]
        assert got == want, f'{k}: {got:#x} != {want:#x}'

    gs_off = mps_off = 0
    if side == 'ours':
        import layout
        o = layout.our_offsets(pdb, 'CChitin')
        assert o['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == 0x6E0
        assert net['m_bIsHost'][0] == 0x6E1
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert bc['m_pObjectGame'][0] == 0x1C54   # exe gate chain
        assert bc['m_pEngineWorld'][0] == 0x1C88
        assert layout.our_offsets(
            pdb, 'CScreenWorld')['m_bPaused'][0] == 0x13E
        ig = layout.our_offsets(pdb, 'CInfGame')
        assert ig['m_multiplayerSettings'][0] == 0x1BB2
        assert ig['m_gameSave'][0] == 0x422C
        assert layout.our_offsets(pdb, 'CGameSave')['m_mode'][0] == 0x1B6
        ms = layout.our_offsets(pdb, 'CMultiplayerSettings')
        assert ms['m_idHostPermittedDialog'][0] == 0x9E
        assert ms['m_nHostPermittedDialogDelay'][0] == 0xA2
        assert ms['m_bHostPermittedDialog'][0] == 0xA6
        assert layout.our_offsets(
            pdb, 'CBaldurMessage')['m_bInHandleBlockingMessages'][0] == 6
        gs_off = ig['m_gameSave'][0]
        mps_off = ig['m_multiplayerSettings'][0]

    # -- plants (identical on both sides; ours reaches most of these
    #    through the out-of-line-getter stubs instead, so the exe-offset
    #    bytes it never loads are inert on that side) ---------------------
    m.uc.mem_write(a('chitin'), pack('<I', chit))
    m.uc.mem_write(a('gpb'), pack('<I', gpb))
    m.uc.mem_write(chit + 0x1032, pack('<B', inp['open']))
    m.uc.mem_write(chit + 0x1033, pack('<B', inp['hosting']))
    m.uc.mem_write(gpb + 0x1C54, pack('<I', infg))
    m.uc.mem_write(gpb + 0x1C88, pack('<I', ew))
    m.uc.mem_write(gpb + 0x488E, pack('<B', inp['blocking']))
    m.uc.mem_write(ew + 0x13E, pack('<B', inp['paused']))
    m.uc.mem_write(balmsg + 6, pack('<B', inp['blocking']))
    m.uc.mem_write(infg + 0x1BB2 + 0x9E, pack('<I', 0xDEADBEEF))
    m.uc.mem_write(infg + 0x1BB2 + 0xA2, pack('<I', 0xA5A5A5A5))
    m.uc.mem_write(infg + 0x1BB2 + 0xA6, pack('<B', inp['hostpermit']))
    m.uc.mem_write(infg + 0x43E2, pack('<I', inp['mode']))
    m.uc.mem_write(pmsg + 3, pack('<B', inp['test']))
    if side == 'orig':
        # pool >= the 1-byte request -> exe static arm (no new/delete)
        m.uc.mem_write(addrs['pool_orig'], pack('<I', 0x12))
        m.uc.mem_write(0x8D8FE4, b'\x00')
    else:
        m.uc.mem_write(addrs['staticbuf_ours'], b'\x00')

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CNetwork::GetPlayerName', 'kind': 'code',
                'addr': a('gpn'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                # idx2 = CString& temp: per-side stack slot
                'arg_masks': [None, None, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'CNetwork::GetPlayerID', 'kind': 'code',
                'addr': a('gpid'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': inp['playerid']}})
    m.add_stub({'name': 'CMultiplayerSettings::GetPermission', 'kind': 'code',
                'addr': a('gperm'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': inp['perm']}})
    m.add_stub({'name': 'CNetwork::SendSpecificMessage', 'kind': 'code',
                'addr': a('ssm'), 'conv': 'thiscall',
                'nargs': 6, 'pop': 24,
                # idx1 = CString& slot, idx5 = pData (per-side
                # STATICBUFFER; identity proven by the wxbuf lane)
                'arg_masks': [None, 0, None, None, None, 0, None],
                'default': {'ret': 1}})
    # inline_ok both sides: the exe dtors the shared-empty temp on every
    # arm including the closed bail; ours' ctor/dtor pair is elided from
    # some arms by the optimizer.  Empty-string dtor: no effect either way.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctordef_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': 0}, 'inline_ok': True})
        # exe inlines all five getters (byte loads / lane derefs); the
        # stubs ret the pre-planted blocks so ours' out-of-line calls
        # land on the same lanes.
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gso_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['open']},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gsh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['hosting']},
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetBaldurMessage', 'kind': 'code',
                    'addr': addrs['gbm_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': balmsg},
                    'inline_ok': True})
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': infg},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetGameSave', 'kind': 'code',
                    'addr': addrs['ggs_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': infg + gs_off}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetMultiplayerSettings',
                    'kind': 'code', 'addr': addrs['gms_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'default': {'ret': infg + mps_off}, 'inline_ok': True})
    return m


SETS = {
    # full permit: permission granted, all gates open -> the three
    # CMultiplayerSettings stores + payload byte 1
    'permitted': dict(nfrom=3, open=1, hosting=1, blocking=0, paused=0,
                      mode=0, hostpermit=0, test=1, perm=1,
                      playerid=0x80000001),
    # FLIP: GetPermission ret 1 -> 0 folds bPermitDialog to
    # DIALOG_NOT_PERMITTED (3): permit stores vanish, payload 1 -> 3
    'perm-denied': dict(nfrom=3, open=1, hosting=1, blocking=0, paused=0,
                        mode=0, hostpermit=0, test=1, perm=0,
                        playerid=0x80000001),
    # no permission-test byte: GetPermission never called, permit still
    # granted (store lanes + payload byte 1)
    'no-test-bit': dict(nfrom=3, open=1, hosting=1, blocking=0, paused=0,
                        mode=0, hostpermit=0, test=0, perm=1,
                        playerid=0x80000001),
    # all four pre-checks block (blocking byte, paused world, save mode
    # 386, already-permitted): permission still asked (ret 1) but permit
    # stores skipped, payload byte 0
    'all-gates': dict(nfrom=3, open=1, hosting=1, blocking=1, paused=1,
                      mode=0x182, hostpermit=1, test=1, perm=1,
                      playerid=0x80000001),
    # second save-mode immediate (1282) alone blocks: same skip shape
    'mode-0x502': dict(nfrom=3, open=1, hosting=1, blocking=0, paused=0,
                       mode=0x502, hostpermit=0, test=1, perm=1,
                       playerid=0x80000001),
    # closed session: FALSE, no calls past the guard
    'closed': dict(nfrom=3, open=0, hosting=1, blocking=0, paused=0,
                   mode=0, hostpermit=0, test=1, perm=1,
                   playerid=0x80000001),
}
