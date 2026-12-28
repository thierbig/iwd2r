"""Case 0x462910 -- CGameAIBase::SetGlobalTimer (exe CGameSprite::
SetGlobalTimer).

exe 0x462910 shares IncrementGlobal's prologue: GetString1(this+0x476)
0x41e1b0, MakeUpper 0x7fd0f0, scope=Left(6) 0x7faa72, name=Right(len-6)
0x7fa9f6, then routes on the scope literal via CString::Compare 0x7e7a54
(exe-only, scripted rets).  SetGlobalTimer adds TWO action-id gates the
IncrementGlobal case proved absent there:

    0x462983  cmp word [this+0x476], 0x133 (307, SetGlobalTimerRandom):
              reloads m_specificID [this+0x52c] / m_specificID2
              [this+0x530] as DWORDS, rand() 0x7e8160 + idiv range-fold,
              stores the new specificID back.  DRIVEN (sets *-random-*):
              rand stubbed per set on both sides (0x7e8160 / iwd2r_rand),
              both folds (jge 0x4629dc / jle 0x4629ed) and the equal pair
              (no rand call); the rolled value is the timer in the message.
              sName becomes Right(len-7) through a temp + opcs 0x4629b8.
    0x462afd / 0x462c32 / 0x462e83  cmp word [this+0x476], 0x134 (308,
              SetGlobalTimerOnce): on a running timer the GLOBAL and
              MYAREA arms return early (no write, no message); the
              LOCALS arm still posts the message with the OLD value
              (ours' NOTE/DEVIATION comment says the same -- this case
              proves both sides really do send it).

The timer value both arms write is  [game+0x1B78] + 15*m_specificID
(0x462a85-0x462a91: lea*3/lea*4/add -- CTimerWorld::m_gameTime plus
nTime * TIMESCALE_MSEC_PER_SEC, ours' constant is 15 too) -- planted at
fake game+0x1B78, asserted for ours via layout (CInfGame::m_worldTime +
CTimerWorld::m_gameTime == 0x1B78, m_gameTime at CTimerWorld+0).

    "GLOBAL" -> game global hash (inline receiver at game+0x47fc):
                FindKey hit (after the 308 gate) writes [pvar+0x28] =
                value; miss defaults a STACK CVariable (exe block-copies
                the static template 0x8c5cf8 via cdecl 0x7e83a0 --
                stubbed inline_ok; its CVariable ctor 0x452bd0 really
                runs too), SetName, AddKey, same value into the message.
                Either way it news a CMessageSetVariable (0x1e bytes),
                builds it inline (ids from [this+0x5c] at +4/+8; empty-
                static 0x8c1758 pre-stores +0xC/+0x10 then overwritten
                by opcs 0x7fcd07 with sScope/sName; nValue at +0x14) and
                posts via gbc+0x4980 AddMessage 0x4f7500.
    "LOCALS" -> requires GetObjectType()==TYPE_SPRITE (this+0x4 == 49,
                vtab 0x8485ec slot+4); GetLocalVariables 0x45b770 ->
                FindKey hit writes unless 308; miss builds the stack var
                (SetName + value, AddKey through this+0x72B2 inline).
                The message goes out on hit-miss-AND-running-once alike.
    "MYAREA" -> sScope := area name via operator=(LPCTSTR) 0x7fcd57
                (0x462d0c pushes [this+0x12] = m_pArea unchecked; the
                callee takes NULL as ""), GetObjectGame 0x40cb10 -> GetArea
                0x5b7510; NULL returns ACTION_DONE with NO message.  With
                an area: CGameArea::GetVariables 0x453090 -> FindKey; hit
                writes unless 308, miss AddKey (inline receiver
                [pArea+0xACE]) -- driven by myarea-hit/-miss/-once-hit and
                the area-default-* sets (a RESREF scope, all three Compare
                results non-zero).

Conventions (inherited from c460300):
 1. Layout: ours CGameSprite keeps m_pLocalVariables at 0x72B2 and
    CGameObject::m_objectType at 0x4; CVariable::m_intValue at 0x28 (the
    compared write); CInfGame::m_variables at 0x47FC; m_curAction at
    CGameAIBase+0x476 -- all asserted via layout pdb.  DELIBERATE
    DEVIATION (documented in CAIAction.h): ours aligns m_specificID to
    +0xB8 (exe +0xB6) and m_specificID2 to +0xBC (exe +0xBA), growing
    CAIAction 0xD6 -> 0xD8 -- the exe reads them at this+0x52C/0x530,
    ours at +0x52E/0x532; the fixture plants the planted dword at BOTH
    pairs (ours' offsets resolved from the pdb, never pinned).
 2. Lanes: preseed_heap(..., 0) blocks (SS1/LSC/RST/AREA2 CString blobs
    with 12-byte MFC headers, PVAR, NB_MSG, GVH, LVH) compare; blk_alloc
    fake_vtab/gbc/game chain sits outside the compared lanes.
 3. CString-layer callees are stubbed on BOTH sides with matched
    fixtures: GetString1/Left/Right (init_cstr via:'stack0' -- VC6
    hidden sret), copy ctor (init_cstr via:'ecx_deref_arg0'), MakeUpper
    and dtor (masked no-ops), operator=(LPCTSTR) with the AREA2 fixture.
    The exe's by-value CString temp helper 0x7fc98f is stubbed with
    val=RST: every exe call site materializes a copy of sName (FindKey,
    SetName, GetArea args) -- ours materializes its copies with the real
    inline-ok copy ctor, so FindKey's args match on content (RST) while
    GetArea's arg must stay masked (ours copies sScope=AREA2 there,
    exe's shared-stub temp holds RST; a single stub val cannot be
    per-site).  exe-only inline_ok no-ops: Compare 0x7e7a54, the temp
    helper, the 0x7e83a0 stack-var template copy, and operator=(const
    CString&) 0x7fcd07 (the exe's message-string assignments; ours never
    calls it because its message ctor is stubbed -- the opcs pair is
    pure shape).
 4. Shape-only inline_ok on BOTH sides: GetLocalVariables (ours calls it
    for both the FindKey and the AddKey receiver; the exe calls it once
    and reads this+0x72B2 inline for AddKey) and CString dtors (temp
    counts differ per arm between compilers).
 5. Virtual dispatch through the fake_vtab (E9 thunks, stubs at
    +0x40/+0x50); GetObjectType NOT stubbed (exe runs 0x45b680 via the
    real vtab slot+4, ours via its E9-followed slot), both reading the
    planted this+0x4 == 49.
 6. Globals: g_pBaldurChitin -> gbc; m_pObjectGame (0x1C54) -> game;
    m_cMessageHandler (0x4980) -> gbc+0x4980; game+0x47FC holds the fake
    vptr (exe miss-path AddKey reads the receiver inline); game+0x1B78
    holds the planted gameTime.
 7. Operator new scripted per set: hit/miss [NB_MSG], none [].
 8. The exe builds the NB_MSG body inline (ids, shared CString data
    pointers, nValue; +0x18/+0x1a stay zero); ours goes through the
    stubbed CMessageSetVariable ctor, whose net effect is modeled as
    ours-side write-log entries (final_state replays the write log).
    Sets may report EQUAL(state) by design: write sequences differ,
    final states and calls match.

Task-260 additions (stub rets FLIPPED per set, proven by the block
reach: 67/96 -> 93/96):
 9. GetArea stub returns a fake area (area=1) whose hash object pointer
    sits at +0xACE (exe inline AddKey receiver; asserted equal for ours
    through the compared receiver).  CGameArea::GetVariables stubbed on
    both sides -> GVH (areavars=1).
10. Compared receivers/pointers: AddKey's this (arg_masks [None, 0]):
    game+0x47FC / LVH / pArea+0xACE on both sides alike; with opch_ptr=1
    operator=(LPCTSTR)'s char* is compared too: exe [this+0x12], ours
    &m_pArea->m_header.m_areaName -- the same cell (parea=0 plants a NULL
    m_pArea: both hand over NULL, both come back with ACTION_DONE and no
    message; no crash on either side, so ours keeps its unguarded read).
11. otype plants CGameObject::m_objectType (49 default); 0x30 turns the
    LOCALS arm away (set locals-not-sprite).
12. specID is a DWORD on both sides (0x10005 keeps its high word) and
    the timer arithmetic wraps signed 32-bit (0xFFFFFFFD -> GT-45).

Undriven: the three failed-new tails (operator new scripted non-NULL in
every set that reaches new: 0x462cc3, 0x462e66, 0x462f18); the real
rand() and the real CString::Compare literals (both scripted).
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
EXE_ACTION_OFF = 0x476
EXE_SID_OFF = 0x52C
EXE_SID2_OFF = 0x530
EXE_GAMETIME_OFF = 0x1B78
EXE_AREA_VARS = 0xACE  # CGameArea::m_variables (inline AddKey receiver)
GT = 0x40000  # planted CTimerWorld::m_gameTime

CASE = {
    'name': 'CGameAIBase::SetGlobalTimer (exe CGameSprite::SetGlobalTimer)',
    'short': 'setglobaltimer',
    'exe': 0x462910,
    'ours': ('map', '?SetGlobalTimer@CGameAIBase@@QAEFXZ'),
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
        'getvarea_orig': 0x453090,
        'getvarea_ours': ('map', '?GetVariables@CGameArea@@QAEPAVCVariableHash@@XZ'),
        'rand_orig': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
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
    u32 = lambda a: struct.unpack('<I', m.uc.mem_read(a, 4))[0]
    this, name, scope, value, inc, caller, target, flags = raw
    for off, size, v in ((4, 4, target), (8, 4, caller),
                         (0xC, 4, u32(scope)), (0x10, 4, u32(name)),
                         (0x14, 4, value), (0x18, 1, inc & 0xFF),
                         (0x19, 4, flags)):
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
        aa = layout.our_offsets(pdb, 'CAIAction')
        ab = layout.our_offsets(pdb, 'CGameAIBase')
        ci = layout.our_offsets(pdb, 'CInfGame')
        tw = layout.our_offsets(pdb, 'CTimerWorld')
        ga = layout.our_offsets(pdb, 'CGameArea')
        # the MYAREA arm reads the hash of the area inline for AddKey: exe
        # [pArea+0xACE], ours at its own layout offset (planted per side)
        assert go['m_pArea'][0] == 0x12, 'CGameObject::m_pArea drift'
        assert go['m_objectType'][0] == EXE_OT_OFF
        assert sp['m_pLocalVariables'][0] == EXE_LV_OFF, \
            'CGameSprite::m_pLocalVariables drift (BART lane)'
        assert bc['m_pObjectGame'][0] == EXE_GBC_GAME
        assert ab['m_curAction'][0] == EXE_ACTION_OFF
        assert ci['m_variables'][0] == 0x47FC, \
            'CInfGame::m_variables drift (exe inline AddKey receiver)'
        assert layout.our_offsets(pdb, 'CVariable')['m_intValue'][0] == 0x28, \
            'CVariable::m_intValue drift (the compared += write)'
        # DELIBERATE DEVIATION (CAIAction.h): ours aligns m_specificID to
        # +0xB8 / m_specificID2 to +0xBC where the exe holds +0xB6/+0xBA;
        # resolve ours' absolute offsets instead of pinning them.
        sid = EXE_ACTION_OFF + aa['m_specificID'][0]
        sid2 = EXE_ACTION_OFF + aa['m_specificID2'][0]
        assert sid != EXE_SID_OFF or True  # documented either way
        # gameTime: ours embeds CTimerWorld in CInfGame, m_gameTime at +0
        assert tw['m_gameTime'][0] == 0
        wt = ci['m_worldTime'][0] + tw['m_gameTime'][0]
        assert wt == EXE_GAMETIME_OFF, \
            'CInfGame::m_worldTime.m_gameTime drift (%#x)' % wt
        msg_off = bc['m_cMessageHandler'][0]
    else:
        sid = sid2 = None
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
    # specificID/specificID2 as DWORDS at the exe pair and (deviation) at
    # ours' aligned pair -- one plant each, both readable
    m.uc.mem_write(this + EXE_SID_OFF, struct.pack('<I', inp['specID']))
    m.uc.mem_write(this + EXE_SID2_OFF, struct.pack('<I', inp['specID2']))
    if side == 'ours':
        m.uc.mem_write(this + sid, struct.pack('<I', inp['specID']))
        m.uc.mem_write(this + sid2, struct.pack('<I', inp['specID2']))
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
    # 49 = CGameObject::TYPE_SPRITE; another type turns the LOCALS arm away
    m.uc.mem_write(this + EXE_OT_OFF, bytes([inp.get('otype', 0x31)]))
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

    m.uc.mem_write(this + 0x5C, struct.pack('<I', inp['id']))
    m.uc.mem_write(this + EXE_ACTION_OFF, struct.pack('<H', inp['actionID']))
    m.uc.mem_write(this + 0x538, struct.pack('<I', SS1))
    m.uc.mem_write(this + EXE_LV_OFF, struct.pack('<I', LVH))
    # CGameObject::m_pArea (exe +0x12): ours derefs it for the MYAREA
    # sScope char* (opch arg0 is masked, only the read must not fault);
    # point it at mapped scratch inside the this block
    # parea=0 plants a NULL m_pArea (exe 0x462d0c hands it to operator=(LPCTSTR),
    # which takes NULL as the empty string)
    m.uc.mem_write(this + 0x12, struct.pack('<I', inp.get('parea', this + 0x6000)))
    if side == 'orig':
        m.uc.mem_write(EXE_EMPTY_CELL, struct.pack('<I', LSC))
    # this (0x7300 for the 0x72B2 m_lLocalVariables plant) plus the fake
    # vtab exhausts the 0x8000 blk-pool sentinel, so the gbc/game chain
    # lives in its own RWX map outside the compared lanes
    m.uc.mem_map(0x20000000, 0xE000)
    gbc = 0x20000000
    game = 0x20004A00
    # the fake area GetArea hands back (area=1): its variable hash object
    # sits at +0xACE in the exe (read inline for AddKey), at ours' layout
    # offset for ours -- the same fake vtable as the game/locals hashes
    AREA = 0x2000A000
    area_vars = EXE_AREA_VARS if side == 'orig' else ga['m_variables'][0]
    m.uc.mem_write(AREA + area_vars, struct.pack('<I', fake))
    m.uc.mem_write(addrs['gbc_cell_' + side], struct.pack('<I', gbc))
    m.uc.mem_write(gbc + EXE_GBC_GAME, struct.pack('<I', game))
    m.uc.mem_write(gbc + msg_off, struct.pack('<I', gbc + EXE_GBC_MSGH))
    # exe miss-path AddKey is inline: receiver object AT game+0x47FC, vptr
    # read FROM it -> the cell must hold the fake vtable pointer
    m.uc.mem_write(game + 0x47FC, struct.pack('<I', fake))
    # planted CTimerWorld::m_gameTime (exe CInfGame+0x1B78, ours layout-
    # asserted to the same cell)
    m.uc.mem_write(game + EXE_GAMETIME_OFF, struct.pack('<I', GT))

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
        # val=RST: every SetGlobalTimer call site copies sName here
        # (FindKey, SetName, GetArea args).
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
    # opch_ptr=1 (MYAREA sets) compares the char* itself: exe pushes
    # [this+0x12] (m_pArea == its name at +0), ours &m_pArea->m_header.m_areaName
    m.add_stub({'name': 'CString::operator=(LPCTSTR)', 'kind': 'code',
                'addr': addrs['opch_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None if inp.get('opch_ptr') else 0],
                'action': 'init_cstr', 'val': AREA2})
    # the exe assigns the message strings via opcs (in-arm or in the
    # shared tail); ours never calls it for those (stubbed message ctor).
    # Both sides DO call it in the 307 arm (sName = the Right(len-7) temp,
    # exe 0x4629b8) with the same masked arguments -> shape only: the
    # name it stores is compared through FindKey's arg and the message.
    m.add_stub({'name': 'CString::operator=(const CString&)', 'kind': 'code',
                'addr': addrs['opcs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'inline_ok': True,
                'action': 'init_cstr', 'via': 'ecx_deref_arg0'})
    m.add_stub({'name': 'CInfGame::GetVariables', 'kind': 'code',
                'addr': addrs['getv_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': GVH}})
    m.add_stub({'name': 'CVariableHash::FindKey', 'kind': 'code',
                'addr': FINDKEY_S, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}, 'rets': [find]})
    # receiver compared: exe builds it inline (game+0x47FC / [this+0x72B2] /
    # pArea+0xACE), ours through its members -- must be the same object
    m.add_stub({'name': 'CVariableHash::AddKey', 'kind': 'code',
                'addr': ADDKEY_S, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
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
                'default': {'ret': 0},
                'rets': [AREA if inp.get('area') else 0]})
    if inp.get('areavars'):
        # MYAREA / other scopes with an area: the hash comes from the area
        m.add_stub({'name': 'CGameArea::GetVariables', 'kind': 'code',
                    'addr': addrs['getvarea_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'default': {'ret': GVH}})
    if 'rand' in inp:
        m.add_stub({'name': 'rand', 'kind': 'code',
                    'addr': addrs['rand_' + side], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['rand']}})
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
                    'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                    'arg_masks': [0] * 8, 'inline_ok': True,
                    'action': _msg_ctor})
    return m


SETS = {
    # plain SetGlobalTimer (306): hit writes pvar, miss assigns+AddKey,
    # both post the message with value = GT + 15*specificID
    'global-hit': dict(scope='GLOBAL', id=0x1234, actionID=306, specID=0x22,
                       specID2=0, pvar0=0x11, nValue=GT + 15 * 0x22, find=1,
                       newseq='hit', area=0, cmp=(0,)),
    'global-miss': dict(scope='GLOBAL', id=0x1234, actionID=306, specID=0x33,
                        specID2=0, pvar0=0, nValue=GT + 15 * 0x33, find=0,
                        newseq='miss', area=0, cmp=(0,)),
    # SetGlobalTimerOnce (308) on a running timer: GLOBAL returns with NO
    # write and NO message (pvar keeps its preseed, invisible to the
    # compared init snapshots on both sides alike)
    'global-once-hit': dict(scope='GLOBAL', id=0x1234, actionID=308,
                            specID=0x22, specID2=0, pvar0=0x11, nValue=0,
                            find=1, newseq='none', area=0, cmp=(0,)),
    'locals-hit': dict(scope='LOCALS', id=0x1234, actionID=306, specID=0x22,
                       specID2=0, pvar0=0x11, nValue=GT + 15 * 0x22, find=1,
                       newseq='hit', area=0, cmp=(5, 0)),
    'locals-miss': dict(scope='LOCALS', id=0x1234, actionID=306, specID=0x44,
                        specID2=0, pvar0=0, nValue=GT + 15 * 0x44, find=0,
                        newseq='miss', area=0, cmp=(5, 0)),
    # SetGlobalTimerOnce on a running LOCALS timer STILL posts the message
    # with the OLD value (ours' NOTE/DEVIATION comment -- proven on both
    # sides: no [pvar+0x28] write, message nValue = the preseeded 0x11)
    'locals-once-hit': dict(scope='LOCALS', id=0x1234, actionID=308,
                            specID=0x22, specID2=0, pvar0=0x11, nValue=0x11,
                            find=1, newseq='hit', area=0, cmp=(5, 0)),
    'myarea-null': dict(scope='MYAREA', id=0x1234, actionID=306, specID=0x55,
                        specID2=0, pvar0=0, nValue=0x55, find=0,
                        newseq='none', area=0, cmp=(5, 5, 0)),
    # --- MYAREA with the area found: hit writes the AREA hash's pvar, miss
    # AddKeys there (exe inline receiver [pArea+0xACE], ours m_variables)
    'myarea-hit': dict(scope='MYAREA', id=0x1234, actionID=306, specID=0x66,
                       specID2=0, pvar0=0x11, nValue=GT + 15 * 0x66, find=1,
                       newseq='hit', area=1, areavars=1, cmp=(5, 5, 0)),
    'myarea-miss': dict(scope='MYAREA', id=0x1234, actionID=306, specID=0x77,
                        specID2=0, pvar0=0, nValue=GT + 15 * 0x77, find=0,
                        newseq='miss', area=1, areavars=1, cmp=(5, 5, 0)),
    # 308 on a running MYAREA timer: no write, no message
    'myarea-once-hit': dict(scope='MYAREA', id=0x1234, actionID=308,
                            specID=0x66, specID2=0, pvar0=0x11, nValue=0,
                            find=1, newseq='none', area=1, areavars=1,
                            cmp=(5, 5, 0)),
    # an area RESREF as scope (third Compare also non-zero): same arm
    'area-default-hit': dict(scope='AR1234', id=0x1234, actionID=306,
                             specID=0x88, specID2=0, pvar0=0x11,
                             nValue=GT + 15 * 0x88, find=1, newseq='hit',
                             area=1, areavars=1, cmp=(5, 5, 5)),
    'area-default-miss': dict(scope='AR1234', id=0x1234, actionID=306,
                              specID=0x99, specID2=0, pvar0=0,
                              nValue=GT + 15 * 0x99, find=0, newseq='miss',
                              area=1, areavars=1, cmp=(5, 5, 5)),
    'area-default-once-hit': dict(scope='AR1234', id=0x1234, actionID=308,
                                  specID=0x88, specID2=0, pvar0=0x11,
                                  nValue=0, find=1, newseq='none', area=1,
                                  areavars=1, cmp=(5, 5, 5)),
    # NULL m_pArea: exe 0x462d0c pushes [this+0x12] unchecked and
    # operator=(LPCTSTR) 0x7fcd57 takes NULL as "" -> GetArea("") -> NULL ->
    # ACTION_DONE.  opch_ptr=1 compares the pointer both sides hand over.
    'myarea-noptr': dict(scope='MYAREA', id=0x1234, actionID=306, specID=0x55,
                         specID2=0, pvar0=0, nValue=0, find=0, newseq='none',
                         area=0, cmp=(5, 5, 0), parea=0, opch_ptr=1),
    'myarea-noptr-found': dict(scope='MYAREA', id=0x1234, actionID=306,
                               specID=0x55, specID2=0, pvar0=0x11,
                               nValue=GT + 15 * 0x55, find=1, newseq='hit',
                               area=1, areavars=1, cmp=(5, 5, 0), parea=0,
                               opch_ptr=1),
    # LOCALS on a non-sprite object type: neither arm runs
    'locals-not-sprite': dict(scope='LOCALS', id=0x1234, actionID=306,
                              specID=0x22, specID2=0, pvar0=0x11, nValue=0,
                              find=1, newseq='none', area=0, cmp=(5, 0),
                              otype=0x30),
    # --- 307 SetGlobalTimerRandom: rand scripted, both range folds and the
    # equal pair (no rand call); the rolled value is the timer
    'global-random-lt': dict(scope='GLOBAL', id=0x1234, actionID=307,
                             specID=2, specID2=5, pvar0=0x11,
                             nValue=GT + 15 * (7 % 4 + 2), find=1,
                             newseq='hit', area=0, cmp=(0,), rand=7),
    'global-random-gt': dict(scope='GLOBAL', id=0x1234, actionID=307,
                             specID=5, specID2=2, pvar0=0, find=0,
                             nValue=GT + 15 * (7 % 4 + 2), newseq='miss',
                             area=0, cmp=(0,), rand=7),
    'global-random-eq': dict(scope='GLOBAL', id=0x1234, actionID=307,
                             specID=3, specID2=3, pvar0=0x11, find=1,
                             nValue=GT + 15 * 3, newseq='hit', area=0,
                             cmp=(0,)),
    'myarea-random-hit': dict(scope='MYAREA', id=0x1234, actionID=307,
                              specID=1, specID2=10, pvar0=0x11, find=1,
                              nValue=GT + 15 * (1000 % 10 + 1), newseq='hit',
                              area=1, areavars=1, cmp=(5, 5, 0), rand=1000),
    'locals-random-miss': dict(scope='LOCALS', id=0x1234, actionID=307,
                               specID=10, specID2=1, pvar0=0, find=0,
                               nValue=GT + 15 * (1000 % 10 + 1),
                               newseq='miss', area=0, cmp=(5, 0), rand=1000),
    # --- m_specificID is a DWORD on both sides (high word kept) and the
    # value arithmetic is signed 32-bit (negative timer)
    'global-hit-hiword': dict(scope='GLOBAL', id=0x1234, actionID=306,
                              specID=0x10005, specID2=0, pvar0=0x11,
                              nValue=(GT + 15 * 0x10005) & 0xFFFFFFFF, find=1,
                              newseq='hit', area=0, cmp=(0,)),
    'global-hit-neg': dict(scope='GLOBAL', id=0x1234, actionID=306,
                           specID=0xFFFFFFFD, specID2=0, pvar0=0x11,
                           nValue=(GT - 45) & 0xFFFFFFFF, find=1,
                           newseq='hit', area=0, cmp=(0,)),
    'global-random-neg': dict(scope='GLOBAL', id=0x1234, actionID=307,
                              specID=0xFFFFFFFB, specID2=0xFFFFFFFE, pvar0=0x11,
                              nValue=(GT + 15 * (7 % 4 - 5)) & 0xFFFFFFFF,
                              find=1, newseq='hit', area=0, cmp=(0,), rand=7),
}
