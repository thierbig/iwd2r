"""0x5053A0 CMessageSetActive::Run() -- void, no args.

    do {
        rc = GetDeny(m_targetId, THREAD_ASYNCH, &pObject, INFINITE);
    } while (rc == SHARED || rc == DENIED);
    if (rc == SUCCESS) {
        if (pObject->GetObjectType() == TYPE_SPRITE)
            ((CGameSprite*)pObject)->m_activeAI = m_active;
        else if (pObject->GetObjectType() == TYPE_STATIC) { flags |= / &=~ 1 }
        else if (pObject->GetObjectType() == TYPE_SOUND)
            ((CGameSound*)pObject)->SetActive(m_active);
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
    }

exe decoded: GetDeny (0x599C70, receiver game+0x372C) retry loop rewinds
to 0x5053A4 while rc equals [0x851870] or [0x851871]; rc == [0x85186C]
(SUCCESS) at 0x5053EC gates BOTH the dispatch and the ReleaseDeny
(0x505467, 0x59A010) -- jne 0x50548C skips both (ours matches: the
ReleaseDeny call is inside the if).  Dispatch is the virtual
pObject->GetObjectType() (call [eax+4], vtable slot 1):
  0x31 SPRITE -> mov [eax+0x50AA],[esi+0xC]  (dword m_active store)
  0x30 STATIC -> word-test m_active; or dword [eax+0xA2],1 / and ~1
  0x10 SOUND  -> call CGameSound::SetActive (0x4C9610) with [esi+0xC]
unknown type -> no store, ReleaseDeny still runs.  ReleaseDeny args are
(m_targetId [esi+4], THREAD_ASYNCH byte [0x851873], INFINITE=-1).

exe statics read from the image (0x85186C=0, 0x851870=4, 0x851871=5,
0x851873=0) match ours' CGameObjectArray constants (SUCCESS=0 SHARED=4
DENIED=5 THREAD_ASYNCH=0), so the scripted rc values are
side-independent.

Fixture mechanics:
* pObject lives in a preseed_heap block (tracked heap): the per-side
  vtable POINTER planted at [pObject+0] at build time is an INPUT
  (final_state replays only the runtime write log over the init
  snapshot -- build-time writes are never compared), while the RUNTIME
  dispatch stores ([pObject+0x50AA], [pObject+0xA2]) ARE compared.
  The initial [pObject+0xA2] flag word is a planted input for the
  read-modify-write sets.
* The vtable itself is an untracked blk (per-side content): [vtbl+4] =
  the GetObjectType stub addr -- exe side a pocket address just past
  the function's final ret (0x50548F; nothing jumps or falls through
  there), ours side the real out-of-line body (c431140 pocket
  pattern).
* GetDeny materializes the object pointer through its out-param with
  rets_writes slot 2 (machine.py writes THROUGH the stack slot:
  *&pObject = pObject), so both sides read the same pObject from their
  own stack local; the out-write itself lands in each side's stack
  frame and is not compared (Task 165).
* exe inlines GetObjectGame (mov eax,[0x8CF6DC]) and GetObjectArray
  (lea ecx,[eax+0x372C]); ours calls both out of line -> ours-only
  inline_ok stubs returning the same chain ends; ours'
  CInfGame::m_cObjectArray is asserted == 0x372C.
* Bart-lane offsets (CGameSprite::m_activeAI, exe 0x50AA;
  CGameStatic::m_header.m_dwFlags, exe 0xA2) are asserted against ours'
  live layout, never hardcoded: the dispatch stores land at those
  offsets inside the tracked block, so a layout divergence would show
  as a heap DIFF.
* NOT COMPARED: the deny out-param write (stack), CGameSound::SetActive
  internals (stubbed pair -- call arg is compared), the vtable pointer
  value itself (per-side input).

CMessageSetActive: m_targetId @+4 and m_sourceId @+8 from the CMessage
base, m_active @+0xC, this_size 0x10.  INFINITE = 0xFFFFFFFF
(compat/win_types.h) = the exe's push -1.  The compared per-set
payloads: the rc script (retry loop), the GetObjectType return (which
dispatch arm), the m_active dword (sprite store / static flag RMW /
sound arg), and the ReleaseDeny call count (the SUCCESS gate).

Sets: sprite store, static flag set (0xF0 -> 0xF1) and clear
(0xF1 -> 0xF0), sound (m_active -1 -> arg 0xFFFFFFFF), unknown type
(no store, ReleaseDeny still 1x), SHARED->SUCCESS retry (GetDeny 2x),
and rc!=SUCCESS (GetDeny 1x, ReleaseDeny 0x -- pins the gate).
"""

import struct
from pathlib import Path

# exe side: frozen-binary offsets (ours build() asserts the live ones).
CHITIN_GAME_EXE = 0x1C54   # CBaldurChitin::m_pObjectGame
GAME_ARRAY_EXE = 0x372C    # CInfGame::m_cObjectArray (embedded)
SPRITE_ACTIVEAI_EXE = 0x50AA   # CGameSprite::m_activeAI (Bart lane)
STATIC_FLAGS_EXE = 0xA2        # CGameStatic::m_header.m_dwFlags
TYPE_SPRITE_EXE = 0x31
TYPE_STATIC_EXE = 0x30
TYPE_SOUND_EXE = 0x10
RC_SUCCESS_EXE = 0     # image byte at 0x85186C
RC_SHARED_EXE = 4      # image byte at 0x851870
RC_DENIED_EXE = 5      # image byte at 0x851871
THREAD_ASYNCH_EXE = 0  # image byte at 0x851873

CASE = {
    'name': 'CMessageSetActive::Run',
    'short': 'MsgSetActive::Run',
    'exe': 0x5053A0,
    'ours': ('map', '?Run@CMessageSetActive@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageSetActive',
    'this_size': 0x10,        # 0xC CMessage head + BOOL m_active
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'deny_orig': 0x599C70,
              'deny_ours': ('map', '?GetDeny@CGameObjectArray@@'
                                  'QAEEHEPAPAVCGameObject@@I@Z'),
              'rdeny_orig': 0x59A010,
              'rdeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@'
                                    'QAEEHEI@Z'),
              'got_orig': 0x50548F,   # pocket past the final ret
              'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
              'snd_orig': 0x4C9610,
              'snd_ours': ('map', '?SetActive@CGameSound@@QAEXH@Z'),
              'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@'
                                      'QAEPAVCInfGame@@XZ'),
              'getarr_ours': ('map', '?GetObjectArray@CInfGame@@'
                                     'QAEPAVCGameObjectArray@@XZ')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        base = layout.our_offsets(pdb, 'CMessage')
        msg = layout.our_offsets(pdb, 'CMessageSetActive')
        inf = layout.our_offsets(pdb, 'CInfGame')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        sta = layout.our_offsets(pdb, 'CGameStatic')
        assert base['m_targetId'][0] == 4, 'm_targetId moved'
        assert base['m_sourceId'][0] == 8, 'm_sourceId moved'
        assert msg['m_active'][0] == 0xC, 'm_active moved'
        assert inf['m_cObjectArray'][0] == GAME_ARRAY_EXE, \
            'm_cObjectArray moved'
        assert spr['m_activeAI'][0] == SPRITE_ACTIVEAI_EXE, \
            'm_activeAI moved'
        assert sta['m_header'][0] + \
            layout.our_offsets(pdb, 'CAreaFileStaticObject') \
            ['m_dwFlags'][0] == STATIC_FLAGS_EXE, 'm_header.m_dwFlags moved'
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4500)
    vtbl = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    # pObject: tracked heap block; [pc+0] vtable pointer is a per-side
    # build-time INPUT (not compared), runtime stores ARE compared.
    pc = m.preseed_heap(0x5100, b'', 0)
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['got_' + side]))
    m.uc.mem_write(pc + 0, struct.pack('<I', vtbl))
    if inp['flags0'] is not None:
        m.uc.mem_write(pc + STATIC_FLAGS_EXE,
                       struct.pack('<I', inp['flags0']))
    m.uc.mem_write(this + 0, struct.pack('<I', 0))     # keep this snapshot 0
    m.uc.mem_write(this + 4, struct.pack('<I', inp['id']))      # m_targetId
    m.uc.mem_write(this + 8, struct.pack('<I', 0))     # m_sourceId
    m.uc.mem_write(this + 0xC, struct.pack('<I', inp['act'] & 0xFFFFFFFF))
    m.uc.mem_write(chitin + CHITIN_GAME_EXE, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    # deny script: rc per call (tuple = retry), object via out-param
    rcs = list(inp['rc']) if isinstance(inp['rc'], tuple) else [inp['rc']]
    if side == 'ours':
        # exe inlines both accessors; ours calls them out of line.
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                    'kind': 'code', 'addr': addrs['getgame_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray',
                    'kind': 'code', 'addr': addrs['getarr_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY_EXE}})
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['deny_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0xFF, None, None],
                'rets': rcs, 'default': {'ret': rcs[-1]},
                'rets_writes': [[(2, [pc])] for _ in rcs]})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                # every call returns the SAME object's type: the exe's
                # else-if chain issues one virtual call per arm test, and
                # a rets list would exhaust to 0 after the first call
                # (making set2/set3 skip the static arm on both sides --
                # equal-by-accident).  'default' applies to every call.
                'default': {'ret': inp['got']}})
    m.add_stub({'name': 'CGameSound::SetActive', 'kind': 'code',
                'addr': addrs['snd_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rdeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'set1-sprite':     dict(id=0x11, act=0x2A, got=TYPE_SPRITE_EXE,
                            rc=RC_SUCCESS_EXE, flags0=None),
    'set2-static-on':  dict(id=0x12, act=1, got=TYPE_STATIC_EXE,
                            rc=RC_SUCCESS_EXE, flags0=0xF0),
    'set3-static-off': dict(id=0x13, act=0, got=TYPE_STATIC_EXE,
                            rc=RC_SUCCESS_EXE, flags0=0xF1),
    'set4-sound':      dict(id=0x14, act=-1, got=TYPE_SOUND_EXE,
                            rc=RC_SUCCESS_EXE, flags0=None),
    'set5-unknown':    dict(id=0x15, act=0x7F, got=0x99,
                            rc=RC_SUCCESS_EXE, flags0=None),
    'set6-retry':      dict(id=0x16, act=1, got=TYPE_SPRITE_EXE,
                            rc=(RC_SHARED_EXE, RC_SUCCESS_EXE), flags0=None),
    'set7-notsuccess': dict(id=0x17, act=1, got=TYPE_SPRITE_EXE,
                            rc=0x7F, flags0=None),
}
