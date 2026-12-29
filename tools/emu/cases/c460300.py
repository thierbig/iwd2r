"""Case 0x460300 -- CGameSprite::IncrementGlobal (ours:
CGameAIBase::IncrementGlobal).

exe 0x460300 reads the action's string1 (this+0x476 -> GetString1
0x41e1b0), uppercases it (0x7fd0f0), splits scope=Left(6) 0x7faa72 /
name=Right(len-6) 0x7fa9f6, and routes on the scope literal via
CString::Compare 0x7e7a54, which RUNS FOR REAL (plain strcmp path,
call 0x7ede60, chosen by image cell 0xa1ac5c == 0).  Unlike SetGlobal
there is NO action-id 306 rand gate (verified against the full disasm:
the prologue goes straight to GetString1 and returns the constant word
at 0x8485c4 == ACTION_DONE in ax).

    "GLOBAL" -> game global hash (inline receiver at game+0x47fc):
                FindKey hit does [var+0x28] += DWORD [this+0x52c]
                (0x4603c6); miss defaults a STACK CVariable (out-of-line
                ctor 0x452bd0), SetName, m_intValue += m_specificID
                (0x460440), AddKey.
                Either way it news a CMessageSetVariable (0x1e bytes) and
                builds it inline (vptr stores zapped by vptr_norm; the
                image empty-static 0x8c1758 pre-stores +0xC/+0x10 are then
                overwritten by operator=(const CString&) 0x7fcd07 with
                Left/Right results: +0xC := sScope, +0x10 := sName;
                nValue at +0x14; flag byte +0x18; dword +0x1a) and posts
                via gbc+0x4980 AddMessage 0x4f7500.
    "LOCALS" -> GetObjectType (vtab slot+4, real 0x45b680) must be
                TYPE_SPRITE (0x84c507 == 49): a non-sprite jumps straight
                to the return 0x46084c -- NO area lookup, NO message.
                GetLocalVariables 0x45b770 -> FindKey hit does the same
                += (0x460562); miss builds the stack var with the inlined
                ctor (template copies 0x7e83a0 + zero stores 0x460585..
                0x4605a5), SetName, m_intValue = m_specificID (ASSIGN,
                0x4605c7) and AddKey through the sprite's own
                m_lLocalVariables (this+0x72B2, read inline).
    other     -> "MYAREA": sScope := (char*)m_pArea (this+0x12, the area
                header's RESREF at CGameArea+0) through operator=(LPCTSTR)
                0x7fcd57; GetArea 0x5b7510 (call 0x4606c2, arg = a copy of sScope); NULL returns
                ACTION_DONE with NO message (no new, no AddMessage);
                else CGameArea::GetVariables 0x453090 (real, lea
                eax,[ecx+0xace]) -> FindKey hit += (0x4606f9); miss
                inlined ctor + SetName + m_intValue = m_specificID
                (ASSIGN, 0x4607cd) + AddKey on area+0xACE; message as
                above (+0xC := sScope, i.e. the AREA name).

Conventions (inherited from c45ede0):
 1. Layout: ours CGameSprite must keep m_pLocalVariables at 0x72B2 and
    CGameObject::m_objectType at 0x4; CVariable::m_intValue must sit at
    0x28 (the compared += write); CInfGame::m_variables at 0x47FC;
    CGameObject::m_pArea at 0x12 -- all asserted via layout pdb.
 2. Lanes: preseed_heap(..., 0) blocks (SS1/LSC/RST/AREA2 CString blobs
    with 12-byte MFC headers, PVAR, NB_MSG, GVH, LVH, AREA, SCOPBUF)
    compare; blk_alloc fake_vtab/gbc/game chain sits outside the compared
    lanes.  NB_MSG bytes +0x19.. are pre-seeded 0xEE so that a store at
    the wrong message offset (byte +0x19 instead of dword +0x1A) shows.
 3. CString-layer callees are stubbed on BOTH sides with matched
    fixtures: GetString1/Left/Right (init_cstr via:'stack0' -- VC6
    hidden sret; Left's count 6 and Right's count len-6 are compared),
    copy ctor and the exe by-value temp helper 0x7fc98f (init_cstr
    via:'ecx_deref_arg0': the temp SHARES the source's data pointer, so
    every by-value CString argument carries its real content),
    MakeUpper and dtor (masked no-ops), operator=(LPCTSTR) (copies the
    pointed-to chars into SCOPBUF).
    Every by-value CString argument is compared BY CONTENT ('cstr:'):
    FindKey name, SetName name, GetArea scope; operator=(LPCTSTR)'s
    LPCTSTR is dereferenced (the MYAREA arm reads CGameArea+0).
    exe-only inline_ok no-op: the 0x7e83a0 stack-var template copy
    (strncpy of ""), operator=(const CString&) 0x7fcd07 (the exe's
    message-string assignments; ours never calls it because its message
    ctor is stubbed -- the opcs pair is pure shape).
 4. Shape-only inline_ok on BOTH sides: GetLocalVariables (ours calls
    it for both the FindKey and the AddKey receiver; the exe calls it
    once and reads this+0x72B2 inline for AddKey), CString dtors and
    the CVariable default ctor (masked no-op: on hit paths ours
    declares the stack variable at arm scope so the ctor fires where
    the exe has none) -- temp counts differ per arm between compilers.
 5. Virtual dispatch through the fake_vtab (E9 thunks, stubs at
    +0x40/+0x50); GetObjectType NOT stubbed (exe runs 0x45b680 via the
    real vtab slot+4, ours via its E9-followed slot), both reading the
    planted this+0x4 ('ot' key, 0x31 = sprite; 0x30/0 = not a sprite).
 6. Globals: g_pBaldurChitin -> gbc; m_pObjectGame (0x1C54) -> game;
    m_cMessageHandler (0x4980) -> gbc+0x4980; game+0x47FC holds the
    fake vptr (exe miss-path AddKey reads the receiver inline).
 7. Operator new scripted per set: 'ok' [NB_MSG], 'none' [] (exhausts
    to 0: a failed new posts AddMessage(NULL, 0) on both sides).
 8. The exe builds the NB_MSG body inline (ids, shared CString data
    pointers, nValue; +0x18 = 0, dword +0x1a = 0); ours goes through
    the stubbed CMessageSetVariable ctor, whose net effect is modeled as
    ours-side write-log entries (final_state replays the write log).
    Sets may report EQUAL(state) by design: write sequences differ,
    final states and calls match.

Coverage: the 23 sets reach 82/82 blocks of the function (HEAD's five
sets: 64/82 -- the whole area arm, the LOCALS non-sprite return and the
three failed-new tails were unseen).  Sets: GLOBAL hit/miss (+ wrap,
negative and 0x10001 addends, failed new both arms), LOCALS hit/miss
(+ wrap, failed new, non-sprite object types 0x30/0 -> early return),
MYAREA hit/miss/NULL m_pArea/NULL GetArea/failed new, plain area-name
hit/miss/NULL name/failed new.
Not compared: the stack CVariable's own bytes (stack lane) -- the
compared value is the one that reaches the message (+0x14), which both
sides read from var+0x28 after the += / =; and the CString layer itself
(Left/Right/MakeUpper/Compare inputs are planted, only Compare's real
routing by content is executed).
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
EXE_AREA_VARS = 0xACE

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


def _msg_ctor(m, raw):
    # Ours constructs the message out of line: write what the arguments of
    # the call say, so a wrong value, scope, name or id shows up as DIFF.
    # Offsets are ours' (CMessage.h): +4 m_targetId, +8 m_sourceId, +0xC
    # m_sScope, +0x10 m_sName, +0x14 m_nValue, +0x18 m_bIncrement (BYTE),
    # +0x1A m_dwFlags (DWORD) -- +0x19 is padding and stays untouched.
    u32 = lambda a: struct.unpack('<I', m.uc.mem_read(a, 4))[0]
    this, name, scope, value, inc, caller, target, flags = raw
    for off, size, v in ((4, 4, target), (8, 4, caller),
                         (0xC, 4, u32(scope)), (0x10, 4, u32(name)),
                         (0x14, 4, value), (0x18, 1, inc & 0xFF),
                         (0x1A, 4, flags)):
        m.uc.mem_write(this + off, (v & 0xFFFFFFFF).to_bytes(4, 'little')[:size])
        m._rec_write(this + off, size, v)
    return this, None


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
        av = layout.our_offsets(pdb, 'CGameArea')['m_variables'][0]
        assert av == EXE_AREA_VARS, 'CGameArea::m_variables drift (exe +0xACE)'
        msg_off = bc['m_cMessageHandler'][0]
    else:
        msg_off = EXE_GBC_MSGH

    def blob(content, slen, size=0x20, nrefs=0x100):
        pad = size - 12 - slen
        raw = m.preseed_heap(
            size, struct.pack('<iii', nrefs, slen, size - 12)
            + content + b'\0' * pad, 0)
        return raw + 12

    def cstr_bytes(p):
        data = bytearray()
        while len(data) < 64:
            b = m.uc.mem_read(p + len(data), 1)[0]
            if b == 0:
                break
            data.append(b)
        return bytes(data)

    def cstr_obj(v):
        # v = the one stack word of a CString passed BY VALUE: the temp's
        # data pointer.  Compare what it points at, not where.
        return 'cstr:' + (cstr_bytes(v).decode('latin-1') if v else '<NULL>')

    SS1 = blob(b'INCREMENTMYVAR', 14)
    scope_text = inp['scope']
    LSC = blob(scope_text.encode(), len(scope_text))
    RST = blob(b'MYVAR', 5)
    PVAR = m.preseed_heap(0x30, b'\xee' * 0x30, 0)
    m.uc.mem_write(PVAR + 0x28, struct.pack('<I', inp['pvar0']))
    # the message block: bytes +0x19.. stay 0xEE unless a store lands
    NB_MSG = m.preseed_heap(0x50, b'\0' * 0x19 + b'\xee' * (0x50 - 0x19), 0)
    GVH = m.preseed_heap(0x10, bytes(0x10), 0)
    LVH = m.preseed_heap(0x10, bytes(0x10), 0)
    SCOPBUF = m.preseed_heap(0x20, bytes(0x20), 0)
    # CGameArea product: 0xEE everywhere except the header RESREF at +0
    # (what the MYAREA arm reads through (char*)m_pArea) and the hash
    AREA = m.preseed_heap(0xB00, b'\xee' * 0xB00, 0)
    area_name = inp.get('area_name', 'AR0602')
    m.uc.mem_write(AREA + 0, area_name.encode() + b'\0')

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
    m.uc.mem_write(AREA + EXE_AREA_VARS, struct.pack('<I', fake))

    find = PVAR if inp['find'] else 0
    area = AREA if inp['area'] else 0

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

    m.uc.mem_write(this + EXE_OT_OFF, bytes([inp.get('ot', 0x31)]))
    m.uc.mem_write(this + 0x5C, struct.pack('<I', inp['id']))
    m.uc.mem_write(this + 0x476, struct.pack('<H', inp['actionID']))
    m.uc.mem_write(this + 0x52C, struct.pack('<I', inp['specID']))
    m.uc.mem_write(this + 0x538, struct.pack('<I', SS1))
    m.uc.mem_write(this + EXE_LV_OFF, struct.pack('<I', LVH))
    # CGameObject::m_pArea (exe +0x12): the MYAREA arm reads the area
    # name at CGameArea+0 through (char*)m_pArea; 0 = no area.
    m.uc.mem_write(this + 0x12, struct.pack('<I', AREA if inp['marea'] else 0))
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
    # raw args: this, sret slot, count -- the count is compared
    m.add_stub({'name': 'CString::Left', 'kind': 'code',
                'addr': addrs['left_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                'action': 'init_cstr', 'via': 'stack0', 'val': LSC})
    m.add_stub({'name': 'CString::Right', 'kind': 'code',
                'addr': addrs['right_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, None],
                'action': 'init_cstr', 'via': 'stack0', 'val': RST})
    if side == 'orig':
        # exe by-value CString arg temp: push ecx (slot) / mov ecx,esp /
        # push edx (src) / call -> callee pops the arg only (ret 4).
        # The temp shares the SOURCE's data pointer (sName at FindKey 0x46039f/
        # 0x460546/0x4606dd and SetName 0x460432/0x4605b9/0x4607bf, sScope
        # at GetArea 0x4606b0), so each argument carries its own content.
        m.add_stub({'name': 'CString temp ctor helper', 'kind': 'code',
                    'addr': addrs['temp_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 4, 'arg_masks': [0, 0, 0],
                    'inline_ok': True,
                    'action': 'init_cstr', 'via': 'ecx_deref_arg0'})
        # strncpy("", 0x20) of the inlined CVariable default ctor (0x20 =
        # sizeof(SCRIPTNAME)); cdecl caller-cleans.  Masked inline_ok
        # no-op: the stack var's bytes are not a compared lane.
        m.add_stub({'name': 'strncpy(template)', 'kind': 'code',
                    'addr': addrs['blkcpy_orig'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, None],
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

    def _opch(mach, raw):
        # CString::operator=(LPCTSTR): raw = [this, LPCTSTR].  The chars
        # (or NULL) are what both sides hand over -- dereference and
        # compare; the copy lands in SCOPBUF and *this := SCOPBUF.
        src = raw[1]
        text = cstr_bytes(src) if src else b''
        if src:
            mach.uc.mem_write(SCOPBUF, text + b'\0')
            mach._rec_write_bytes(SCOPBUF, text + b'\0')
        mach.uc.mem_write(raw[0], struct.pack('<I', SCOPBUF if src else 0))
        mach._rec_write(raw[0], 4, SCOPBUF if src else 0)
        return raw[0], ['scope', 'cstr:' + text.decode('latin-1') if src
                        else 'cstr:<NULL>']

    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['opch_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _opch})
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

    def _findkey(mach, raw):
        # raw = [hash, &temp]: the receiver (game+0x47FC / LVH / area+0xACE)
        # and the name's content are the compared semantics.
        return find, [mach._norm(raw[0]), cstr_obj(raw[1]),
                      'ret:' + mach._norm(find)]

    m.add_stub({'name': 'CVariableHash::FindKey', 'kind': 'code',
                'addr': FINDKEY_S, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _findkey})

    def _addkey(mach, raw):
        return 0, [mach._norm(raw[0]), 'var']

    m.add_stub({'name': 'CVariableHash::AddKey', 'kind': 'code',
                'addr': ADDKEY_S, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _addkey})

    def _setname(mach, raw):
        return 0, ['var', cstr_obj(raw[1])]

    m.add_stub({'name': 'CVariable::SetName', 'kind': 'code',
                'addr': addrs['setname_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _setname})
    # inline_ok BOTH sides: on miss paths the exe really does call its
    # CVariable default ctor (0x452BD0, before SetName) and so do we; on
    # hit paths ours declares the stack variable at arm scope so the ctor
    # fires where the exe has none (the exe inlines it on its miss paths).
    # The ctor is a masked no-op with no writes -- pure call-shape noise;
    # SetName/AddKey/FindKey carry the compared semantics.
    m.add_stub({'name': 'CVariable::CVariable', 'kind': 'code',
                'addr': addrs['varctor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'inline_ok': True,
                'default': {'ret': 0}})

    def _getarea(mach, raw):
        return area, ['game', cstr_obj(raw[1]),
                      'ret:' + mach._norm(area)]

    m.add_stub({'name': 'CInfGame::GetArea', 'kind': 'code',
                'addr': addrs['getarea_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': _getarea})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': NB_MSG}, 'rets': [NB_MSG] if inp['new'] else []})
    # message pointer compared: the new'd block, or 0 after a failed new
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmessage_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CMessageSetVariable::CMessageSetVariable',
                    'kind': 'code', 'addr': addrs['msgctor_ours'],
                    'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                    'arg_masks': [0] * 8, 'inline_ok': True,
                    'action': _msg_ctor})
    return m


def _set(scope, spec, **kw):
    d = dict(scope=scope, id=0x1234, actionID=305, specID=spec, pvar0=0x11,
             find=1, new=1, area=0, marea=1)
    d.update(kw)
    return d


SETS = {
    # ---- GLOBAL: game hash, hit += / miss default + +=
    'global-hit': _set('GLOBAL', 0x22),
    'global-miss': _set('GLOBAL', 0x33, pvar0=0xEEEEEE00, find=0),
    'global-hit-neg': _set('GLOBAL', 0xFFFFFFFF, id=0x80000012, ot=0x30),
    'global-hit-wide': _set('GLOBAL', 0x10001, pvar0=0x7FFFFFFF),
    'global-hit-wrap': _set('GLOBAL', 2, pvar0=0xFFFFFFFE),
    'global-miss-wrap': _set('GLOBAL', 0x80000000, pvar0=0, find=0),
    'global-hit-failed-new': _set('GLOBAL', 0x22, new=0),
    'global-miss-failed-new': _set('GLOBAL', 0x33, find=0, new=0),
    # ---- LOCALS: sprite only
    'locals-hit': _set('LOCALS', 0x22),
    'locals-miss': _set('LOCALS', 0x44, pvar0=0xEEEEEE00, find=0),
    'locals-hit-wrap': _set('LOCALS', 0x80000001, pvar0=0x7FFFFFFF),
    'locals-hit-failed-new': _set('LOCALS', 0x22, new=0),
    # non-sprite + LOCALS: the exe jumps straight to the return
    'locals-nonsprite': _set('LOCALS', 0x22, ot=0x30),
    'locals-nonsprite-long': _set('LOCALS', 0x22, ot=0),
    # ---- MYAREA: scope := the area's own name, no area -> no message
    'myarea-null': _set('MYAREA', 0x55, find=0, area=0),
    'myarea-hit': _set('MYAREA', 0x55, area=1),
    'myarea-miss': _set('MYAREA', 0x66, pvar0=0xEEEEEE00, find=0, area=1,
                        area_name='AR1100'),
    'myarea-noarea': _set('MYAREA', 0x55, find=0, area=0, marea=0),
    'myarea-hit-failed-new': _set('MYAREA', 0x55, area=1, new=0),
    # ---- explicit area name as scope
    'area-name-hit': _set('AR0602', 0x77, area=1),
    'area-name-miss': _set('AR0602', 0x88, pvar0=0, find=0, area=1),
    'area-name-null': _set('AR0602', 0x77, area=0),
    'area-name-miss-failed-new': _set('AR0602', 0x88, find=0, area=1, new=0),
}
