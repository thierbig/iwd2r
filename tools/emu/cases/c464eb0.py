"""emu case 0x464EB0 CGameAIBase::GiveItemCreate -- exe 0x464EB0 vs ours
?GiveItemCreate@CGameAIBase@@QAEFPAVCGameObject@@@Z
(src/CGameAIBase.cpp CGameAIBase::GiveItemCreate).

Semantics (exe fully disassembled, ours is the port):
  pTarget == NULL -> ACTION_ERROR (-2).
  CResRef R1 from m_curAction.GetString1() (CAIAction m_string1 at
    CGameAIBase+0x538 exe-side); chitin->cDimm.m_cKeyTable.FindKey
    (this chitin+0x78E, args (&R1, 1005, TRUE)) == NULL -> dtor S1,
    ACTION_ERROR.
  pItem = new CItem(R1, (WORD)m_specificID @+0x52C, (WORD)m_specificID2
    @+0x530, (WORD)m_specificID3 @+0x534, 0, 0)   [CItem 0xEE bytes;
    the ctor is stubbed on both sides -- see stubbing shape].
  target type 0x31 (TYPE_SPRITE): pGame = [chitin+0x1C54] (GetObjectGame
    inlined exe / real call ours); GetCharacterPortraitNum(target id
    [target+0x5C]) is a stub on both sides (-1 skips FeedBack, any
    other value reaches FeedBack); new CMessageAddItem(*pItem, this id,
    target id) -- exe INLINES the ctor body (0x4E7840 CItem copy +
    0x4E8350 + word/dword copies), ours CALLS its compiled ctor; both
    run real, unhooked; CMessageHandler::AddMessage(chitin+0x4980,
    pMsg, FALSE) stubbed; CInfGame::AddDisposableItem(pItem) stubbed;
    ACTION_DONE (-1).
  target type 0x11 (TYPE_CONTAINER): CGameContainer::
    PlaceItemInBlankSlot(pItem, TRUE, 0x7FFF) stubbed; ACTION_DONE.
  any other type: NO free -- both implementations leak pItem and return
    ACTION_ERROR (ours carries the NOTE in src).

Stubbing shape (c511f40 stub-by-map orchestration):
  - FindKey/AddMessage/AddDisposableItem/PlaceItemInBlankSlot/operator
    new stubbed per side; FindKey's `this` and CResRef& stack-temp
    pointers masked (arg_masks [0,0,None,None]); the 1005 / TRUE args
    compare for real.
  - operator new rets a per-set sequence: [item] then [msg] on the
    sprite arm (machine.py 'rets' lockstep list); the 0xEE/0xFA size
    args are compared unmasked (both sides must agree on sizeof).
  - GetString1 is stubbed on both sides at the by-value-CString ABI:
    'writes' fills the member's m_pchData pointer into the sret slot,
    and 'ret' 'arg0' hands back the sret slot ADDRESS itself -- the
    exe caller (00464ef2 `push eax` right after `call 0x41e1b0`) feeds
    EAX onward as the CString& to CResRef(const CString&) instead of
    re-reading the pushed slot (VC6 sret precedent, machine.py ret
    'arg0').  The exe thunk 0x41E1B0 short-circuits the real body's
    COW copy ctor; ours short-circuits compat/mfc_string.h's inline
    deep copy (which mallocs -- not runnable on the block lane).
    sret/this are masked; the CResRef(const CString&) after each call
    runs REAL on both sides (exe 0x78A970 -> 0x78ACC0 inline dword
    moves; ours 0x6ED4F0 -> 0x6ED5D0 -> CRT memcpy through import
    thunk 0xBC4115, mirrored by ours-only iat stubs 'copy'/'fill',
    c435040 precedent): the min(len,8) copy + uppercase + zero-pad
    all read the planted fixture bytes.  The CString temp dtor is
    inline_ok-stubbed no-op on both sides (fixture machinery; ours
    may also release inline, so the fixture CStringData header plants
    nRefs = -1 -- locked -- and no real release path can free the
    block lane).
  - the CItem ctor is stubbed on both sides: the exe body 0x4E7E90
    sets up SEH, reads statics and inits STL-ish members over the
    zeroed 0xEE fixture (it faulted at 0x4A376B on every find-hit
    set before the type dispatch), and ours' body carries the same
    member-plan complexity.  The case compares the call itself: the
    by-value CResRef (2 stack dwords) is masked, the three use
    counts + wear/flags zeros compare, `ret` 'ecx' = item.
  - GetCharacterPortraitNum is stubbed ret 0xFFFF (-1) on both sides:
    the fake zeroed CInfGame cannot host the real portrait-table walk
    (the exe faulted inside it).  In four sets -1 is the skip arm.  The
    set 'sprite-feedback' draws 0x2A instead: then FeedBack is reached
    (0x46500E) and its call is compared strictly: id 3 (the exe's word
    [0x8518C2], ours' CInfGame::FEEDBACK_ITEMGAINED), value 0, TRUE.
    FeedBack itself is a stub: its body (0x5C2630) is not run.
  - the CResRef handed to FindKey and to the CItem ctor is compared
    by content (arg_dwords on FindKey's pointer, unmasked by-value
    dwords on the ctor) since task 260; before, both were masked to 0,
    so a lookup of the wrong string could not have shown.
  Read again (task 260), 0x464EB0 .. 0x4650FE against ours (line for
  line: the NULL test 0x464EDA, FindKey 0x464F18 with 1005 / TRUE and
  the NULL -> ERROR test 0x464F38, operator new(0xEE) 0x464F43, the
  CItem ctor arguments 0x464F8D..0x464F99, the type tests 0x464FD2 /
  0x4650CB, the inlined CMessageAddItem ctor 0x465038..0x465091,
  AddMessage(NULL... FALSE) 0x465095..0x4650AC, AddDisposableItem
  0x4650BE, PlaceItemInBlankSlot(item, TRUE, 0x7FFF) 0x4650CF..0x4650D9,
  the three returns 0x8485CA / 0x8485C4): no difference.
  Not reached: the two failed-new arms.  A NULL item makes the exe
  jump to 0x464FB5, which zeroes the target register and dies on
  [ebp+4] at 0x464FCF (a null read; ours' new never returns NULL).  A
  NULL message (0x465093) is handed to AddMessage as a null pointer;
  ours' new never returns NULL either.
  'vptr_norm' normalizes the message vtable the exe inline
    CMessageAddItem ctor writes (0x847B40/0x848BE8) against ours'
    own-image vptr.
  - exe ACTION statics 0x8485C4 (ffff) / 0x8485CA (fffe) planted for
    determinism; ours folds the same immediates.
  - undriven: the operator-new fail arms (see above) and the CItem
    member-plan internals (both stubbed; the observable contract --
    sizes, ctor args, downstream item/message handoffs -- compares).

Expected verdict: all sets EQUAL.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::GiveItemCreate',
    'short': 'CGameAIBase::GiveItemCreate',
    'exe': 0x464EB0,
    'ours': ('map', '?GiveItemCreate@CGameAIBase@@QAEFPAVCGameObject@@@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x540,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'alloc_orig': 0x7FC95B,
        'alloc_ours': ('map', '??2@YAPAXI@Z'),
        'findkey_orig': 0x78B410,
        'findkey_ours': ('map',
                         '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry'
                         '@@ABVCResRef@@HH@Z'),
        'addmsg_orig': 0x4F7500,
        'addmsg_ours': ('map',
                        '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        'adddisp_orig': 0x5BF4B0,
        'adddisp_ours': ('map',
                         '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z'),
        'place_orig': 0x480760,
        'place_ours': ('map',
                       '?PlaceItemInBlankSlot@CGameContainer@@QAEEPAVCItem@'
                       '@EF@Z'),
        'getstr_orig': 0x41E1B0,      # exe ILT thunk -> CGameAIBase::GetString1
        'getstr_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'itemctor_orig': 0x4E7E90,
        'itemctor_ours': ('map', '??0CItem@@QAE@VCResRef@@GGGHI@Z'),
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map',
                          '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'feedback_orig': 0x5C2630,
        'feedback_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'strdtor_orig': 0x7FCC1A,
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
    'returns': 'u16',
    'vptr_norm': True,
}

# exe-side offsets
EXE_CURACTION = 0x476          # CGameAIBase m_curAction
EXE_SPECIFIC_ID = 0x52C        # CAIAction m_specificID (BYTE)
EXE_SPECIFIC_ID2 = 0x530       # m_specificID2
EXE_SPECIFIC_ID3 = 0x534       # m_specificID3
EXE_STRING1 = 0x538            # m_curAction.m_string1 (0x476 + 0xC2)
EXE_OBJECT_TYPE = 0x4          # CGameObject m_objectType
EXE_ID = 0x5C                  # CGameObject m_id
EXE_CHITIN_GAME = 0x1C54       # CBaldurChitin m_pObjectGame

SETS = {
    # FindKey hit, sprite target: item + message + AddMessage +
    # AddDisposableItem -> ACTION_DONE
    'sprite-done': {'ttype': 0x31, 'find': 1, 'res': 'BOW01',
                    'sid': 0x13, 'sid2': 11, 'sid3': 7,
                    'tid': 0x2222, 'myid': 0x1111},
    # FindKey hit, container target: item + PlaceItemInBlankSlot -> DONE
    'container-done': {'ttype': 0x11, 'find': 1, 'res': 'AROW01',
                       'sid': 0x2A, 'sid2': 1, 'sid3': 0xFF,
                       'tid': 0x3333, 'myid': 0x1111},
    # FindKey hit, other type: both sides leak the item -> ACTION_ERROR
    'other-leak': {'ttype': 0x2E, 'find': 1, 'res': 'POTN01',
                   'sid': 0x01, 'sid2': 0, 'sid3': 0,
                   'tid': 0x4444, 'myid': 0x1111},
    # FindKey NULL: dtor then ACTION_ERROR, no item
    'find-miss': {'ttype': 0x31, 'find': 0, 'res': 'MISC07',
                  'sid': 0x64, 'sid2': 2, 'sid3': 3,
                  'tid': 0x5555, 'myid': 0x1111},
    # NULL target: immediate ACTION_ERROR, no calls at all
    'null-target': {'ttype': 0x00, 'find': 1, 'res': 'XXXX99',
                    'sid': 0, 'sid2': 0, 'sid3': 0,
                    'tid': 0, 'myid': 0, 'tgt': 0},
    # FindKey hit, sprite target with a known portrait (portrait != -1):
    # the FeedBack arm (0x46500E, word [0x8518C2] = 3, 0, TRUE), then the
    # message as in sprite-done.  Added by reading (task 260): the old
    # sets only ever drew -1 from the portrait stub.
    'sprite-feedback': {'ttype': 0x31, 'find': 1, 'res': 'bow01xyz',
                        'sid': 0x13, 'sid2': 11, 'sid3': 7,
                        'tid': 0x2222, 'myid': 0x1111, 'portrait': 0x2A},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        no = lambda path: layout.nested_offset(pdb, 'CGameAIBase', path)
        off_sid = no(('m_curAction', 'm_specificID'))
        off_sid2 = no(('m_curAction', 'm_specificID2'))
        off_sid3 = no(('m_curAction', 'm_specificID3'))
        off_string1 = no(('m_curAction', 'm_string1'))
        obj = layout.our_offsets(pdb, 'CGameObject')
        off_objtype = obj['m_objectType'][0]
        off_id = obj['m_id'][0]
        off_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        # exe constants are already absolute from `this`
        # (m_curAction.m_string1 = 0x476 + 0xC2 = 0x538).
        off_sid, off_sid2, off_sid3 = EXE_SPECIFIC_ID, EXE_SPECIFIC_ID2, EXE_SPECIFIC_ID3
        off_string1, off_objtype = EXE_STRING1, EXE_OBJECT_TYPE
        off_id, off_game = EXE_ID, EXE_CHITIN_GAME

    BLK_PTR[0] = BLK_LO
    # reserved in this order so both sides' bump runs line up: this,
    # target, item, message, FindKey entry, string data, chitin, game.
    this_addr = blk_alloc(0x540)
    target = blk_alloc(0x100)
    item = blk_alloc(0x110)
    msg = blk_alloc(0x110)
    entry = blk_alloc(0x40)
    sdata = blk_alloc(0x20)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4000)
    tgtblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this_addr, 0x540,
                [('pTarget', tgtblk, 4, 'val')])
    m.set_arg('pTarget', 0, struct.pack('<I', inp.get('tgt', target)))

    res = inp['res'].encode() + b'\0'
    # CStringData header nRefs = -1 (locked): both sides' release paths
    # must never free this block-lane fixture.
    m.uc.mem_write(sdata, struct.pack('<iii', -1, len(res) - 1, 15) + res)
    m.uc.mem_write(this_addr + off_string1,
                   struct.pack('<I', sdata + 12))
    m.uc.mem_write(this_addr + off_sid, bytes([inp['sid']]))
    m.uc.mem_write(this_addr + off_sid2, struct.pack('<I', inp['sid2']))
    m.uc.mem_write(this_addr + off_sid3, struct.pack('<I', inp['sid3']))
    m.uc.mem_write(this_addr + off_id, struct.pack('<I', inp['myid']))
    m.uc.mem_write(target + off_objtype, bytes([inp['ttype']]))
    m.uc.mem_write(target + off_id, struct.pack('<I', inp['tid']))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(0x8485C4, struct.pack('<H', 0xFFFF))
        m.uc.mem_write(0x8485CA, struct.pack('<H', 0xFFFE))
    # Symmetric re-snapshot AFTER planting.
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    m.add_stub({'name': 'CDimmKeyTable::FindKey', 'kind': 'code',
                'addr': addrs['findkey_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, None, None],
                # the CResRef the call looks up: its two dwords (task 260;
                # they were masked to 0 before, so the name was not compared)
                'arg_dwords': {1: [0, 4]},
                'default': {'ret': entry if inp['find'] else 0}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['alloc_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'rets': [item] + ([msg] if inp['ttype'] == 0x31 else [])})
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::AddDisposableItem', 'kind': 'code',
                'addr': addrs['adddisp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameContainer::PlaceItemInBlankSlot',
                'kind': 'code', 'addr': addrs['place_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['getstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'writes': [(0, [sdata + 12])]},
                # exe caller does `push eax` right after the call and feeds
                # EAX to CResRef(const CString&) as the temp's ADDRESS, so
                # the stub must hand back the sret slot itself (VC6 sret
                # ret-'arg0' precedent), not the m_pchData value.
                'ret': 'arg0'})
    m.add_stub({'name': 'CItem::CItem(CResRef, WORD, WORD, WORD, int, DWORD)',
                'kind': 'code', 'addr': addrs['itemctor_' + side],
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                # the by-value CResRef (slots 1, 2) is compared since task
                # 260: it was masked to 0 before.
                'arg_masks': [0, None, None, None, None, None, None, None],
                'ret': 'ecx'})
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['portrait_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp.get('portrait', 0xFFFF)}})
    if inp.get('portrait', 0xFFFF) != 0xFFFF:
        # FeedBack(SHORT id, LONG value, BOOLEAN force): the exe pushes the
        # id zero-extended (xor eax,eax; mov ax,[0x8518C2] 0x465001) and
        # TRUE as 1; a SHORT / BOOLEAN parameter is compared at its width.
        m.add_stub({'name': 'CInfGame::FeedBack', 'kind': 'code',
                    'addr': addrs['feedback_' + side], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12,
                    'arg_masks': [0, 0xFFFF, None, 0xFF],
                    'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['strdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    if side == 'ours':
        # ours' CResRef(CString const&) ctor delegates to operator=, which
        # calls CRT memcpy through an import thunk (0xbc4115 -> jmp [slot]);
        # machine.py maps the PE without resolving imports, so an un-stubbed
        # jmp [slot] lands on the slot's raw file RVA and executes data
        # (fault at 0xc35f09).  The exe does the resref copy INLINE
        # (0x78acc0 dword moves), so this is mechanism divergence:
        # inline_ok keeps it out of the call streams, 'copy'/'fill'
        # reproduce the real bytes (c435040 precedent).
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m
