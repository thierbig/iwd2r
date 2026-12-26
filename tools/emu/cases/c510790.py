"""0x510790 CMessageTriggerStatus::Run(), emulated against our port of the
same method (src/CMessage.cpp CMessageTriggerStatus::Run).

Shape (exe 0x510790.., docs/evidence/510790.md decompile; ours
?Run@CMessageTriggerStatus@@UAEXXZ): the trigger-status message.  Resolve
m_targetId ([this+4]) through CGameObjectArray::GetDeny(m_targetId,
THREAD_ASYNCH, &pTrigger, INFINITE -- retry while SHARED / DENIED); a
non-SUCCESS status returns bare (no stores, no ReleaseDeny).  On
SUCCESS: pTrigger->m_dwFlags = m_dwFlags ([this+0xC] dword ->
[target+0x5D6]), pTrigger->m_trapActivated = m_trapActivated
([this+0x12] word -> [target+0x612]), pTrigger->m_trapDetected =
m_trapDetected ([this+0x10] word -> [target+0x614]; the two words land
REVERSED relative to their message layout), then ReleaseDeny
(m_targetId, THREAD_ASYNCH, INFINITE).  Returns void.  Fixture =
c50f9f0's deny seam minus the vtable machinery: the target is a
trigger-shaped preseed_heap block, the three field stores are compared
through it at each side's own CGameTrigger offsets (exe literals
0x5D6/0x612/0x614; ours live PDB -- static_assert-pinned equal in
src/CGameTrigger.h).

Waivers, listing-verified (docs/evidence/510790.md; fixture = c50f9f0
deny seam + trigger-shaped preseed_heap target):
1.  Game/array accessors: the exe inlines [g_pBaldurChitin]+0x1C54 and
    the +0x372C array arithmetic; ours calls CBaldurChitin::
    GetObjectGame + CInfGame::GetObjectArray -- ours-only inline_ok
    stubs; ours' game pointer carries game_pad = 0x372C minus the live
    m_cObjectArray offset so the stubbed array return lands on the
    exe's inlined receiver (c405a10 class).  GetDeny/ReleaseDeny
    receivers compare for real.
2.  This-field offsets: field_mapped (exe m_targetId at +4, m_dwFlags
    +0xC, m_trapDetected +0x10, m_trapActivated +0x12 per the header
    comments; ours the live PDB offsets).
3.  Status constants: the retry loop reloads the CGameObjectArray
    status statics every pass (exe 0x85186C/70/71/73 class statics,
    ours the named statics) -- seeded identically 0/4/5/0; the
    THREAD_ASYNCH byte slot of both stubs is masked 0xFF and the
    &ppObj slots are masked 0 (caller slot reuse differs: exe reuses a
    stack slot, ours a local; the target pointer is delivered into the
    slot via 'writes', which apply on every call including each retry).
4.  Target-field offsets: the three runtime stores are compared through
    the tracked preseed_heap block at each side's own CGameTrigger
    offsets (waiver preamble); the block is preseeded with witnesses
    (0x11223344 / 0xCCDD / 0xAABB) so the stores flip visible bytes --
    a 0->0 store would prove nothing.

Undriven: non-retry non-DELETED GetDeny statuses (3/1 -- same bare
return exit as the driven DELETED set); GetDeny SUCCESS with the
target pointer NULL would fault identically on both sides and is not
driven.
"""

import struct
from pathlib import Path

# exe-side seams, frozen listing literals (docs/evidence/510790.md)
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame, read inline
EXE_ARRAY = 0x372C         # CInfGame m_cObjectArray (receiver arithmetic)
EXE_TRG_FLAGS = 0x5D6      # CGameTrigger m_dwFlags (dword)
EXE_TRG_ACT = 0x612        # CGameTrigger m_trapActivated (word)
EXE_TRG_DET = 0x614        # CGameTrigger m_trapDetected (word)
EXE_SUC = 0x85186C
EXE_SHR = 0x851870
EXE_DEN = 0x851871
EXE_TA = 0x851873

CASE = {
    'name': 'CMessageTriggerStatus::Run',
    'short': 'trigger-status message: GetDeny the target (retry while '
             'SHARED/DENIED, bare return when not SUCCESS), store '
             'm_dwFlags / m_trapActivated / m_trapDetected into the '
             'CGameTrigger (words reversed vs message layout), then '
             'ReleaseDeny',
    'exe': 0x510790,
    'ours': ('map', '?Run@CMessageTriggerStatus@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageTriggerStatus',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_dwFlags', 'm_trapDetected',
                'm_trapActivated'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'suc_orig': EXE_SUC,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': EXE_SHR,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': EXE_DEN,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': EXE_TA,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # ours-only inline_ok seams (exe inlines the derefs, waiver 1)
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'oa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x400)     # never dereferenced: receiver arithmetic only
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    # trigger-shaped target: tracked so the three runtime field stores
    # land in final state (waiver 4); preseeded witnesses so the stores
    # flip visible bytes
    trg = m.preseed_heap(0x620, b'', 0)

    off = ctx['off'][side]
    t_rel = off['m_targetId']

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        trg_off = layout.our_offsets(pdb, 'CGameTrigger')
        f_rel = trg_off['m_dwFlags'][0]
        a_rel = trg_off['m_trapActivated'][0]
        d_rel = trg_off['m_trapDetected'][0]
        array_rel = layout.our_offsets(pdb, 'CInfGame')['m_cObjectArray'][0]
        game_pad = EXE_ARRAY - array_rel
    else:
        f_rel = EXE_TRG_FLAGS
        a_rel = EXE_TRG_ACT
        d_rel = EXE_TRG_DET
        game_pad = 0

    # ours' game pointer carries the pad so the stubbed GetObjectArray
    # return lands on the exe's inlined game+0x372C receiver (waiver 1)
    game_ptr = game + game_pad
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_CHITIN_GAME, pack('<I', game_ptr))

    # this fields at both sides' own offsets (waiver 2)
    m.uc.mem_write(this + t_rel, pack('<I', inp['target']))
    m.uc.mem_write(this + off['m_dwFlags'], pack('<I', inp['flags']))
    m.uc.mem_write(this + off['m_trapDetected'], pack('<H', inp['det']))
    m.uc.mem_write(this + off['m_trapActivated'], pack('<H', inp['act']))

    # ours only stores into a real trigger (a DEVIATION, src/CMessage.cpp);
    # m_objectType is at +4 on both sides
    m.uc.mem_write(trg + 4, bytes([65]))

    # target witnesses (waiver 4): the runtime stores overwrite these
    m.uc.mem_write(trg + f_rel, pack('<I', 0x11223344))
    m.uc.mem_write(trg + a_rel, pack('<H', 0xCCDD))
    m.uc.mem_write(trg + d_rel, pack('<H', 0xAABB))

    # status byte constants the retry loop reloads every pass (waiver 3)
    for nm, val in (('suc', 0), ('shr', 4), ('den', 5), ('ta', 0)):
        m.uc.mem_write(addrs[nm + '_' + side], bytes([val]))

    gdd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
           'addr': addrs['gd_' + side], 'conv': 'thiscall',
           'nargs': 4, 'pop': 16,
           # ta byte: ours full ECX after a byte mov; &ppObj: caller slot
           # differs, target delivered via writes on every call (waiver 3)
           'arg_masks': [None, None, 0xFF, 0, None],
           'default': {'writes': [(2, [trg])], 'ret': 0}}
    if inp['gd'] != 'ok':
        gdd['rets'] = list(inp['gd'])
    m.add_stub(gdd)

    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, 0xFF, None],
                'default': {'ret': 0}})

    if side == 'ours':
        # exe inlines both (waiver 1)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr}, 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['oa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [None],
                    'default': {'ret': game_ptr + array_rel},
                    'inline_ok': True})

    return m


BASE = dict(gd='ok', target=0x77, flags=0x11223344, det=0xAABB, act=0xCCDD)

SETS = {
    # plain SUCCESS: the three field stores + ReleaseDeny
    'success': dict(BASE),
    # SHARED -> DENIED -> SUCCESS retries, then stores + ReleaseDeny
    'deny-retry': dict(BASE, gd=[4, 5, 0]),
    # non-SUCCESS status -> bare return: no stores, no ReleaseDeny,
    # target witnesses survive untouched
    'deny-deleted': dict(BASE, gd=[2]),
    # alt values pin the member->offset mapping: flags dword to +0x5D6,
    # m_trapActivated word (this+0x12) to +0x612, m_trapDetected word
    # (this+0x10) to +0x614 -- reversed vs message order
    'alt-values': dict(BASE, target=0x88, flags=0xA1B2C3D4, det=0x7788,
                       act=0x99AA),
}
