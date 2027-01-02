"""Case 0x4CCAB0 -- CGameTrigger::CGameTrigger(pArea, pTriggerObject, pPoints, maxPts).

G3-AREA row: the trigger ctor field-copies CAreaFileTriggerObject, dedups
the pick polygon (slope-compare, drops collinear middle points), computes
the bounding center/range, news a CAIScript + SetScript, calls AddToArea,
adds itself through CGameObjectArray::Add (NATIVE both sides -- id
assignment, deleted-slot reuse, array grow, the post-add id walk) and
tails into the named-creature hash AddKey.

Stub policy:
  * CGameAIBase base ctor stubbed SYMMETRIC (externalized in both images;
    skipping its body on both sides leaves the compared write stream to
    the trigger ctor's own field copies and tails).  Consequence: the
    CGameObject::m_typeAI CAIObjectType (this+0x20) stays unconstructed on
    both sides, and CGameObjectArray::Add's tail copies it (GetAIType ->
    copy -> SetAIType).  Its name string member (exe field0, ours
    TString::m_pData) therefore reads NULL on both sides; the exe's Set
    would deref the empty-string global [0x8C1758] (zeroed in the sandbox)
    for the refcount.  Plant a shared empty-string buffer P and point
    BOTH the trigger's m_typeAI.m_sName and -- exe only -- the
    [0x8C1758] global at it: the string assigns then short-circuit on
    pointer equality exactly as they do for two constructed-empty
    strings.  P carries both string-model headers: exe VC6 nRefs dword
    at P-0xC and ours TString refcount byte at P-1 (release arms in the
    no-memory set's delete-this teardown).  Add's tail MP gate reads the
    session-open flag off g_pChitin (exe byte at +0x1032, listing
    0x59A33B; ours cNetwork at CChitin+0x952) -- plant both g_pChitin
    globals at the g2 chitin block: zeroed, so the gate stays closed on
    both sides.
  * CAIScript ctor + SetScript stubbed SYMMETRIC (a stubbed ctor leaves
    the CAIScript blob zero; the real SetScript would vcall into a
    vft-less object).  The script name reaches the ctor as the raw
    CResRef stack bytes -- compared (None masks).
  * AddToArea stubbed symmetric (cross-image list insert; 0x4C7BE0's own
    row covers it), masks copied from the c578ab0 shape.
  * Named-creature tail: AddKey stubbed symmetric; the stack CVariable
    and its ctor run REAL (m_intValue = m_id is a compared stack lane),
    CVariable::SetName stubbed so the name stays zero-filled on both.
    Exe dispatches AddKey through a fake vft page; ours patches the real
    CNamedCreatureVariableHash vft slot 0 at build time (untracked).
  * CSingleLock (array lock): exe calls ctor/Lock/Unlock out of line
    (0x7E6CBB/CE2/CF7, stubbed LockC/LockL/LockU); ours build INLINES
    ctor+Lock into Add, so ours stubs patch the out-of-line map copies
    that never run (inline_ok -- inline_ok hits are excluded from the
    compared call stream, so the ctor asymmetry is legal).  The ours
    inlined Lock vcalls CSyncObject slot 1 through the m_cs vft at
    array offset 0: the case plants a fake CSyncObject vft page
    ours-side (CSYNC_PAGE at arrobj+0) whose slots point at the
    patched CSingleLock::Lock/Unlock entries (0x498050/0x4981e0) and
    dtor slot 0 at ours' CSingleLock dtor.  The stubs return 1, the
    inlined Lock stores m_bLocked = 1, and the inlined dtor then
    vcalls slot 2 (Unlock) -- matching exe's real Unlock call.
  * Allocators share the M(i) rets script so allocations land at the
    same addresses in the same order: exe opnew 0x7FC95B / malloc
    0x7E9772 / opdel 0x7FC984 / free 0x7E9689 (static CRT, inline_ok),
    ours malloc/free imports, plus memcpy/strncpy/memset imports the
    grow/copy arms need (inline_ok, action copy/fill).  Two-pool
    modeling: the exe VC6 CString serves its temporaries + m_sScript
    from the seeded MFC fixed-size pools and never touches opnew;
    ours' compat CString temps divert to side pages M(21..23) so the
    ctor's CArray buffers land page-for-page with the exe (per-set
    rets: the grow set allocates its big buffer before the temps).
  * InterlockedIncrement/Decrement (CString temp refcounts): exe IAT
    literals, inline_ok rets [1].
  * Add's post-add walk vcalls slots 4/0x54 of the planted entry objects:
    oidg/oids stubs on a fake vft page, compared both sides.
  * GetNamedCreatures: exe inlines [area+0xADA], ours calls out of line
    -- ours-only inline_ok stub returning the per-side hash pointer.
  * WORD [0x8485D2] (SetScript level) planted 0 on the exe side (ours
    reads its own zeroed static).

Undrivable here: the assert-fatal arms (0x780C00, lines 110/149 -- no
fault injection lane), the NULL-from-new arm, and the NO_MEMORY
delete-this arm (nextId=0x7FFF -- the exe's native pool free path
crashes against the stubbed allocator; see the SETS note).
"""

from pathlib import Path
from struct import pack

import g2
import g3

M_BASE = 0x39000000         # shared allocator script, 24 pages (c480480)
AKVT_PAGE = 0x3A000000      # exe fake hash vft, slot 0 -> ak stub page
AK_PAGE = 0x3B000000        # exe AddKey stub landing
VTOBJ_PAGE = 0x38000000     # fake entry-object vft: slots 4 / 0x54
OIDG = 0x3C000000           # slot-4 stub (id read of planted entries)
OIDS = 0x3C000040           # slot-0x54 stub (id write of planted entries)
SBUF = 0x3D000000           # shared empty-string buffer page (see Stub policy)
CSYNC_PAGE = 0x3E000000     # ours-only fake CSyncObject vft (see CSingleLock note)

EXE_GPB = 0x8CF6DC          # g_pBaldurChitin
EXE_GPCHITIN = 0x8CF6D8     # g_pChitin (Add tail MP gate, listing 0x59A33B)
EXE_GPCHITIN_FLAG = 0x1032  # exe CChitin session-open byte read by the gate
EXE_NAMED = 0xADA           # CGameArea::m_pNamedCreatures (listing literal)
EXE_LEVEL = 0x8485D2        # WORD SetScript level global (= 0)
EXE_EMPTY_STR = 0x8C1758    # exe empty-string global (Add tail, listing)
EXE_AIO = 0x20              # CGameObject::m_typeAI offset (listing + ours)

# exe CGameObjectArray field offsets (listing literals, Add decode)
EXE_ARR = {'pArray': 0x20, 'arrSize': 0x24, 'grow': 0x26, 'maxIdx': 0x28,
           'nextId': 0x2A, 'delHead': 0x2C}

# exe CAreaFileTriggerObject offsets == src/FileFormat.h CAreaFileTriggerObject
EXE_TROBJ = {'scriptName': 0x00, 'triggerType': 0x20, 'boundingRectLeft': 0x22,
             'boundingRectTop': 0x24, 'boundingRectRight': 0x26,
             'boundingRectBottom': 0x28, 'pickPointCount': 0x2A,
             'pickPointStart': 0x2C, 'triggerValue': 0x30, 'cursorType': 0x34,
             'newArea': 0x38, 'newEntryPoint': 0x40, 'dwFlags': 0x60,
             'description': 0x64, 'trapDetectionDifficulty': 0x68,
             'trapDisarmingDifficulty': 0x6A, 'trapActivated': 0x6C,
             'trapDetected': 0x6E, 'posXTrapOrigin': 0x70,
             'posYTrapOrigin': 0x72, 'keyType': 0x74, 'script': 0x7C,
             'transitionWalkToX': 0x84, 'transitionWalkToY': 0x86,
             'field_88': 0x88, 'field_8C': 0x8C}

CASE = {
    'name': 'CGameTrigger::CGameTrigger',
    'short': 'trigger ctor: copies, polygon dedup, CAIScript, Add, AddKey',
    'exe': 0x4CCAB0,
    'ours': ('map', '??0CGameTrigger@@QAE@PAVCGameArea@@'
                    'PAVCAreaFileTriggerObject@@PAVCAreaPoint@@G@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': 0x660,
    'members': (),
    'field_mapped': {},
    'vptr_norm': True,
    # CAIObjectType name (exe TString at this+0x20 vs ours compat CString at
    # this+0x20 — same atamt shape, different pool-vs-heap backing): compare
    # content only, drop representation writes.
    'strings': [{'orig': 0x20, 'ours': 0x20, 'ours_shape': 'tstring',
                 'orig_span': (0x20, 0x2C), 'ours_span': (0x20, 0x24)}],
    'returns': 'void',
    'extra': {
        'gpb_orig': EXE_GPB,
        'gpb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gpch_orig': EXE_GPCHITIN,
        'gpch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gai_orig': 0x44C4B0,
        'gai_ours': ('map', '??0CGameAIBase@@QAE@XZ'),
        'ai_orig': 0x45FE00,
        'ai_ours': ('map', '??0CAIScript@@QAE@VCResRef@@@Z'),
        'ss_orig': 0x45D280,
        'ss_ours': ('map', '?SetScript@CGameAIBase@@UAEXFPAVCAIScript@@@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@'
                            'ABVCPoint@@HE@Z'),
        'nsn_orig': 0x452C60,
        'nsn_ours': ('map', '?SetName@CVariable@@QAEXVCString@@@Z'),
        'ak_orig': AK_PAGE,
        'ak_ours': ('map', '?AddKey@CNamedCreatureVariableHash@@UAEHAAV'
                           'CVariable@@@Z'),
        'vft': ('map', '??_7CNamedCreatureVariableHash@@6B@'),
        'ngc_ours': ('map', '?GetNamedCreatures@CGameArea@@QAEPAVCNamed'
                            'CreatureVariableHash@@XZ'),
        'lkC_orig': 0x7E6CBB,
        'lkC_ours': ('map', '??0CSingleLock@@QAE@PAVCSyncObject@@H@Z'),
        'lkL_orig': 0x7E6CE2,
        'lkL_ours': ('map', '?Lock@CSingleLock@@QAEHI@Z'),
        'lkU_orig': 0x7E6CF7,
        'lkU_ours': ('map', '?Unlock@CSingleLock@@QAEHXZ'),
        'lkD_ours': ('map', '??1CSingleLock@@QAE@XZ'),
        'oidg': OIDG, 'oids': OIDS,
        'opn': 0x7FC95B, 'opl': 0x7FC984,
        'emall': 0x7E9772, 'efree': 0x7E9689,
        'mall_ours': ('import', 'malloc'),
        'mfree_ours': ('import', 'free'),
        'mcpy_ours': ('import', 'memcpy'),
        'mmov_ours': ('import', 'memmove'),
        'sncpy_ours': ('import', 'strncpy'),
        'mset_ours': ('import', 'memset'),
        # exe CRT strlen import thunk, called by CString::operator=(LPCSTR)
        # (0x7fcc88) for the m_sScript copy. Orig only: ours std::strlen
        # compiles to an intrinsic (no __imp__strlen in iwd2r.map).
        'strlen': 0x84713c,
        'iinc': 0x847138, 'idec': 0x847140,
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    g2.AUX_PTR[0] = g2.AUX_LO
    a = lambda n: addrs[n]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # 0xB00, not AREA_SZ: the named-creatures hash plant sits at
    # area+0xADA (exe m_pNamedCreatures), past g3.AREA_SZ
    area = blk_alloc(0xB00)
    trig = blk_alloc(0x98)
    pts = blk_alloc(4 * len(inp['pts']) + 16)
    obj = blk_alloc(0x40)                          # planted entry object
    ent = blk_alloc(inp['arrSize'] * 12)           # CGameObjectArray entries
    mpb = blk_alloc(4)                             # maxPts by-value slot

    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    g2o = g2.ours_g2_offsets(pdb) if side == 'ours' else None

    m = Machine(side, pe, a('orig' if side == 'orig' else 'ours'),
                CASE['convention'], this, size,
                [('pArea', area, 4, 'ref'),
                 ('pTriggerObject', trig, 4, 'ref'),
                 ('pPoints', pts, 4, 'ref'),
                 ('maxPts', mpb, 4, 'val')])
    m.uc.mem_write(mpb, pack('<I', inp['maxPts'] & 0xFFFFFFFF))
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    m.uc.mem_map(M_BASE, 24 * 0x1000)
    for base in (AKVT_PAGE, AK_PAGE, VTOBJ_PAGE, OIDG, SBUF,
                 CSYNC_PAGE):  # OIDS shares OIDG
        m.uc.mem_map(base, 0x1000)

    pad, arrobj = g2.plant_g2(m, side, {'chitin_orig': a('gpb_orig'),
                                        'chitin_ours': a('gpb_ours')},
                              game, chitin, inp, offs=g2o)
    # Add tail MP gate: both g_pChitin globals -> the (zeroed) chitin
    # block; exe reads byte [chitin+0x1032], ours
    # g_pChitin->cNetwork.GetSessionOpen() at cNetwork == 0x952.
    m.uc.mem_write(a('gpch_orig') if side == 'orig' else a('gpch_ours'),
                   pack('<I', chitin))
    assert g2.CHITIN_SZ > EXE_GPCHITIN_FLAG + 1
    if side == 'ours':
        import layout
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952

    # ---- CGameObjectArray fields -----------------------------------------
    if side == 'orig':
        fo = EXE_ARR
    else:
        import layout
        ao = layout.our_offsets(pdb, 'CGameObjectArray')
        fo = {'pArray': ao['m_pArray'][0],
              'arrSize': ao['m_nArraySize'][0],
              'grow': ao['m_nArrayGrowSize'][0],
              'maxIdx': ao['m_nMaxArrayIndex'][0],
              'nextId': ao['m_nNextObjectId'][0],
              'delHead': ao['m_deletedListHead'][0]}
        for k in fo:
            assert fo[k] == EXE_ARR[k], (k, hex(fo[k]))
    for k, v in (('pArray', ent), ('arrSize', inp['arrSize']),
                 ('grow', inp['grow']), ('maxIdx', inp['maxIdx']),
                 ('nextId', inp['nextId']), ('delHead', inp['delHead'])):
        m.uc.mem_write(arrobj + fo[k], pack('<I' if k == 'pArray' else '<H', v))
    if side == 'ours':
        # Add inlines the CSingleLock ctor+Lock (exe calls them out of
        # line, stubbed).  The inlined Lock vcalls CSyncObject slot 1
        # through the m_cs vft at array offset 0, so plant a fake vft
        # page whose slots land on the already-patched CSingleLock
        # entries: the vcall conceptually targets CCriticalSection::
        # Lock/Unlock, but routing it through the patched CSingleLock
        # entries keeps the recorded hits named like exe's.
        m.uc.mem_write(arrobj, pack('<I', CSYNC_PAGE))
        for slot, key in ((0, 'lkD_ours'), (4, 'lkL_ours'), (8, 'lkU_ours')):
            m.uc.mem_write(CSYNC_PAGE + slot, pack('<I', a(key)))

    # entries: deleted-slot sets reuse entry[2] (objectPtr NULLed), all
    # live entries point at the fake object (id walk vcalls its vft)
    reuse = inp['delHead'] != 0xFFFF
    for i in range(inp['maxIdx']):
        if reuse and i == 2:
            continue
        m.uc.mem_write(ent + i * 12 + 4, pack('<I', obj))
    if reuse:
        m.uc.mem_write(ent + 2 * 12 + 4, pack('<I', 0))
        m.uc.mem_write(ent + 2 * 12 + 8, pack('<H', 0xFFFF))
    m.uc.mem_write(obj, pack('<I', VTOBJ_PAGE))
    m.uc.mem_write(VTOBJ_PAGE + 0x10, pack('<I', a('oidg')))
    m.uc.mem_write(VTOBJ_PAGE + 0x54, pack('<I', a('oids')))

    # ---- CGameObject::m_typeAI.m_sName empty-string plant -----------------
    # (BaseCtor skip consequence; see Stub policy.)  P headers: exe VC6
    # nRefs dword at P-0xC, ours TString refcount byte at P-1, NUL at P.
    P = SBUF + 0x10
    m.uc.mem_write(P - 0xC, pack('<I', 1))
    m.uc.mem_write(P - 1, pack('<B', 1))
    m.uc.mem_write(this + EXE_AIO, pack('<I', P))
    if side == 'orig':
        m.uc.mem_write(EXE_EMPTY_STR, pack('<I', P))
    else:
        import layout
        gof = layout.our_offsets(pdb, 'CGameObject')
        assert gof['m_typeAI'][0] == EXE_AIO, hex(gof['m_typeAI'][0])

    # ---- exe CString pool seeding (orig only) -----------------------------
    # AllocBuffer (0x7FCA87, verified listing) hands out blocks from four
    # MFC fixed-size pools (0xa169d0 <=0x40 / 0xa169a8 <=0x80 / 0xa16980
    # <=0x100 / 0xa16958 <=0x200); >0x200 falls back to operator new.
    # Pool pop 0x7E729C reads [pool+0xC] (free head) and pops one node
    # (node[0] = next).  CRT/MFC init never runs under the emu so the
    # pools start empty; seed each free list with chained blocks in the
    # dropped stack window (STACK_LO..+STACK_SZ, region 'stack' — the
    # verdict drops that lane), node[0] of the last block self-looping so
    # the head stays valid for however many allocs a set performs.
    # Precedent c4688a0.py / c469040.py.
    if side == 'orig':
        POOL = 0x100A0000
        pools = ((0xa169d0, 0x40, 8), (0xa169a8, 0x80, 2),
                 (0xa16980, 0x100, 2), (0xa16958, 0x200, 2))
        cur = POOL
        for pa, bsz, cnt in pools:
            nodes = [cur + i * bsz for i in range(cnt)]
            for i, node in enumerate(nodes):
                m.uc.mem_write(node, pack('<I', nodes[i + 1] if i + 1 <
                                          len(nodes) else node))
            m.uc.mem_write(pa + 0xC, pack('<I', nodes[0]))
            cur = nodes[-1] + bsz

    # ---- area + named-creature hash --------------------------------------
    g3.plant_area(m, side, area, inp, g3.area_offsets(side, pdb), game=game)
    if side == 'orig':
        named = EXE_NAMED
        m.uc.mem_write(area + named, pack('<I', AKVT_PAGE))
        m.uc.mem_write(AKVT_PAGE + 0, pack('<I', a('ak_orig')))
        m.uc.mem_write(EXE_LEVEL, pack('<H', 0))
    else:
        import layout
        go = layout.our_offsets(pdb, 'CGameArea')
        # ours member drifts from the exe (PDB: 0xAE8 vs 0xADA) — live
        # read only, bounded by the area blob this case allocates
        named = go['m_namedCreatures'][0]
        assert 0 < named < 0xB00, hex(named)
        m.uc.mem_write(area + named, pack('<I', a('vft')))
        m.uc.mem_write(a('vft'), pack('<I', a('ak_ours')))

    # ---- CAreaFileTriggerObject blob (ours offsets live, drift alarm) ----
    if side == 'orig':
        to = EXE_TROBJ
    else:
        import layout
        ow = layout.our_offsets(pdb, 'CAreaFileTriggerObject')
        to = {}
        for k, xe in EXE_TROBJ.items():
            nm = k if k.startswith('field_') else 'm_' + k
            to[k] = ow[nm][0]
            assert to[k] == xe, (k, hex(to[k]))
    t = lambda k: to[k]
    m.uc.mem_write(trig + t('scriptName'), b'TRGSCRIPT'.ljust(0x20, b'\0'))
    m.uc.mem_write(trig + t('triggerType'), pack('<H', inp['triggerType']))
    for k, v in (('boundingRectLeft', inp['rL']), ('boundingRectTop', inp['rT']),
                 ('boundingRectRight', inp['rR']), ('boundingRectBottom', inp['rB'])):
        m.uc.mem_write(trig + t(k), pack('<H', v))
    m.uc.mem_write(trig + t('pickPointCount'), pack('<H', len(inp['pts'])))
    m.uc.mem_write(trig + t('pickPointStart'), pack('<I', inp['pickStart']))
    m.uc.mem_write(trig + t('triggerValue'), pack('<I', 7))
    m.uc.mem_write(trig + t('cursorType'), pack('<I', inp['cursor']))
    m.uc.mem_write(trig + t('newArea'), b'AR000000')
    m.uc.mem_write(trig + t('newEntryPoint'), b'EP000001'.ljust(0x20, b'\0'))
    m.uc.mem_write(trig + t('dwFlags'), pack('<I', inp['flags']))
    m.uc.mem_write(trig + t('description'), pack('<I', 0x2F1B))
    for k, v in (('trapDetectionDifficulty', 21), ('trapDisarmingDifficulty', 22),
                 ('trapActivated', 1), ('trapDetected', 0),
                 ('posXTrapOrigin', 111), ('posYTrapOrigin', 222)):
        m.uc.mem_write(trig + t(k), pack('<H', v))
    m.uc.mem_write(trig + t('keyType'), b'KEY00001')
    m.uc.mem_write(trig + t('script'), b'TT01AB00')
    m.uc.mem_write(trig + t('transitionWalkToX'), pack('<H', inp['twx']))
    m.uc.mem_write(trig + t('transitionWalkToY'), pack('<H', inp['twy']))
    m.uc.mem_write(trig + t('field_88'), pack('<i', inp['f88']))
    m.uc.mem_write(trig + t('field_8C'), pack('<i', inp['f8C']))

    # ---- pick points ------------------------------------------------------
    m.uc.mem_write(pts, b''.join(pack('<hh', x, y) for x, y in inp['pts']))

    # ---- stubs ------------------------------------------------------------
    M = lambda i: M_BASE + i * 0x1000
    m.add_stub({'name': 'BaseCtor', 'kind': 'code', 'addr': a('gai_' + side),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    m.add_stub({'name': 'aiCtor', 'kind': 'code', 'addr': a('ai_' + side),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'SetScript', 'kind': 'code', 'addr': a('ss_' + side),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'AddToArea', 'kind': 'code', 'addr': a('ata_' + side),
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, 0xFF], 'default': {'ret': 1}})
    m.add_stub({'name': 'VarSetName', 'kind': 'code', 'addr': a('nsn_' + side),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'AddKey', 'kind': 'code', 'addr': a('ak_' + side),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'rets': [1]})
    if side == 'ours':
        m.add_stub({'name': 'GetNamedCreatures', 'kind': 'code',
                    'addr': a('ngc_ours'), 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'arg_masks': [0],
                    'rets': [area + named], 'inline_ok': True})
    m.add_stub({'name': 'oidg', 'kind': 'code', 'addr': a('oidg'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0x1111}})
    m.add_stub({'name': 'oids', 'kind': 'code', 'addr': a('oids'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': 0}})
    for nm, key, nn in (('LockC', 'lkC', 2), ('LockL', 'lkL', 1),
                        ('LockU', 'lkU', 0)):
        st = {'name': nm, 'kind': 'code', 'addr': a(key + '_' + side),
              'conv': 'thiscall', 'nargs': nn, 'pop': nn * 4,
              'default': {'ret': 1}, 'inline_ok': True}
        st['arg_masks'] = [0] * (nn + 1)
        m.add_stub(st)
    if side == 'ours':
        m.add_stub({'name': 'LockD', 'kind': 'code', 'addr': a('lkD_ours'),
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    # allocators: shared M(i) script -> identical addresses in shared order.
    # opnew/opdel are exe literals: orig side only (ours compiles its own
    # operator new/delete; its CRT malloc/free imports are stubbed below).
    # Two-pool modeling: the exe's VC6 CString serves temporaries and the
    # m_sScript member from its own MFC fixed-size pools (seeded above) and
    # NEVER touches the opnew script; ours' compat CString allocates through
    # CRT malloc.  Both sides therefore hand their CArray news from the SAME
    # M(i) pages, while ours' three CString allocations are diverted to side
    # pages S(i)=M(21+i) so the ctor's buffer pointers land page-for-page
    # with the exe.  No member value is scripted: each side stores whatever
    # its allocator returned.  The grow set allocates the big CArray buffer
    # at position 3 (before the CString temps), the standard sets after
    # them -- hence the per-set script (stub rets have no size dispatch).
    if side == 'orig':
        m.add_stub({'name': 'opnew', 'kind': 'code', 'addr': a('opn'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'rets': [M(i) for i in range(24)], 'inline_ok': True})
        m.add_stub({'name': 'opdel', 'kind': 'code', 'addr': a('opl'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'action': 'free', 'inline_ok': True})
        m.add_stub({'name': 'emall', 'kind': 'code', 'addr': a('emall'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'rets': [M(i) for i in range(24)], 'inline_ok': True})
        m.add_stub({'name': 'efree', 'kind': 'code', 'addr': a('efree'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'action': 'free', 'inline_ok': True})
    else:
        # ours' allocation order (ledger probe 2026-12-18): M(0), M(1),
        # [grow buffer], tempA, member CStringData, tempB, buf1, buf2.
        # The three compat-CString allocations take side pages so buf1/buf2
        # realign with the exe's opnew pages M(2)/M(3) (grow: M(3)/M(4)).
        grow = inp['maxIdx'] >= inp['arrSize']
        side_pages = [M(21 + i) for i in range(3)]
        mall_rets = [M(0), M(1)]
        if grow:
            mall_rets.append(M(2))
        mall_rets += side_pages
        mall_rets += [M(i) for i in range(3 if grow else 2, 24)]
        m.add_stub({'name': 'mall', 'kind': 'iat', 'addr': a('mall_ours'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'rets': mall_rets, 'inline_ok': True})
        m.add_stub({'name': 'mfree', 'kind': 'iat', 'addr': a('mfree_ours'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [0],
                    'action': 'free', 'inline_ok': True})
        m.add_stub({'name': 'mcpy', 'kind': 'iat', 'addr': a('mcpy_ours'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, 0],
                    'action': 'copy', 'inline_ok': True})
        # ours std::vector grow path (_Copy_memmove_tail) calls the CRT
        # memmove import; the exe VC6 CArray path never does.
        m.add_stub({'name': 'mmov', 'kind': 'iat', 'addr': a('mmov_ours'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'arg_masks': [0, 0, 0], 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'sncpy', 'kind': 'iat', 'addr': a('sncpy_ours'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, 0],
                    'action': 'copy', 'inline_ok': True})
        m.add_stub({'name': 'mset', 'kind': 'iat', 'addr': a('mset_ours'),
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'arg_masks': [0, 0, 0],
                    'action': 'fill', 'inline_ok': True})
    if side == 'orig':
        for nm, key in (('InterlockedIncrement', 'iinc'),
                        ('InterlockedDecrement', 'idec')):
            m.add_stub({'name': nm, 'kind': 'iat', 'addr': a(key),
                        'conv': 'cdecl', 'nargs': 1, 'pop': 4,  # stdcall ABI
                        'arg_masks': [None], 'rets': [1], 'inline_ok': True})
        # exe CRT strlen: CString::operator=(LPCSTR) at 0x7fcc88 measures
        # m_sScript ('TRGSCRIPT', 9 bytes) through it. Orig only -- ours
        # std::strlen is an intrinsic, so no matching ours call exists;
        # inline_ok keeps the asymmetric call out of the compare.  The stub
        # must SCAN the live buffer (machine's 'strlen' action), never a
        # scripted rets value: a scripted 8 here truncates the exe's name
        # copy to 8 bytes and the string lane reads orig b'TRGSCRIP' vs
        # ours b'TRGSCRIPT' (the 2026-12-18 probe that ended the hunt).
        # ABI per the exe: the 0x7FCCB2 call site has NO `add esp,4` after
        # `call [0x84713C]`, so the callee pops its own arg (stdcall) --
        # pop 4.  A cdecl stub here leaks 4 bytes per CString length call
        # and CString::operator= (0x7FCC88) finally `ret`s into the saved
        # ebx slot (the CAIScript pointer) instead of its return address.
        m.add_stub({'name': 'strlen', 'kind': 'iat', 'addr': a('strlen'),
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4, 'arg_masks': [0],
                    'action': 'strlen', 'inline_ok': True})
        # CRT mutex pair used by the MFC fixed-size pool allocator
        # (0x7E729C calls IAT 0x8472CC / 0x8472C8 around the free-list
        # pop).  Orig only: ours compat CString never locks.  inline_ok
        # keeps the asymmetric calls out of the compare; ret 0 suffices.
        # Precedent c477550.py / c4688a0.py.
        m.add_stub({'name': 'EnterCriticalSection', 'addr': 0x8472CC,
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'LeaveCriticalSection', 'addr': 0x8472C8,
                    'kind': 'iat', 'conv': 'stdcall', 'nargs': 1,
                    'pop': 4, 'arg_masks': [None], 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


W = dict(tstop=0, tcast=0, maxPts=6, arrSize=300, grow=8, maxIdx=5,
         nextId=0x1234, delHead=0xFFFF, triggerType=0, cursor=12, flags=0,
         twx=0, twy=0, f88=0, f8C=0, pickStart=0, rL=10, rT=20, rR=110, rB=80,
         pts=[(0, 0), (100, 50), (30, 70)])

SETS = {
    'add-append': dict(W),                                   # fresh slot at maxIdx
    'add-reuse': dict(W, delHead=2),                         # pop deleted entry[2]
    # 500 and not 300: the new id is index 301 over nextId 0x1234 = 0x012D1234,
    # which our image reaches, and the masks take such a value for a pointer.
    'add-grow': dict(W, arrSize=500, maxIdx=500),            # maxIdx==arrSize -> grow
    'dedup': dict(W, pts=[(0, 0), (10, 0), (20, 0)]),        # collinear -> drop middle
    # 2026-12-29 reread: single-drop 'dedup' leaves the whole post-drop
    # regime untested -- a wrong main-write index (cnt instead of
    # cnt-adjust) compares EQUAL there because adjust is still 0 when the
    # write happens and the copy uses cnt-adjust-1.  This set drops twice:
    # all-y-equal arm (0x4CCDB5, the x-arm 'dedup' never reaches), then a
    # second round whose main write runs with adjust=1 (0x4CCD50 dest
    # index) and slope-arm drop (0x4CCDCF) on shifted guard slots.
    # pts: cnt=2 y-arm drop -> b[(0,0),(25,0)] adj=1; cnt=3 b[2]=(30,45)
    # no drop; cnt=4 b[3]=(26,9), slope 1000*(45-9)/(30-26) ==
    # 1000*(0-45)/(25-30) == 9000 -> drop; m_nPolygon 5-2=3.
    'dedup2': dict(W, pts=[(0, 0), (10, 0), (25, 0), (30, 45), (26, 9)]),
    'cursor-magic': dict(W, cursor=30),                      # 30 -> 42
    'back-list': dict(W, triggerType=1),                     # listType = [0x84C50D]
    'back-list-2': dict(W, triggerType=1, twx=5, twy=9),     # walk-to arm
    'flags-200': dict(W, flags=0x200, f88=-3, f8C=17),       # field_628 arm
    # 'no-memory' (nextId=0x7FFF -> AddToArea fails -> delete this) was
    # dropped 2026-12-18: the ORIG side dies mid-set at 0x7fcb09 -- the exe's
    # NATIVE pool free path (read [ecx+8] of a CStringData block) -- because
    # the stubbed opdel/efree ('action':'free') never maintain the seeded MFC
    # pool free-lists the way the real operator delete does.  Harness/stub
    # topology artifact, not a ctor divergence (ours completes the same
    # input).  See task-108-report.md "Needs a ruling" for the arm's status.
}
