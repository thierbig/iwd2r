"""0x471630 CGameArea::Marshal(BYTE** pArea, DWORD* nArea, BOOLEAN
bProgressBarInPlace) -- area serialization (exe 0x471630-0x472e80, ret
0x2c; ours CGameArea.cpp:3558 mangled ?Marshal@CGameArea@@QAEXPAPAEPAIE@Z,
0x52d2a0; evidence docs/evidence/471630.md).

Shape, verified instruction-by-instruction against both listings:
  - field_AAA.RemoveAll() (this+0xAAA list, BLK writes compared; the exe
    also RemoveAll's its seven stack list locals unconditionally mid-
    function -- STACK writes dropped; ours' are inside count>0 gates that
    never fire on empty lists -- invisible either way).
  - master branch: when g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster
    == this, m_cMoveList.Marshal(this) + m_cLimboList.Marshal(this).
  - bProgressBarInPlace: ProgressBarCallback(0, TRUE) up front and
    dwProgressUnit = CInfGame::PROGRESSBAR_AREA_ADDITIONAL / 25.
  - session exit: g_pChitin->cNetwork.GetSessionOpen()==TRUE and
    !GetSessionHosting() -> ProgressBarCallback(PROGRESSBAR_AREA_ADDITIONAL,
    FALSE), *pArea untouched NULL, return.
  - *pArea = NULL; *nArea = 0 before the session check.
  - full path on an all-empty area: flight/vertsort walks see NULL heads
    (no GetShare), visibility/variables Marshals zero the out-cells,
    size sum, *pArea = new BYTE[*nArea] (bump_new; size arg compared =
    *nArea parity), memset 0, AREAV9.1 tag + header + offsets-reserved +
    sounds + restenc copies (dst content compared), m_lastSaved =
    m_pGame->GetWorldTimer()->m_gameTime / CTimerWorld::TIMESCALE_
    MSEC_PER_SEC (45/15 = 3), sections all count-gated off, AI-script
    tail: GetShare(m_nAIIndex=0, THREAD_ASYNCH, &pAIArea, INFINITE) ==
    SUCCESS -> CResRef copy -> GetResRef(pOffsets->m_script) (arg0 =
    pOffsets+0x40 compared = m_script offset parity), ReleaseShare.
  - UtilAssert sites (new-NULL 0x11d2, size-cursor 0x1331, notes 0x134b)
    left un-stubbed: firing is a visible failure.

Fixture / layout drift (live PDB offsets on ours, exe literals):
  - area m_pGame exe +0x234, m_nAIIndex +0x41A, m_visibility +0x860,
    m_variables +0xACE; CInfGame m_worldTime +0x1B78, m_pGameAreaMaster
    +0x3812, m_cMoveList +0x4B00, m_cLimboList +0x4B1C;
    CGameAIBase::m_movementScript +0x40E, CAIScript::m_cResRef +0;
    ours all live PDB offsets (asserted within this_size / game blob).
  - chitin -> game -> array via g2.plant_g2; session flags exe inline
    [chitin+0x1032]=open, [chitin+0x1033]=hosting vs ours real
    CNetwork::GetSessionOpen/GetSessionHosting stubbed inline_ok.
  - m_variables dispatch is virtual both sides: fixture vptr planted at
    [this+off] with EVERY slot = the Marshal stub (slot index never
    assumed); CVariableHash::Marshal(CVariable**, WORD*) zeros pList
    (dword) + pCount (word) via rets_writes.
  - visibility Marshal stub zeros *pData/*pnData so the nVisibility>0
    block (memcpy + delete[]) stays off on both sides.
  - memcpy/memset are inline_ok on both sides: the exe calls its
    in-image thunk 0x7FC984, ours imports/possibly inlines; the copies
    are compared through their recorded dst writes (tag, header 0x5C,
    sounds 0x90, restenc 0xE4) instead of call identity, so compiler
    inlining cannot mask a content divergence.

KNOWN-DIVERGENCE, excluded from SETS: every per-object path (AddTail
walks, per-type Marshals, notes CGameAreaNotes::Marshal, visibility /
variables nonzero sections, entry-points loop, 4*dwProgressUnit/nObjects
progress calls) needs a loaded-area fixture with real CGameAnimation/
CGameStatic/etc. objects -- row-3 territory, BLOCKED at the 40-call cap
for this batch.  Set D covers the all-empty serialization spine end to
end including the bump allocation, layout blob and AI-script tail.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameArea::Marshal',
    'short': 'CGameArea::Marshal',
    'exe': 0x471630,
    'ours': ('map', '?Marshal@CGameArea@@QAEXPAPAEPAIE@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameArea',
    'this_size': 0x1000,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'strings': [],
    'extra': {
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map',
                          '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releaseshare_orig': 0x599E70,
        'releaseshare_ours': ('map',
                              '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'getresref_orig': 0x78AEB0,
        'getresref_ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
        'pbc_orig': 0x474E10,
        'pbc_ours': ('map', '?ProgressBarCallback@CGameArea@@QAEXIE@Z'),
        'mlmarshal_orig': 0x5170F0,
        'mlmarshal_ours': ('map', '?Marshal@CMoveList@@QAEXPAVCGameArea@@@Z'),
        'vismarshal_orig': 0x5528B0,
        'vismarshal_ours': ('map',
                            '?Marshal@CVisibilityMap@@QAEXPAPAEPAI@Z'),
        'gsopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'gshost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??_U@YAPAXI@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # g_pChitin is a SEPARATE static from g_pBaldurChitin (exe
        # 0x8CF6D8 vs 0x8CF6DC); the session check reads it.
        'gpchitin_orig': 0x8CF6D8,
        'gpchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        # exe memcpy via in-image thunk, ours via IAT import; both action
        # 'copy' inline_ok -- content compared through dst writes.
        'memcpy_orig': 0x7FC984,
        'memcpy_ours': ('import', 'memcpy'),
        'memset_ours': ('import', 'memset'),
    },
    'returns': 'void',
}

# exe literals (objdump 0x471630-0x472e80)
EXE_M_PGAME = 0x234
EXE_M_NAI = 0x41A
EXE_M_VIS = 0x860
EXE_M_VARS = 0xACE
EXE_INF_WT = 0x1B78
EXE_INF_MASTER = 0x3812
EXE_INF_ML = 0x4B00
EXE_INF_LL = 0x4B1C
EXE_AIB_MM = 0x40E
EXE_AI_CRES = 0x0
EXE_SESS_OPEN = 0x1032
EXE_SESS_HOST = 0x1033

VT_VAR = 0x100

OBJ_SZ = 0x600

RESREF_DWORDS = (0x49524353, 0x314E5450)  # "SCRIPTN1"


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    BLK_PTR[0] = BLK_LO

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        o_area = layout.our_offsets(pdb, 'CGameArea')
        o_inf = layout.our_offsets(pdb, 'CInfGame')
        o_aib = layout.our_offsets(pdb, 'CGameAIBase')
        off_mpgame = o_area['m_pGame'][0]
        off_nai = o_area['m_nAIIndex'][0]
        off_vis = o_area['m_visibility'][0]
        off_vars = o_area['m_variables'][0]
        off_wt = o_inf['m_worldTime'][0]
        off_master = o_inf['m_pGameAreaMaster'][0]
        off_ml = o_inf['m_cMoveList'][0]
        off_ll = o_inf['m_cLimboList'][0]
        off_mm = o_aib['m_movementScript'][0]
        off_cres = layout.nested_offset(pdb, 'CAIScript', ('m_cResRef',))
        assert max(off_mpgame, off_nai, off_vis, off_vars) + 4 <= CASE[
            'this_size']
        g2offs = g2.ours_g2_offsets(pdb)
    else:
        off_mpgame = EXE_M_PGAME
        off_nai = EXE_M_NAI
        off_vis = EXE_M_VIS
        off_vars = EXE_M_VARS
        off_wt = EXE_INF_WT
        off_master = EXE_INF_MASTER
        off_ml = EXE_INF_ML
        off_ll = EXE_INF_LL
        off_mm = EXE_AIB_MM
        off_cres = EXE_AI_CRES
        g2offs = None

    this = blk_alloc(0x1000)
    pareab = blk_alloc(4)
    nareab = blk_alloc(4)
    bprogb = blk_alloc(4)
    vtbl2 = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1000,
                [('pArea', pareab, 4, 'ref'),
                 ('nArea', nareab, 4, 'ref'),
                 ('bprog', bprogb, 4, 'val')])
    uc = m.uc

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    aiobj = g2.aux_alloc(OBJ_SZ)
    script = g2.aux_alloc(0x40)

    if side == 'ours':
        game_pad = g2.EXE_ARRAY_OFF - g2offs['arr']
    else:
        game_pad = 0
    game_seed = game + (game_pad if side == 'ours' else 0)

    # args + this plants
    bprog = inp.get('bprog', 0)
    uc.mem_write(bprogb, struct.pack('<I', bprog))
    m.set_this(off_mpgame, struct.pack('<I', game_seed))
    uc.mem_write(game_seed + off_wt, struct.pack('<I', 45))
    master = inp.get('master', 0)
    if master:
        uc.mem_write(game_seed + off_master, struct.pack('<I', this))
    uc.mem_write(this + off_vars, struct.pack('<I', vtbl2))
    uc.mem_write(vtbl2, struct.pack('<I', STUB_PAGE + VT_VAR) * 0x40)

    # g2 seam (also plants chitin); timestop keys unused but required
    g2.plant_g2(m, side, addrs, game, chitin,
                {'tstop': 0, 'tcast': 0}, offs=g2offs)
    # exe reads session flags through g_pChitin (0x8CF6D8), a different
    # static from g_pBaldurChitin; ours dereferences it for cNetwork.
    uc.mem_write(addrs['gpchitin_' + side], struct.pack('<I', chitin))

    # session flags: exe reads them inline from the chitin blob; ours'
    # GetSessionOpen/GetSessionHosting are stubbed per set below.
    if side == 'orig':
        uc.mem_write(chitin + EXE_SESS_OPEN,
                     bytes([inp.get('open', 0) & 0xFF]))
        uc.mem_write(chitin + EXE_SESS_HOST,
                     bytes([inp.get('host', 0) & 0xFF]))

    # AI-script objects (sets D/D'/E)
    ai = inp.get('ai', 0)
    if ai:
        uc.mem_write(aiobj + off_mm, struct.pack('<I', script))
        uc.mem_write(script + off_cres, b'SCRIPTN1')

    # statics
    uc.mem_write(addrs['suc_' + side], bytes([0]))
    uc.mem_write(addrs['ta_' + side], bytes([0]))

    # --- stubs
    sq = inp.get('sq', ())
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}
    if sq:
        gs['rets'] = [rc for rc, _k in sq]
        if inp.get('sharefail'):
            gs['rets_writes'] = [[] for _ in sq]
        else:
            gs['rets_writes'] = [[(2, [aiobj])] for _ in sq]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                'addr': addrs['getresref_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'rets_writes': [[(0, list(RESREF_DWORDS))]],
                'default': {'ret': 0}})

    m.add_stub({'name': 'CGameArea::ProgressBarCallback', 'kind': 'code',
                'addr': addrs['pbc_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, 0xFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CMoveList::Marshal', 'kind': 'code',
                'addr': addrs['mlmarshal_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVisibilityMap::Marshal', 'kind': 'code',
                'addr': addrs['vismarshal_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, 0],
                'rets_writes': [[(0, [0]), (1, [0])]],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVariableHash::Marshal', 'kind': 'code',
                'addr': STUB_PAGE + VT_VAR, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, 0],
                'rets_writes': [[(0, [0]), (1, [(0, 2)])]],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator new[]', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'action': 'bump_new'})
    m.add_stub({'name': 'memcpy', 'kind': 'code' if side == 'orig'
               else 'iat', 'addr': addrs['memcpy_' + side],
               'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
               'inline_ok': True})
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionOpen', 'kind': 'code',
                    'addr': addrs['gsopen_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'rets': [inp.get('open', 0)], 'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetSessionHosting', 'kind': 'code',
                    'addr': addrs['gshost_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'rets': [inp.get('host', 0)], 'inline_ok': True})
    return m


SETS = {
    'session-open-exit': dict(bprog=0, open=1, host=0, master=0),
    'progress-in-place-exit': dict(bprog=1, open=1, host=0, master=0),
    'master-move-lists': dict(bprog=0, open=1, host=0, master=1),
    'empty-area-full-marshal': dict(bprog=0, open=0, host=0, master=0,
                                    ai=1, sq=((0, None),)),
    'ai-share-fail': dict(bprog=0, open=0, host=0, master=0, ai=1,
                          sharefail=1, sq=((1, None),)),
    'progress-full-path': dict(bprog=1, open=0, host=0, master=0,
                               ai=1, sq=((0, None),)),
}
