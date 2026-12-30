"""Case 0x466220 -- CGameAIBase::OpenDoor.

exe 0x466220 (pDoor stack arg, returns ACTION word in ax):
    pDoor NULL                    -> [0x8485ca] ACTION_ERROR
    door flags bit0 set (0x5c4)   -> [0x8485c4] ACTION_DONE (already open)
    pDoor->GetCloserDestPt(&this->m_pos)      0x48b2c0 (thiscall)
    SP gate: [g_pChitin+0x96e] provider != 0 AND [g_pChitin+0x104c]
    (m_idLocalPlayer) != pDoor->m_remotePlayerID (+0x62) -> REMOTE-OWNER
    arm 0x466299-0x4662da: news a 0xE-byte message (vptr 0x848c58),
    fills sender/target/flag inline and posts it via gbc+0x4980
    AddMessage 0x4f7500, returns ACTION_DONE.  UNDRIVEN BY DESIGN: ours
    omits this arm per the ADR-0002 NOTE in the source (single-player
    only; without a service provider the original never takes it either
    -- the sp-equal-id set drives the id==RPID skip half on both sides).
    LOCAL arm: game+0x372c GetDeny 0x599c70 loop (while == SHARED
    [0x851870]==4; != SUCCESS [0x85186c]==0 -> UtilAssert 0x780c00
    (push 0xed4 = original line 3796) + ACTION_ERROR);
    stack CAITrigger(OPENED word [0x847e3c]==0x52, &m_typeAI this+0x20,
    0) ctor 0x420d10; new 0x62 (CMessageSetTrigger) 0x7fc95b; msg body
    built inline ([esi+8]=sender this->m_id +0x5c, [esi+4]=target
    pDoor->m_id, vptr stores 0x847b40/0x847bb8 zapped by vptr_norm;
    sub-ctor 0x420dc0 and op= 0x466480 stubbed no-ops); AddMessage(msg,
    FALSE); vcall [vtab+4] GetObjectType 0x45b680 vs TYPE_SPRITE byte
    [0x84c507]==49 -> setne bForce (LOW BYTE only: exe pushes ecx with
    dead high bits, ours pushes a clean bool -- mask 0xFF);
    pDoor->ToggleDoor(&m_typeAI, bForce) 0x489680; ReleaseDeny 0x59a010
    (id, THREAD_ASYNCH [0x851873]==0, -1); 3x CString dtor 0x7fcc1a
    (exe inlines ~CAITrigger); ACTION_DONE.

Conventions (inherited from c460300):
 1. Layout: ours CGameObject m_objectType 0x4 / m_pos 0x6 /
    m_remotePlayerID 0x62; CGameAIBase m_typeAI 0x20 / m_id 0x5C;
    CGameDoor m_dwFlags 0x5C4; CBaldurChitin m_pObjectGame 0x1C54 --
    all asserted via layout pdb (door lane plants use the exe offsets,
    so a drift breaks the lane equality loudly).  CChitin::cNetwork and
    CNetwork::m_idLocalPlayer are resolved via layout (exe 0x104c is
    its own inline copy -- NOT asserted equal, m_cMessageHandler
    0x4980-vs-0x49a8 divergence precedent from 45EDE0).
 2. Lanes: the CGameDoor blob (0x5d0: id +0x5c, remotePlayerID +0x62,
    flags byte +0x5c4) and NB_MSG (0x70) preseed_heap compare; the
    gbc/game (0x20000000) and chitin (0x21000000) chains live in their
    own maps outside the compared lanes.  NULL pDoor is a blk_alloc'd
    cell holding 0 pushed as 'val' (Machine._build zeroes arg blocks).
 3. Matched stubs carry the compared semantics: GetCloserDestPt,
    GetDeny (rets per set), ReleaseDeny, CAITrigger ctor, ToggleDoor,
    AddMessage; operator new COMPARES the size arg (exe 0x62 vs ours'
    sizeof(CMessageSetTrigger) -- a real recovery check).
 4. Shape-only inline_ok: ours-only getters (GetObjectGame/
    GetObjectArray/GetMessageHandler/GetServiceProvider -- the exe
    reads those cells inline); ours' CMessageSetTrigger ctor (exe
    builds ids inline) and ~CAITrigger (exe inlines 3 CString dtors);
    exe-only 0x420dc0 / 0x466480 / 0x7fcc1a; UtilAssert on both sides
    (macro artifact + per-side string args and line numbers).
 5. Virtual dispatch: the real per-side vtable is planted at this+0
    and a thunk-follow assert proves slot+4 resolves to GetObjectType;
    GetObjectType is NOT stubbed, both sides run real code reading the
    planted this+0x4 object type.
 6. Message body: the exe writes ids inline; ours goes through the
    stubbed ctor, whose net effect is modeled as ours-side write-log
    entries (final_state replays the write log: +4 target did, +8
    sender sid, dwords).  Sets report EQUAL(state) by design.  The
    ctor takes LONGs (src/CMessage.h:1490); set open-wide-ids drives
    ids above 0xffff and nothing is truncated on either side.
 7. exe image constants arbitrated clean (asserted orig-side): OPENED
    word 0x847e3c == 0x52, TYPE_SPRITE byte 0x84c507 == 49, SHARED
    0x851870 == 4, SUCCESS 0x85186c == 0, THREAD_ASYNCH 0x851873 == 0.
    ACTION_DONE/ACTION_ERROR words are read for real on both sides and
    compared through the u16 return.

Task 260 re-read (0x466220-0x466461 vs src/CGameAIBase.cpp:7049), no
code difference.  Ticked off: pDoor is read under the SEH frame
(0x466247 mov edi,[esp+0x80]); the flag test loads the BYTE
[door+0x5C4] and tests bit 0 only (0x466258 mov al / 0x466260 test
bl,al) -- 0x81 is "already open", 0xFE goes on; GetCloserDestPt gets
&this+6 (0x46626F); the gate compares whole dwords (0x46628F cmp
eax,[edi+0x62], sete); the deny loop re-reads the door id every round
and parks &pObject in the pDoor argument slot (0x4662F2 lea
ecx,[esp+0x84]) -- before, no set ever ran a second round with a
different result than the first; the message ids are whole dwords
(0x46634F mov edi,[edi+0x5C], 0x466352 mov eax,[ebp+0x5C], stores
0x46635B / 0x46635E) and the caller is this->m_id, the target the
door's; GetObjectType is compared in AL only (0x4663C2 cmp al,dl) and
setne feeds ToggleDoor's bForce; ReleaseDeny re-reads the door id after
ToggleDoor (0x4663E0); the three inlined CString dtors are ours'
out-of-line ~CAITrigger (shape).  5 sets: ids above 0xffff on both
sides of the message and in the deny calls, flag byte 0x81, flag byte
0xFE, two SHARED rounds before SUCCESS, a wide equal local-player id at
the gate.  In-body tests (flag bit, gate, loop) have no fixture mutant:
the sets are input coverage.

Undriven: the remote-owner arm (ADR-0002, see above); operator new
returning 0 (exe posts a NULL message via AddMessage -- ours crashes);
GetCloserDestPt/ToggleDoor/CAITrigger internals (stubbed matched
no-ops; the ref args are compared by address).
"""

import struct
from pathlib import Path

EXE_GBC_CELL = 0x8CF6DC
EXE_CELL_CHITIN = 0x8CF6D8
EXE_GBC_GAME = 0x1C54
EXE_GBC_MSGH = 0x4980
EXE_VTAB = 0x8485EC
EXE_GETOT = 0x45B680
EXE_OT_OFF = 0x4
EXE_POS_OFF = 0x6
EXE_TYPEAI_OFF = 0x20
EXE_SID_OFF = 0x5C
EXE_RPID_OFF = 0x62
EXE_DOOR_FLAGS = 0x5C4
EXE_CHITIN_SP = 0x96E
EXE_CHITIN_IDLP = 0x104C
EXE_CELL_OPENED = 0x847E3C
EXE_CELL_SPRITE = 0x84C507
EXE_CELL_SHARED = 0x851870
EXE_CELL_SUCCESS = 0x85186C
EXE_CELL_ASYNCH = 0x851873

CASE = {
    'name': 'CGameAIBase::OpenDoor',
    'short': 'opendoor',
    'exe': 0x466220,
    'ours': ('map', '?OpenDoor@CGameAIBase@@QAEFPAVCGameDoor@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x600,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'vptr_norm': True,
    'extra': {
        'gbc_cell_orig': EXE_GBC_CELL,
        'gbc_cell_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'chitin_cell_orig': EXE_CELL_CHITIN,
        'chitin_cell_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'vtab_orig': EXE_VTAB,
        'vtab_ours': ('map', '??_7CGameAIBase@@6B@'),
        'getot_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'gcd_orig': 0x48B2C0,
        'gcd_ours': ('map', '?GetCloserDestPt@CGameDoor@@QAEABVCPoint@@ABV2@@Z'),
        'gdeny_orig': 0x599C70,
        'gdeny_ours': ('map',
                       '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rdeny_orig': 0x59A010,
        'rdeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'tctor_orig': 0x420D10,
        'tctor_ours': ('map', '??0CAITrigger@@QAE@FABVCAIObjectType@@H@Z'),
        'toggle_orig': 0x489680,
        'toggle_ours': ('map', '?ToggleDoor@CGameDoor@@QAEXABVCAIObjectType@@H@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'uassert_orig': 0x780C00,
        'uassert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'msgsub_orig': 0x420DC0,
        'msgop_orig': 0x466480,
        'csdtor_orig': 0x7FCC1A,
        'getobjgame_ours': ('map',
                            '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getobjarr_ours': ('map',
                           '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'getmsgh_ours': ('map',
                         '?GetMessageHandler@CBaldurChitin@@QAEPAVCMessageHandler@@XZ'),
        'getsp_ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
        'msgctor_ours': ('map', '??0CMessageSetTrigger@@QAE@ABVCAITrigger@@HH@Z'),
        'tdtor_ours': ('map', '??1CAITrigger@@QAE@XZ'),
    },
}


def _msg_ctor(m, raw):
    # Ours constructs the message out of line: write what the arguments of
    # the call say, so swapped or wrong ids show up as DIFF.
    this, _trigger, caller, target = raw
    for off, v in ((4, target), (8, caller)):
        m.uc.mem_write(this + off, struct.pack('<I', v))
        m._rec_write(this + off, 4, v)
    return this, None


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x600)
    # NULL pDoor: blk_alloc'd cell holding 0 pushed as 'val' (a 0
    # arg_block addr would fault Machine._build's zeroing pass).
    cell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pDoor', cell, 4, 'val')])
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        ab = layout.our_offsets(pdb, 'CGameAIBase')
        cd = layout.our_offsets(pdb, 'CGameDoor')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert go['m_objectType'][0] == EXE_OT_OFF
        assert go['m_pos'][0] == EXE_POS_OFF
        assert go['m_remotePlayerID'][0] == EXE_RPID_OFF
        assert ab['m_typeAI'][0] == EXE_TYPEAI_OFF
        assert ab['m_id'][0] == EXE_SID_OFF
        assert cd['m_dwFlags'][0] == EXE_DOOR_FLAGS, \
            'CGameDoor::m_dwFlags drift'
        assert bc['m_pObjectGame'][0] == EXE_GBC_GAME
        cnet = layout.our_offsets(pdb, 'CChitin')['cNetwork'][0]
        idlp = layout.our_offsets(pdb, 'CNetwork')['m_idLocalPlayer'][0]
        msg_off = bc['m_cMessageHandler'][0]
        arr_off = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
    else:
        msg_off = EXE_GBC_MSGH
        # exe image constants this path reads for real (arbitrated clean)
        assert struct.unpack('<H', m.uc.mem_read(EXE_CELL_OPENED, 2))[0] == 0x52
        assert m.uc.mem_read(EXE_CELL_SPRITE, 1) == b'\x31'
        assert m.uc.mem_read(EXE_CELL_SHARED, 1) == b'\x04'
        assert m.uc.mem_read(EXE_CELL_SUCCESS, 1) == b'\x00'
        assert m.uc.mem_read(EXE_CELL_ASYNCH, 1) == b'\x00'

    DENY = {'ok': [0], 'retry': [4, 0], 'retry2': [4, 4, 0], 'fail': [1],
            'none': []}
    NB = m.preseed_heap(0x70, bytes(0x70), 0)
    NEWSEQ = {'full': [NB], 'none': []}
    DOOR = 0
    if inp['door']:
        DOOR = m.preseed_heap(0x5D0, bytes(0x5D0), 0)
        m.uc.mem_write(DOOR + EXE_SID_OFF, struct.pack('<I', inp['did']))
        m.uc.mem_write(DOOR + EXE_RPID_OFF, struct.pack('<I', inp['rpid']))
        m.uc.mem_write(DOOR + EXE_DOOR_FLAGS, struct.pack('<B', inp['flags']))
    # arg cell content AFTER Machine() -- _build zeroes every arg block
    m.uc.mem_write(cell, struct.pack('<I', DOOR))

    # plant the real per-side vtable; prove slot+4 dispatches GetObjectType.
    vtab = addrs['vtab_' + side]
    m.uc.mem_write(this + 0, struct.pack('<I', vtab))
    got = addrs['getot_ours'] if side == 'ours' else EXE_GETOT
    ap = struct.unpack('<I', m.uc.mem_read(vtab + EXE_OT_OFF, 4))[0]
    for _ in range(4):
        if ap == got:
            break
        assert m.uc.mem_read(ap, 1) == b'\xe9', (side, hex(ap), 'not a thunk')
        rel = struct.unpack('<i', m.uc.mem_read(ap + 1, 4))[0]
        ap = ap + 5 + rel
    assert ap == got, (side, hex(ap), hex(got))
    m.uc.mem_write(this + EXE_OT_OFF, struct.pack('<B', inp['ot']))
    m.uc.mem_write(this + EXE_SID_OFF, struct.pack('<I', inp['sid']))

    # gbc/game and chitin chains: RWX scratch outside the compared lanes
    m.uc.mem_map(0x20000000, 0xa000)
    gbc = 0x20000000
    game = 0x20004A00
    m.uc.mem_write(addrs['gbc_cell_' + side], struct.pack('<I', gbc))
    m.uc.mem_write(gbc + EXE_GBC_GAME, struct.pack('<I', game))
    m.uc.mem_write(gbc + msg_off, struct.pack('<I', gbc + EXE_GBC_MSGH))
    m.uc.mem_map(0x21000000, 0x4000)
    chit = 0x21000000
    m.uc.mem_write(addrs['chitin_cell_' + side], struct.pack('<I', chit))
    m.uc.mem_write(chit + EXE_CHITIN_SP, struct.pack('<I', inp['sp']))
    m.uc.mem_write(chit + EXE_CHITIN_IDLP, struct.pack('<I', inp['idlp']))
    if side == 'ours':
        # ours reads g_pChitin->cNetwork.m_idLocalPlayer inline at its own
        # layout offsets (exe keeps its copy at chit+0x104c)
        m.uc.mem_write(chit + cnet + idlp, struct.pack('<I', inp['idlp']))

    m.add_stub({'name': 'CGameDoor::GetCloserDestPt', 'kind': 'code',
                'addr': addrs['gcd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, None, 0xFF, 0, None],
                'default': {'ret': 0}, 'rets': list(DENY[inp['deny']])})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rdeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAITrigger::CAITrigger', 'kind': 'code',
                'addr': addrs['tctor_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0xFFFF, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameDoor::ToggleDoor', 'kind': 'code',
                'addr': addrs['toggle_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': NB}, 'rets': NEWSEQ[inp['newseq']]})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 0}})
    # UtilAssert is terminal in both binaries: ours declares it
    # __declspec(noreturn) (src/CUtil.h:19 -- deliberate deviation note,
    # exe 0x536f6c keeps a continuation only via an indirect call), and
    # the exe's direct call sites behave the same at runtime, so the stub
    # is noreturn on both sides and run_case compares the terminations
    # (machine.py fix 3).  Per-side string args and line numbers (exe
    # pushes its original line 0xed4) are masked.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['uassert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'arg_masks': [0, 0, 0, 0],
                'noreturn': True})
    if side == 'orig':
        # exe builds the message trigger member inline around these two;
        # ours never calls them (stubbed message ctor) -- pure shape.
        m.add_stub({'name': 'CMessage trigger member ctor', 'kind': 'code',
                    'addr': addrs['msgsub_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                    'inline_ok': True, 'default': {'ret': 0}})
        m.add_stub({'name': 'CAITrigger::operator=', 'kind': 'code',
                    'addr': addrs['msgop_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                    'inline_ok': True, 'default': {'ret': 0}})
        # exe inlines ~CAITrigger as 3 CString dtors; ours' out-of-line
        # ~CAITrigger is stubbed on the ours side -- pure shape.
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['csdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'inline_ok': True, 'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobjgame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getobjarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': game + arr_off}})
        m.add_stub({'name': 'CBaldurChitin::GetMessageHandler', 'kind': 'code',
                    'addr': addrs['getmsgh_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': gbc + msg_off}})
        m.add_stub({'name': 'CNetwork::GetServiceProvider', 'kind': 'code',
                    'addr': addrs['getsp_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': inp['sp']}})
        m.add_stub({'name': 'CMessageSetTrigger::CMessageSetTrigger',
                    'kind': 'code', 'addr': addrs['msgctor_ours'],
                    'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                    'arg_masks': [0] * 4, 'inline_ok': True,
                    'action': _msg_ctor})
        m.add_stub({'name': 'CAITrigger::~CAITrigger', 'kind': 'code',
                    'addr': addrs['tdtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'null-door': dict(door=False, did=0, rpid=0, flags=0, ot=49, sp=0,
                      idlp=0, deny='none', newseq='none', sid=0x1234),
    'already-open': dict(door=True, did=0x5678, rpid=0x2222, flags=1, ot=49,
                         sp=0, idlp=0, deny='none', newseq='none', sid=0x1234),
    'open-sprite': dict(door=True, did=0x5678, rpid=0x2222, flags=0, ot=49,
                        sp=0, idlp=0, deny='ok', newseq='full', sid=0x1234),
    'open-nonsprite': dict(door=True, did=0x5678, rpid=0x2222, flags=0, ot=30,
                           sp=0, idlp=0, deny='ok', newseq='full', sid=0x1234),
    'deny-retry': dict(door=True, did=0x5678, rpid=0x2222, flags=0, ot=49,
                       sp=0, idlp=0, deny='retry', newseq='full', sid=0x1234),
    'deny-fail': dict(door=True, did=0x5678, rpid=0x2222, flags=0, ot=49,
                      sp=0, idlp=0, deny='fail', newseq='none', sid=0x1234),
    # Task 260: ids above 0xffff, non-canonical flag bytes, a second
    # SHARED round, a wide equal id at the gate.
    'open-wide-ids': dict(door=True, did=0x87654321, rpid=0xA5A5A5A5,
                          flags=0xFE, ot=0xB1, sp=0, idlp=0, deny='ok',
                          newseq='full', sid=0x12345678),
    'open-flag-fe': dict(door=True, did=0x5678, rpid=0x2222, flags=0xFE,
                         ot=49, sp=0, idlp=0, deny='ok', newseq='full',
                         sid=0x1234),
    'already-open-81': dict(door=True, did=0x5678, rpid=0x2222, flags=0x81,
                            ot=49, sp=0, idlp=0, deny='none', newseq='none',
                            sid=0x1234),
    'deny-retry2': dict(door=True, did=0x5678, rpid=0x2222, flags=0, ot=49,
                        sp=0, idlp=0, deny='retry2', newseq='full',
                        sid=0x1234),
    'sp-equal-wide': dict(door=True, did=0x5678, rpid=0xA5A5A5A5, flags=0,
                          ot=49, sp=1, idlp=0xA5A5A5A5, deny='ok',
                          newseq='full', sid=0x1234),
    'sp-equal-id': dict(door=True, did=0x5678, rpid=0x2222, flags=0, ot=49,
                        sp=1, idlp=0x2222, deny='ok', newseq='full',
                        sid=0x1234),
}
