"""Case 0x460300 -- CGameSprite::IncrementGlobal (ours:
CGameAIBase::IncrementGlobal).

exe 0x460300 reads the action's string1 (this+0x476 -> GetString1
0x41e1b0), uppercases it (0x7fd0f0), splits scope=Left(6) 0x7faa72 /
name=Right(len-6) 0x7fa9f6, and routes on the scope literal via
CString::Compare 0x7e7a54 (exe-only, scripted rets).  Unlike SetGlobal
there is NO action-id 306 rand gate (verified against the full disasm:
the prologue goes straight to GetString1 and returns the constant word
at 0x8485c4 == ACTION_DONE in ax).

    "GLOBAL" -> game global hash (inline receiver at game+0x47fc):
                FindKey hit does [var+0x28] += m_specificID (this+0x52C);
                miss defaults a STACK CVariable (exe block-copies the
                static template at 0x8c5cf8 via cdecl 0x7e83a0 -- stubbed
                inline_ok), SetName, m_intValue += m_specificID, AddKey.
                Either way it news a CMessageSetVariable (0x1e bytes) and
                builds it inline (vptr stores zapped by vptr_norm; the
                image empty-static 0x8c1758 pre-stores +0xC/+0x10 are then
                overwritten by operator=(const CString&) 0x7fcd07 with
                Left/Right results: +0xC := sScope, +0x10 := sName;
                nValue at +0x14; flag byte +0x18; dword +0x1a) and posts
                via gbc+0x4980 AddMessage 0x4f7500.
    "LOCALS" -> requires GetObjectType()==TYPE_SPRITE (this+0x4 == 49;
                vtab 0x8485ec slot+4); GetLocalVariables 0x45b770 ->
                FindKey hit does the same +=; miss builds the stack var
                with SetName + m_intValue = m_specificID (assign, not
                +=) and AddKey through the sprite's own m_lLocalVariables
                (this+0x72B2, read inline for the AddKey receiver).
    "MYAREA" -> sScope := area name via operator=(LPCTSTR) 0x7fcd57,
                GetObjectGame -> GetArea 0x5b7510; NULL returns
                ACTION_DONE with NO message (no new, no AddMessage).

Conventions (inherited from c45ede0):
 1. Layout: ours CGameSprite must keep m_pLocalVariables at 0x72B2 and
    CGameObject::m_objectType at 0x4; CVariable::m_intValue must sit at
    0x28 (the compared += write); CInfGame::m_variables at 0x47FC;
    CGameObject::m_pArea at 0x12 -- all asserted via layout pdb.
 2. Lanes: preseed_heap(..., 0) blocks (SS1/LSC/RST/AREA2 CString blobs
    with 12-byte MFC headers, PVAR, NB_MSG, GVH, LVH) compare;
    blk_alloc fake_vtab/gbc/game chain sits outside the compared lanes.
 3. CString-layer callees are stubbed on BOTH sides with matched
    fixtures: GetString1/Left/Right (init_cstr via:'stack0' -- VC6
    hidden sret), copy ctor (init_cstr via:'ecx_deref_arg0'), MakeUpper
    and dtor (masked no-ops), operator=(LPCTSTR) with the AREA2 fixture.
    The exe's by-value CString temp helper 0x7fc98f is stubbed with
    val=RST: every exe call site materializes a copy of sName (FindKey
    arg 0x46039f, SetName arg 0x460432/0x4605b9, GetArea arg 0x4606b0)
    -- ours materializes its copies with the real inline-ok copy ctor,
    so FindKey's args match on content (RST) while GetArea's arg must
    stay masked (ours copies sScope=AREA2 there, exe's shared-stub temp
    holds RST; a single stub val cannot be per-site).
    exe-only inline_ok no-ops: Compare 0x7e7a54, the temp helper, the
    0x7e83a0 stack-var template copy, and operator=(const CString&)
    0x7fcd07 (the exe's message-string assignments; ours never calls it
    because its message ctor is stubbed -- the opcs pair is pure shape).
 4. Shape-only inline_ok on BOTH sides: GetLocalVariables (ours calls
    it for both the FindKey and the AddKey receiver; the exe calls it
    once and reads this+0x72B2 inline for AddKey) and CString dtors
    (temp counts differ per arm between compilers).
 5. Virtual dispatch through the fake_vtab (E9 thunks, stubs at
    +0x40/+0x50); GetObjectType NOT stubbed (exe runs 0x45b680 via the
    real vtab slot+4, ours via its E9-followed slot), both reading the
    planted this+0x4 == 49.
 6. Globals: g_pBaldurChitin -> gbc; m_pObjectGame (0x1C54) -> game;
    m_cMessageHandler (0x4980) -> gbc+0x4980; game+0x47FC holds the
    fake vptr (exe miss-path AddKey reads the receiver inline).
 7. Operator new scripted per set: hit [NB_MSG], miss [NB_MSG] (the
    miss variable is a stack object -- no NB_CVAR), MYAREA-null [].
 8. The exe builds the NB_MSG body inline (ids, shared CString data
    pointers, nValue; +0x18/+0x1a stay zero); ours goes through the
    stubbed CMessageSetVariable ctor, whose net effect is modeled as
    ours-side write-log entries (final_state replays the write log).
    Sets may report EQUAL(state) by design: write sequences differ,
    final states and calls match.

Undriven: the MYAREA pArea-non-null branch (exe 0x460775-0x460830: a
real CGameArea product whose m_variables hash lives at +0xACE; GetArea
is stubbed ret 0 in every set) and the exe Compare literal strings.
"""

import struct
from pathlib import Path

EXE_GBC_CELL = 0x8CF6DC
EXE_GBC_GAME = 0x1C54
EXE_GBC_MSGH = 0x4980
EXE_VTAB = 0x8485EC
EXE_GETOT = 0x45B680
EXE_OT_OFF = 0x4
EXE_LV_OFF = 0x72B2
EXE_EMPTY_CELL = 0x8C1758

CASE = {
    'name': 'CGameAIBase::IncrementGlobal (exe CGameSprite::IncrementGlobal)',
    'short': 'incglobal',
    'exe': 0x460300,
    'ours': ('map', '?IncrementGlobal@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'vptr_norm': True,
    'extra': {
        'gbc_cell_orig': EXE_GBC_CELL,
        'gbc_cell_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'vtab_orig': EXE_VTAB,
        'vtab_ours': ('map', '??_7CGameAIBase@@6B@'),
        'gs1_orig': 0x41E1B0,
        'gs1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'mu_orig': 0x7FD0F0,
        'mu_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'left_orig': 0x7FAA72,
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'right_orig': 0x7FA9F6,
        'right_ours': ('map', '?Right@CString@@QBE?AV1@H@Z'),
        'cmp_orig': 0x7E7A54,
        'temp_orig': 0x7FC98F,
        'blkcpy_orig': 0x7E83A0,
        'ctor_orig': 0x7FCC88,
        'ctor_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'dtor_orig': 0x7FCC1A,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'opch_orig': 0x7FCD57,
        'opch_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'opcs_orig': 0x7FCD07,
        'opcs_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'getv_orig': 0x4286A0,
        'getv_ours': ('map', '?GetVariables@CInfGame@@QAEPAVCVariableHash@@XZ'),
        'getlv_orig': 0x45B770,
        'getlv_ours': ('map',
                       '?GetLocalVariables@CGameSprite@@QAEPAVCVariableHash@@XZ'),
        'setname_orig': 0x452C60,
        'setname_ours': ('map', '?SetName@CVariable@@QAEXVCString@@@Z'),
        'varctor_orig': 0x452BD0,
        'varctor_ours': ('map', '??0CVariable@@QAE@XZ'),
        'getarea_orig': 0x5B7510,
        'getarea_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'getot_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addmessage_orig': 0x4F7500,
        'addmessage_ours': ('map',
                            '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'msgctor_ours': ('map',
                         '??0CMessageSetVariable@@QAE@ABVCString@@0HEHHI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        go = layout.our_offsets(pdb, 'CGameObject')
        sp = layout.our_offsets(pdb, 'CGameSprite')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        assert go['m_objectType'][0] == EXE_OT_OFF
        assert sp['m_pLocalVariables'][0] == EXE_LV_OFF, \
            'CGameSprite::m_pLocalVariables drift (BART lane)'
        assert bc['m_pObjectGame'][0] == EXE_GBC_GAME
        assert go['m_pArea'][0] == 0x12, 'CGameObject::m_pArea drift'
        assert layout.our_offsets(pdb, 'CInfGame')['m_variables'][0] == 0x47FC, \
            'CInfGame::m_variables drift (exe inline AddKey receiver)'
        assert layout.our_offsets(pdb, 'CVariable')['m_intValue'][0] == 0x28, \
            'CVariable::m_intValue drift (the compared += write)'
        msg_off = bc['m_cMessageHandler'][0]
    else:
        msg_off = EXE_GBC_MSGH

    def blob(content, slen, size=0x20, nrefs=0x100):
        pad = size - 12 - slen
        raw = m.preseed_heap(
            size, struct.pack('<iii', nrefs, slen, size - 12)
            + content + b'\0' * pad, 0)
        return raw + 12

    SS1 = blob(b'INCREMENTMYVAR', 14)
    LSC = blob(inp['scope'].encode(), len(inp['scope']))
    RST = blob(b'MYVAR', 5)
    AREA2 = blob(b'AR0000', 6)
    PVAR = m.preseed_heap(0x30, bytes(0x30), 0)
    NB_MSG = m.preseed_heap(0x50, bytes(0x50), 0)
    m.uc.mem_write(PVAR + 0x28, struct.pack('<I', inp['pvar0']))
    if inp['newseq'] != 'none':
        # The message body's final content: the exe builds it inline (real
        # runtime writes land in its write log); ours goes through the
        # stubbed CMessageSetVariable ctor (real code would AddRef the
        # shared blobs, an out-of-scope asymmetry).  final_state() replays
        # the WRITE LOG onto the init snapshots, so the ctor's net effect
        # is modeled as write-log entries: ids at +4/+8, the shared
        # CString data pointers at +0xC (sScope -> LSC) and +0x10 (sName
        # -> RST -- the exe tail 0x46074b assigns scope/name in that
        # order), nValue at +0x14.  Write sequences therefore differ by
        # design; sets report EQUAL(state).
        from machine import HEAP_LO
        off = NB_MSG - HEAP_LO
        m.writes.extend([
            ('heap', off + 4, 4, inp['id']),
            ('heap', off + 8, 4, inp['id']),
            ('heap', off + 0xC, 4, LSC),
            ('heap', off + 0x10, 4, RST),
            ('heap', off + 0x14, 4, inp['nValue']),
        ])
    GVH = m.preseed_heap(0x10, bytes(0x10), 0)
    LVH = m.preseed_heap(0x10, bytes(0x10), 0)

    # fake vtable for the variable hashes: slot0 -> AddKey thunk,
    # slot4 -> FindKey thunk, both E9-jumping to scratch stub addresses
    # inside the same blk_alloc'd block (outside the compared lanes).
    fake = blk_alloc(0x60)
    ADDKEY_S = fake + 0x40
    FINDKEY_S = fake + 0x50
    m.uc.mem_write(fake + 0x10, b'\xe9' + struct.pack('<i', ADDKEY_S - fake - 0x15))
    m.uc.mem_write(fake + 0x18, b'\xe9' + struct.pack('<i', FINDKEY_S - fake - 0x1D))
    m.uc.mem_write(fake + 0x20, b'\xe9' + struct.pack('<i', FINDKEY_S - fake - 0x25))
    m.uc.mem_write(fake + 0, struct.pack('<III', fake + 0x10, fake + 0x18,
                                        fake + 0x20))
    m.uc.mem_write(GVH + 0, struct.pack('<I', fake))
    m.uc.mem_write(LVH + 0, struct.pack('<I', fake))

    NEWSEQ = {'hit': [NB_MSG], 'miss': [NB_MSG], 'none': []}
    find = PVAR if inp['find'] else 0

    # plant the real per-side vtable; prove slot+4 dispatches GetObjectType.
    vtab = addrs['vtab_' + side]
    m.uc.mem_write(this + 0, struct.pack('<I', vtab))
    got = addrs['getot_ours'] if side == 'ours' else EXE_GETOT
    ap = struct.unpack('<I', m.uc.mem_read(vtab + EXE_OT_OFF + 0, 4))[0]
    for _ in range(4):
        if ap == got:
            break
        assert m.uc.mem_read(ap, 1) == b'\xe9', (side, hex(ap), 'not a thunk')
        rel = struct.unpack('<i', m.uc.mem_read(ap + 1, 4))[0]
        ap = ap + 5 + rel
    assert ap == got, (side, hex(ap), hex(got))

    m.uc.mem_write(this + EXE_OT_OFF, b'\x31')
    m.uc.mem_write(this + 0x5C, struct.pack('<I', inp['id']))
    m.uc.mem_write(this + 0x476, struct.pack('<H', inp['actionID']))
    m.uc.mem_write(this + 0x52C, struct.pack('<H', inp['specID']))
    m.uc.mem_write(this + 0x530, struct.pack('<H', inp['specID2']))
    m.uc.mem_write(this + 0x538, struct.pack('<I', SS1))
    m.uc.mem_write(this + EXE_LV_OFF, struct.pack('<I', LVH))
    # CGameObject::m_pArea (exe +0x12): ours derefs it for the MYAREA
    # sScope char* (opch arg0 is masked, only the read must not fault);
    # point it at mapped scratch inside the this block
    m.uc.mem_write(this + 0x12, struct.pack('<I', this + 0x6000))
    if side == 'orig':
        m.uc.mem_write(EXE_EMPTY_CELL, struct.pack('<I', LSC))
    # this (0x7300 for the 0x72B2 m_lLocalVariables plant) plus the fake
    # vtab exhausts the 0x8000 blk-pool sentinel, so the gbc/game chain
    # lives in its own RWX map outside the compared lanes
    m.uc.mem_map(0x20000000, 0xa000)
    gbc = 0x20000000
    game = 0x20004A00
    m.uc.mem_write(addrs['gbc_cell_' + side], struct.pack('<I', gbc))
    m.uc.mem_write(gbc + EXE_GBC_GAME, struct.pack('<I', game))
    m.uc.mem_write(gbc + msg_off, struct.pack('<I', gbc + EXE_GBC_MSGH))
    # exe miss-path AddKey is inline: receiver object AT game+0x47FC, vptr
    # read FROM it -> the cell must hold the fake vtable pointer
    m.uc.mem_write(game + 0x47FC, struct.pack('<I', fake))

    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['gs1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'init_cstr', 'via': 'stack0', 'val': SS1})
    m.add_stub({'name': 'CString::MakeUpper', 'kind': 'code',
                'addr': addrs['mu_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::Left', 'kind': 'code',
                'addr': addrs['left_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0],
                'action': 'init_cstr', 'via': 'stack0', 'val': LSC})
    m.add_stub({'name': 'CString::Right', 'kind': 'code',
                'addr': addrs['right_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0],
                'action': 'init_cstr', 'via': 'stack0', 'val': RST})
    if side == 'orig':
        m.add_stub({'name': 'CString::Compare', 'kind': 'code',
                    'addr': addrs['cmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'arg_masks': [0, 0],
                    'inline_ok': True, 'default': {'ret': 0},
                    'rets': list(inp['cmp'])})
        # exe by-value CString arg temp: push ecx (slot) / mov ecx,esp /
        # push edx (src) / call -> callee pops the arg only (ret 4).
        # val=RST: every IncrementGlobal call site copies sName here
        # (FindKey 0x46039f, SetName 0x460432/0x4605b9, GetArea 0x4606b0).
        m.add_stub({'name': 'CString temp ctor helper', 'kind': 'code',
                    'addr': addrs['temp_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'action': 'init_cstr', 'val': RST})
        # VC6 default-constructs the LOCALS stack CVariable by block-
        # copying the static template at 0x8c5cf8 (dest, src, 0x20),
        # cdecl caller-cleans; stub as a masked inline_ok no-op so the
        # real CRT copy never runs (the stack var is not compared).
        m.add_stub({'name': 'block copy helper', 'kind': 'code',
                    'addr': addrs['blkcpy_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, 0],
                    'inline_ok': True, 'default': {'ret': 0}})
    # inline_ok on both sides: ours calls GetLocalVariables for both the
    # FindKey and the AddKey receiver, the exe calls it once and reads
    # this+0x72B2 inline for AddKey -- same writes, different call SHAPE
    # (Task-192 precedent).  Same story for the MYAREA by-value GetArea
    # arg temp (exe inline-ok helper vs ours' real copy ctor).
    m.add_stub({'name': 'CGameSprite::GetLocalVariables', 'kind': 'code',
                'addr': addrs['getlv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': LVH}})
    m.add_stub({'name': 'CString::CString(const CString&)', 'kind': 'code',
                'addr': addrs['ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0], 'inline_ok': True,
                'action': 'init_cstr', 'via': 'ecx_deref_arg0'})
    # dtor counts differ per arm between the compilers (temp counts);
    # the stub is a masked no-op, so drop the records entirely.
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['opch_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'init_cstr', 'val': AREA2})
    # the exe assigns the message strings via opcs (in-arm or in the
    # shared tail 0x46074b); ours never calls it (stubbed message ctor)
    # -> pure shape, inline_ok on the exe side only.
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': addrs['opcs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'inline_ok': side == 'orig',
                'action': 'init_cstr', 'via': 'ecx_deref_arg0'})
    m.add_stub({'name': 'CInfGame::GetVariables', 'kind': 'code',
                'addr': addrs['getv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': GVH}})
    m.add_stub({'name': 'CVariableHash::FindKey', 'kind': 'code',
                'addr': FINDKEY_S, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}, 'rets': [find]})
    m.add_stub({'name': 'CVariableHash::AddKey', 'kind': 'code',
                'addr': ADDKEY_S, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVariable::SetName', 'kind': 'code',
                'addr': addrs['setname_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    # inline_ok BOTH sides: on miss paths the exe really does call its
    # CVariable default ctor (0x452BD0, before SetName) and so do we; on
    # hit paths ours declares the stack variable at arm scope so the ctor
    # fires where the exe has none.  The ctor is a masked no-op with no
    # writes -- pure call-shape noise; SetName/AddKey/FindKey carry the
    # compared semantics.
    m.add_stub({'name': 'CVariable::CVariable', 'kind': 'code',
                'addr': addrs['varctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True,
                'default': {'ret': 0}})
    # the by-value GetArea arg must stay masked: exe's shared temp stub
    # holds RST while ours' copy-ctor temp shares sScope=AREA2
    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'code',
                'addr': addrs['getarea_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}, 'rets': [inp['area']]})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': NB_MSG}, 'rets': NEWSEQ[inp['newseq']]})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmessage_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CMessageSetVariable::CMessageSetVariable',
                    'kind': 'code', 'addr': addrs['msgctor_ours'],
                    'conv': 'thiscall', 'nargs': 8, 'pop': 32,
                    'arg_masks': [0] * 9, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'global-hit': dict(scope='GLOBAL', id=0x1234, actionID=305, specID=0x22,
                       specID2=0, pvar0=0x11, nValue=0x33, find=1,
                       newseq='hit', area=0, cmp=(0,)),
    'global-miss': dict(scope='GLOBAL', id=0x1234, actionID=305, specID=0x33,
                        specID2=0, pvar0=0, nValue=0x33, find=0,
                        newseq='miss', area=0, cmp=(0,)),
    'locals-hit': dict(scope='LOCALS', id=0x1234, actionID=305, specID=0x22,
                       specID2=0, pvar0=0x11, nValue=0x33, find=1,
                       newseq='hit', area=0, cmp=(5, 0)),
    'locals-miss': dict(scope='LOCALS', id=0x1234, actionID=305, specID=0x44,
                        specID2=0, pvar0=0, nValue=0x44, find=0,
                        newseq='miss', area=0, cmp=(5, 0)),
    'myarea-null': dict(scope='MYAREA', id=0x1234, actionID=305, specID=0x55,
                        specID2=0, pvar0=0, nValue=0x55, find=0,
                        newseq='none', area=0, cmp=(5, 5, 0)),
}
