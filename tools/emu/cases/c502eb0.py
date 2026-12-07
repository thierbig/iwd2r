"""0x502EB0 CMessageLoadDialog::Run() -- the two-sided dialog-deny handshake.

exe (annotate 0x502EB0, /tmp/task97-nsb5/exe-502EB0.txt):
    if m_targetId/[esi+4] == [0x851878] (INVALID_INDEX) -> exit
    if m_nTalkerId/[esi+0x10] == INVALID_INDEX          -> exit
    do { rc = game([0x8cf6dc]+0x1c54)+0x372c GetDeny(   ; array receiver INLINED
             m_targetId, THREAD_ASYNCH ([0x851873] byte), &pCharacter, -1)
    } while rc==SHARED ([0x851870]) || rc==DENIED ([0x851871])
    if rc != SUCCESS ([0x85186c])                       -> exit (no release)
    do { ... GetDeny(m_nTalkerId, ..., &pTalker, -1) } while SHARED/DENIED
    if rc != SUCCESS                                    -> ReleaseDeny(m_targetId); exit
    pCharacter->[vtbl+0x10] GetAIType();  pCharacter+0x28e Set(result)
    pTalker->[vtbl+0x10]    GetAIType();  pTalker+0x28e   Set(result)
    ReleaseDeny(m_nTalkerId, THREAD_ASYNCH, -1)
    Load(dialog, CResRef(m_sDialog), m_targetId, m_nTalkerIndex)
    ReleaseDeny(m_targetId, THREAD_ASYNCH, -1)          ; inside outer if only

ours (src/CMessage.cpp 28774): same nesting, re-derefs
g_pBaldurChitin->GetObjectGame()->GetObjectArray() at all five sites.  The
statics need NO planting (c4668b0's compare-by-value rule): pefile-verified
this worktree's vanilla exe -- 0x85186C=00/0x851870=04/0x851871=05/
0x851873=00/0x851878=FFFFFFFF, byte-equal to our CGameObjectArray
SUCCESS/SHARED/DENIED/THREAD_ASYNCH/INVALID_INDEX (src/CGameObjectArray.cpp
11/23/26/32/43); each side reads its own image .data.

NEEDS-STATE group: planted fake objects -- game/chitin/sprites/vtbl/aitype/
screenworld/dialog in the same blk_alloc order on both sides so every
recorded pointer compares; [chitin + m_pObjectGame] = game per side (exe
0x1C54 listing literal vs ours layout.our_offsets -- the no-hard-coded-
offsets rule; the real tiny GetObjectGame/GetObjectArray pair then runs
UNSTUBBED and invisibly on ours, c532ca0 precedent), and the two GetDeny
&out locals fed by the stub's pointer-following writes.  GetDeny/
ReleaseDeny receivers are masked (exe game+0x372C vs ours game+our
m_cObjectArray -- same fake game, drifted member offset); the sprites'
GetAIType is virtual at vtable slot +0x10 on BOTH sides (exe
`call [eax+0x10]`, ours src/CGameObject.h:45 `/* 0010 */ virtual`), so a
planted one-entry vtable routes both to the stub, whose retval (the aitype
block) feeds Set's recorded arg.  Set's receiver is masked (exe +0x28E
literal, src/CGameAIBase.h:190, vs ours' live m_lTalkedTo); its arg1
compares.  GetScreenWorld/GetInternalLoadedDialog are stubbed with
planted-block returns because the exe reads member fields we do not model.

The CResRef(m_sDialog) marshalling runs REAL UNSTUBBED on both sides --
exe ctor 0x78A970 delegates to op= 0x78ACC0 (reads the MFC header length
at [esi-8] inline, rep movs, uppercase loop, no CRT) and builds the temp
IN the Load argument block (`sub esp,8`, ECX = &slot); ours' compat CString
(compat/mfc_string.h) has the same MFC layout -- Header() =
(CStringData*)m_pchData - 1, so GetLength() reads [d-8] exactly like the
exe -- and ours' op= (006eff30) copies through the VCRUNTIME140 _memcpy
IAT slot (00bc8415), stubbed kind:'iat'/action:'copy' ours-side only
(c572830 precedent).  Load's stub
therefore records the four stack dwords (resref lo/hi, target, talker) and
compares them in full: the uppercase/truncate transform is pinned BY VALUE,
with set8 sweeping the transform edges (13-char lowercase name -> 'AVERYLON',
empty name -> 8 zero bytes).

Stub scripts drive the deny state machine: 'rets' sequences the GetDeny
returns across BOTH loops (one shared stub, _retseq), 'rets_writes' feeds
the &out locals in lockstep on the calls that succeed.  Set/count
asymmetries would be a FINDING; the expected shape is: which calls ran,
in what order, with which scalar args and results.

this_size 0x14 (m_targetId 4 / m_sDialog 0xC / m_nTalkerId 0x10, the exe
frozen header comments -- asserted in build()) enlarged by ctx['our_end'].
m_sDialog is IN members: both sides keep the same planted data pointer
(members are never written by the body), and its CONTENT is pinned via the
Load args.  'returns': 'void'.

SETS sweep the guard edges (each INVALID_INDEX id -> zero calls), the two
failure arms (BAD_INDEX on loop 1 -> no release at all; on loop 2 ->
ReleaseDeny(target) only), the retry state machine (DENIED then SHARED
then SUCCESS on both loops), and the CResRef transform edges.
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_TARGET = 0x4        # CMessageLoadDialog::m_targetId
EXE_DIALOG = 0xC        # CMessageLoadDialog::m_sDialog
EXE_TALKER = 0x10       # CMessageLoadDialog::m_nTalkerId
EXE_G_GAME_MEMBER = 0x1C54   # CChitin -> CInfGame* (listing 0x502ecd-d2)
EXE_LTALKEDTO = 0x28E   # CGameAIBase::m_lTalkedTo (listing 0x502f8d)

CASE = {
    'name': 'CMessageLoadDialog::Run',
    'short': 'CMessageLoadDialog::Run',
    'exe': 0x502EB0,
    'ours': 'CMessageLoadDialog::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageLoadDialog',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sDialog', 'm_nTalkerId'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map', 'CGameObjectArray::GetDeny'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map', 'CGameObjectArray::ReleaseDeny'),
              'memcpy_ours': ('import', 'memcpy'),
              'set_orig': 0x40B6E0,
              'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
              'getaitype_orig': 0x44CB60,
              'getaitype_ours': ('map', 'CGameObject::GetAIType'),
              'getscreenworld_orig': 0x438550,
              'getscreenworld_ours': ('map', 'CBaldurChitin::GetScreenWorld'),
              'getdialog_orig': 0x503030,
              'getdialog_ours': ('map', 'CScreenWorld::GetInternalLoadedDialog'),
              'load_orig': 0x482210,
              'load_ours': ('map', 'CGameDialogSprite::Load'),
              'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    game = blk_alloc(0x100)
    chitin = blk_alloc(0x2000)
    character = blk_alloc(0x400)          # covers +0x28E + CAIObjectType
    talker = blk_alloc(0x400)
    vtbl = blk_alloc(0x40)
    aitype = blk_alloc(0x40)
    screenworld = blk_alloc(0x40)
    dialog = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    if side == 'orig':
        assert off['m_targetId'] == EXE_TARGET, \
            f'exe m_targetId drifted: {off["m_targetId"]:#x}'
        assert off['m_sDialog'] == EXE_DIALOG, \
            f'exe m_sDialog drifted: {off["m_sDialog"]:#x}'
        assert off['m_nTalkerId'] == EXE_TALKER, \
            f'exe m_nTalkerId drifted: {off["m_nTalkerId"]:#x}'
        ltalkedto = EXE_LTALKEDTO
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
        ltalkedto = layout.our_offsets(pdb, 'CGameAIBase')['m_lTalkedTo'][0]
    # exe side: the inlined chitin chain reads [chitin + 0x1C54]
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER,
                       struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    # fake vtable: one entry at +0x10 = GetAIType, both sides virtual there
    m.uc.mem_write(vtbl + 0x10, struct.pack('<I',
                                            addrs['getaitype_' + side]))
    for sprite in (character, talker):
        m.uc.mem_write(sprite, struct.pack('<I', vtbl))

    # m_sDialog: MFC-layout CString on both sides -- object = data pointer d,
    # length at [d-8], bytes at d (compat/mfc_string.h Header() rule)
    name = inp['name']
    d = blk_alloc(0x20)
    m.uc.mem_write(d - 8, struct.pack('<i', len(name)))
    m.uc.mem_write(d, name)
    m.set_this(off['m_sDialog'], struct.pack('<I', d))
    m.set_this(off['m_targetId'], struct.pack('<i', inp['target']))
    m.set_this(off['m_nTalkerId'], struct.pack('<i', inp['talker']))

    # the deny state machine: scripted per-call returns + pointer-following
    # writes into the &out locals (slot 2 of GetDeny's stack args)
    deny = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
            'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
            'nargs': 4, 'pop': 16,
            # receiver: exe game+0x372C vs ours game+m_cObjectArray (mask);
            # &out is a per-side stack address (mask); the thread slot is
            # masked at its declared BYTE width: ours pushes it with
            # `mov cl,[0xc5683f]` + `push ecx` (00697b32/3e) so the upper
            # 24 bits are stale from GetObjectArray's return, while the
            # exe does a clean `xor edx,edx/mov dl`; threadNum is BYTE,
            # so the value compared is the low byte on both sides
            'arg_masks': [0, None, 0xFF, 0, None]}
    if inp.get('rets'):
        deny['rets'] = list(inp['rets'])
        # set tables name the objects; bind them to this build's blocks
        obj = {'CHARACTER': character, 'TALKER': talker}
        deny['rets_writes'] = [
            [(slot, [obj[n] for n in dws]) for (slot, dws) in call]
            for call in inp.get('rets_writes', [])]
    m.add_stub(deny)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': addrs['getaitype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': aitype}})
    m.add_stub({'name': 'CBaldurChitin::GetScreenWorld', 'kind': 'code',
                'addr': addrs['getscreenworld_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': screenworld}})
    m.add_stub({'name': 'CScreenWorld::GetInternalLoadedDialog',
                'kind': 'code',
                'addr': addrs['getdialog_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': dialog}})
    # resref lo/hi + target/talker all compare: the real CResRef ctor ran
    # unstubbed on both sides, so these dwords pin the transform by value
    m.add_stub({'name': 'CGameDialogSprite::Load', 'kind': 'code',
                'addr': addrs['load_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    if side == 'ours':
        # ours' REAL unstubbed CResRef ctor (006efe40, via op= 006eff30)
        # copies through the VCRUNTIME140 _memcpy IAT slot (00bc8415
        # jmp [iat]); the exe inlines rep movsd, so only ours needs it
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # full success: 2 GetDeny, 2 Set, 2 GetAIType, 2 ReleaseDeny, 1 Load
    'set1-full-success': dict(target=1, talker=2, name=b'AR4000',
                              rets=[0, 0],
                              rets_writes=[[(2, ['CHARACTER'])],
                                           [(2, ['TALKER'])]]),
    # guard arm 1: target == INVALID_INDEX -> zero calls
    'set2-target-invalid': dict(target=-1, talker=2, name=b'AR4000'),
    # guard arm 2: talker == INVALID_INDEX -> zero calls
    'set3-talker-invalid': dict(target=1, talker=-1, name=b'AR4000'),
    # loop-1 GetDeny returns BAD_INDEX -> exit, NO release on either id
    'set4-rc1-fail': dict(target=1, talker=2, name=b'AR4000', rets=[3]),
    # loop-2 fails -> ReleaseDeny(target) only, no Set/Load
    'set5-rc2-fail': dict(target=1, talker=2, name=b'AR4000',
                          rets=[0, 3],
                          rets_writes=[[(2, ['CHARACTER'])], []]),
    # retry state machine: DENIED, SHARED, SUCCESS on both loops
    'set6-retry-loop': dict(target=1, talker=2, name=b'AR4000',
                            rets=[5, 4, 0, 5, 0],
                            rets_writes=[[(2, ['CHARACTER'])], [],
                                         [(2, ['CHARACTER'])], [],
                                         [(2, ['TALKER'])]]),
    # CResRef transform edge: 13 lowercase chars -> 'AVERYLON' in Load args
    'set7-long-lowercase': dict(target=3, talker=4, name=b'averylongname',
                                rets=[0, 0],
                                rets_writes=[[(2, ['CHARACTER'])],
                                             [(2, ['TALKER'])]]),
    # empty name -> 8 zero bytes; ids at the zero boundary
    'set8-empty-name-zero-ids': dict(target=0, talker=0, name=b'',
                                     rets=[0, 0],
                                     rets_writes=[[(2, ['CHARACTER'])],
                                                  [(2, ['TALKER'])]]),
}
