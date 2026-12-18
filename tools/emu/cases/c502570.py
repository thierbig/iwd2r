"""0x502570 CMessageInsertResponse::Run().

    sprite = array.GetDeny(m_targetId, THREAD_ASYNCH, &out, -1);   (retry on
        SHARED/DENIED, bail without ReleaseDeny on anything but SUCCESS)
    if (sprite->GetObjectType() & TYPE_SPRITE_MASK)                 (exe: test
        al,1; ours: movzx eax, ds:0xc53631 -- byte verified 0x01, same gate)
    {
        CAIAction temp;  temp = sprite->m_curAction;               (exe: three
        11-arg ctors + five CString pieces copied out of m_curAction; ours:
        one default ctor + operator= -- all inline_ok)
        for (node = m_actions.Head(); node; node = next)
        {
            pAction->m_internalFlags |= 2;                          (this+0xD2)
            if (game->m_cAIIdList.Find(pAction->GetActionID()))     (list at
                game+0x1A48 BOTH sides; stubbed, ret scripted)
            {
                sprite->SetCurrAction(pAction);   (vtable +0x90)
                sprite->ExecuteAction();          (vtable +0x84)
                m_actions.RemoveAt(node);         (exe: real CPtrList::RemoveAt
                0x7fb3e3 -> FreeNode 0x7fbe35 (+ teardown 0x7fb278 when the
                count hits 0, FreeDataChain null-safe); ours: inline unlink +
                sized delete -- allocator shape, deletes inline_ok)
                delete pAction;  pAction->~CAIAction();   (dtor+delete
                inline_ok: exe 1 delete vs ours 2 -- node+pAction)
            }
            sprite->SetCurrAction(&temp);         (vtable +0x90, STACK* arg)
        }
        if (m_actions.m_nCount > 0)
            sprite->InsertResponse(m_response, m_checkCurrentResponse,
                                   m_clearActions);               (0x45c300 /
        0x4d6ab0, this=sprite)
    }
    array.ReleaseDeny(m_targetId, THREAD_ASYNCH, -1);             (skipped when
        GetDeny never returned SUCCESS)

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for real
(chitin global ds:0xec71c4 <- chitin block, [chitin+m_pObjectGame] <- game
block; exe inlines both, offsets identical 0x1c54).  GetDeny/ReleaseDeny are
stubbed with the array `this` masked to 0: ours embeds m_cObjectArray at
CInfGame+0x36f8, exe at +0x372c, so the raw array addresses can never match
(arg_masks[0] documented as `this` for thiscall); the retry set's two-call
SHARED->SUCCESS sequence is exactly what the lane pins.

The full-hit set drives the exe's count 1->0 teardown, which zeroes head,
tail, count, free-list head and the Plex pointer -- landing every CList
field at the same bytes as ours' immediate-delete unlink (ours' dead
m_pNodeFree/m_pBlocks seeds are 0 and stay 0).  That keeps the kept
divergence (MFC Plex free-list vs plain delete) inside EQUAL(state): the
write SEQUENCES differ, the replayed final state does not.

VOID return both sides -- no 'returns' key.
"""

import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54     # exe [chitin+0x1c54] = CInfGame*

CASE = {
    'name': 'CMessageInsertResponse::Run',
    'short': 'InsertResponse::Run',
    'exe': 0x502570,
    'ours': 'CMessageInsertResponse::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageInsertResponse',
    'this_size': 0x40,
    'returns': 'void',
    'members': ('m_targetId', 'm_response', 'm_checkCurrentResponse',
                'm_clearActions', 'm_bInstantActions'),
    'field_mapped': False,   # message offsets already identical exe<->ours
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGame'
                               'Object@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'insert_orig': 0x45C300,
              'insert_ours': ('map',
                              '?InsertResponse@CGameAIBase@@QAEXAAVCAIRespons'
                              'e@@HH@Z'),
              'find_orig': 0x40AA00,
              'find_ours': ('map', '?Find@CAIIdList@@QBEPAVCAIId@@H@Z'),
              'objtype_orig': 0x5028DB,   # exe real GetObjectType VA not in
              'objtype_ours': ('map',     # the docs; nop pad after Run's ret,
                              '?GetObjectType@CGameObject@@UAEEXZ'),  # never
              'execact_orig': 0x5028DD,   # reached; stub names carry the
              'execact_ours': ('map',     # semantics, slots are planted
                              '?ExecuteAction@CGameSprite@@UAEFXZ'),
              'setcurr_orig': 0x5028DF,
              'setcurr_ours': ('map',
                               '?SetCurrAction@CGameSprite@@UAEXABVCAIAction'
                               '@@@Z'),
              'dtor_orig': 0x403B40,
              'dtor_ours': ('map', '??1CAIAction@@QAE@XZ'),
              'delete_orig': 0x7FC984,
              'delete_ours': ('map', '??3@YAXPAXI@Z'),
              # temp dance: exe 3x 11-arg CAIAction ctor + copies + 5 CString
              # dtors, ours 1 ctor + operator= -- codegen shape, inline_ok.
              'tctor_orig': 0x40AE80,
              'tctor_ours': ('map', '??0CAIAction@@QAE@XZ'),
              'tassign_orig': 0x40B6E0,
              'tassign_ours': ('map', '??4CAIAction@@QAEAAV0@ABV0@@Z'),
              'tcstr1_orig': 0x7FCD57,
              'tcstr1_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'tcstr2_orig': 0x7FCD07,
              'tcstr2_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
              'tdtor_orig': 0x7FCC1A,
              'tdtor_ours': ('map', '??1CString@@QAE@XZ'),
              # ours only: /GS cookie call in the epilogue (exe has none)
              'cookie_ours': ('map', '@__security_check_cookie@4')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x40)
    sprite = blk_alloc(0x55C)             # m_curAction at +0x476, 0xD6 bytes
    vtbl = blk_alloc(0x94)                # slots +4/+0x84/+0x90
    action = blk_alloc(0xD6)              # m_wID @0, m_internalFlags @0xD2
    node = blk_alloc(0xC)                 # {next, prev, pAction}
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)              # m_cAIIdList +0x1A48, arrays +0x36F8
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40, [])

    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(vtbl + 0x84, struct.pack('<I', addrs['execact_' + side]))
    m.uc.mem_write(vtbl + 0x90, struct.pack('<I', addrs['setcurr_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(sprite + 0x476, b'\x00' * 0xD6)   # m_curAction bytes
    m.uc.mem_write(action + 0, struct.pack('<h', inp['actionId']))
    if inp['link']:
        m.uc.mem_write(node + 8, struct.pack('<I', action))
        m.uc.mem_write(this + 0x18, struct.pack('<I', node))   # head
        m.uc.mem_write(this + 0x1C, struct.pack('<I', node))   # tail
    m.uc.mem_write(this + 0x20, struct.pack('<i', inp['count']))
    m.uc.mem_write(this + 0x4, struct.pack('<i', inp['targetId']))
    m.uc.mem_write(this + 0xC, b'\x00' * 8)                # m_response
    m.uc.mem_write(this + 0x30, struct.pack('<i', inp['check']))
    m.uc.mem_write(this + 0x34, struct.pack('<i', inp['clear']))
    m.uc.mem_write(this + 0x38, struct.pack('<i', inp['instant']))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, None, None],   # array this: ours
                # embeds m_cObjectArray at +0x36f8, exe at +0x372c -- raw
                # addresses differ by layout, semantics identical.  Slots:
                # (array this, idx, BYTE flag, CGameObject** out, UINT);
                # the flag byte is compared at the byte -- ours' codegen
                # does `mov 0xc53a8f,%cl` into an ECX that still holds the
                # GetObjectArray return, then pushes ecx (692152).
                'default': {'writes': [(2, [sprite])],
                            # stack_args slot 2 = &out (this is ECX, not a
                            # stack slot; stack slots are idx/flag/&out/flags)
                            'rets': list(inp['denyRets'])}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CAIIdList::Find', 'kind': 'code',
                'addr': addrs['find_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': action if inp['findHit'] else 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['objtype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['typeRet']}})
    m.add_stub({'name': 'CGameSprite::ExecuteAction', 'kind': 'code',
                'addr': addrs['execact_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::SetCurrAction', 'kind': 'code',
                'addr': addrs['setcurr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameAIBase::InsertResponse', 'kind': 'code',
                'addr': addrs['insert_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    # kept divergences -- allocator + codegen shape, symmetric inline_ok:
    m.add_stub({'name': 'CAIAction::~CAIAction', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['delete_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'action': 'free',
                'inline_ok': True})       # exe 1 delete, ours 2 (node too)
    if side == 'orig':
        # exe ctor 0x40AE80 is thiscall ret 0x2c -- ELEVEN stack args
        # (pushes 502618-502623, 44 bytes); the stub must pop all of it
        # or esp drifts 8 bytes per ctor call and Run's later
        # esp-relative locals ([esp+0x10] at 5026d1) read garbage.
        m.add_stub({'name': 'CAIAction::CAIAction', 'kind': 'code',
                    'addr': addrs['tctor_' + side], 'conv': 'thiscall',
                    'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                    'inline_ok': True})   # exe 3x 11-arg, ours 1x 0-arg
    else:
        m.add_stub({'name': 'CAIAction::CAIAction', 'kind': 'code',
                    'addr': addrs['tctor_' + side], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})   # ??0CAIAction@@QAE@XZ: no args
    m.add_stub({'name': 'CAIAction temp copy', 'kind': 'code',
                'addr': addrs['tassign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'inline_ok': True})       # exe 3x copies, ours 1 operator=
    m.add_stub({'name': 'CString::CString(char*)', 'kind': 'code',
                'addr': addrs['tcstr1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                'addr': addrs['tcstr2_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['tdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                'inline_ok': True})       # exe 5 dtors, ours 1
    if side == 'ours':
        m.add_stub({'name': '__security_check_cookie', 'kind': 'code',
                    'addr': addrs['cookie_ours'], 'conv': 'cdecl',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    # full hit: flags |= 2, SetCurrAction(pAction) + ExecuteAction + unlink
    # (exe teardown zeroes the list, count 1->0), SetCurrAction(&temp),
    # NO InsertResponse, ReleaseDeny
    'set1-full-hit': dict(targetId=0x1234, actionId=-196, instant=1,
                          link=True, count=1, check=7, clear=3,
                          denyRets=[0], typeRet=1, findHit=True),
    # Find miss: node kept, count stays 1 -> InsertResponse runs
    'set2-find-miss': dict(targetId=0x1234, actionId=-196, instant=1,
                           link=True, count=1, check=7, clear=3,
                           denyRets=[0], typeRet=1, findHit=False),
    # not an instant action: loop skipped, InsertResponse still runs
    'set3-not-instant': dict(targetId=0x1234, actionId=-196, instant=0,
                             link=True, count=1, check=7, clear=3,
                             denyRets=[0], typeRet=1, findHit=True),
    # empty list: no loop, count<=0 -> no InsertResponse, ReleaseDeny only
    'set4-empty-list': dict(targetId=-1, actionId=-196, instant=1,
                            link=False, count=0, check=7, clear=3,
                            denyRets=[0], typeRet=1, findHit=False),
    # count underflow: node present but count 0 -> loop runs (miss), count
    # goes -1, InsertResponse skipped
    'set5-count-underflow': dict(targetId=0x1234, actionId=-196, instant=1,
                                 link=True, count=0, check=7, clear=3,
                                 denyRets=[0], typeRet=1, findHit=False),
    # GetDeny SHARED then SUCCESS: two calls in the lane, then miss path
    'set6-deny-retry': dict(targetId=0x1234, actionId=-196, instant=1,
                            link=True, count=1, check=7, clear=3,
                            denyRets=[4, 0], typeRet=1, findHit=False),
    # GetDeny fails (not SUCCESS/SHARED/DENIED): bare exit, no ReleaseDeny
    'set7-deny-fail': dict(targetId=0x1234, actionId=-196, instant=1,
                           link=True, count=1, check=7, clear=3,
                           denyRets=[9], typeRet=1, findHit=False),
    # object type gate fails: no list walk, ReleaseDeny only
    'set8-type-fail': dict(targetId=0x1234, actionId=-196, instant=1,
                           link=True, count=1, check=7, clear=3,
                           denyRets=[0], typeRet=0, findHit=True),
}
