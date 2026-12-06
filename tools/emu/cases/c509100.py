"""0x509100 CMessage51::MarshalMessage(BYTE** pData, DWORD* dwSize).

    UTIL_ASSERT(pData && dwSize);                      (never fires)
    do { rc = GetShare(m_targetId, 0, &pObject, -1); }
    while (rc == SHARED(4) || rc == DENIED(5));
    if (rc != SUCCESS(0)) { *dwSize = 0; return; }     (0x509673, no ReleaseShare)
    player = pObject->m_remotePlayerID;                (pobj+0x62 / ours +0x6C)
    remoteId = pObject->m_remoteObjectID;              (pobj+0x66 / ours +0x70)
    pRequest = m_pSearchRequest;                       (this+0x14)
    if (pRequest) { area = pObject->m_pArea;           (pobj+0x12 / ours +0x14)
        CResRef tmp = area->m_resRef;                  (area+0x1F0 both sides --
            ours' CGameArea was aligned to the exe stride; doc-only, ours
            never derefs the area)
        exe: ctor 0x78A960 + operator= 0x78AC30 into a stack temp -- runs
            NATIVE, stack writes dropped; ours copies without a call token,
            parity waiver w121-msg2)
        tmp.CopyToString(&sArea);                      (0x78A9F0; exe `this` is
            the stack temp, ours' is area+0x1E4 -- location drift, inline_ok;
            the name bytes+len the body observes come from the stub's rdata)
        nameLen = (BYTE)*(sArea-8); }
    ReleaseShare(m_targetId, 0, -1);                   (0x509257)
    *dwSize = pRequest ? (len + 0x54 + 8*(m_nPartyIds + m_nTargetIds
                                       + m_nTargetPoints))    (0x509228)
                       : 0x12;
    UTIL_ASSERT(*dwSize <= STATICBUFFERSIZE);          (never fires here)
    wire[0] = player; wire[4] = remoteId;              (memcpy ours)
    wire[8] = m_frontList;                             (this+0x18)
    wire[9] = (pRequest != NULL);
    if (!pRequest) wire[0xA] = m_ptTarget.x;           (this+0xC; 8 bytes)
    else {
        wire[0xA] = m_sourceSide;                      (req+0x06 / +0x08)
        wire[0xB] = m_nPartyIds;  wire[0xC] = m_nTargetIds;
        wire[0xD] = m_nTargetPoints;                   (req+7/8/9 / 9/A/B)
        *(int*)(wire+0xE) = m_removeSelf;              (req+0x0A / +0x0C)
        wire[0x12] = m_frontList;                      (req+0x0E / +0x10)
        wire[0x13] = nameLen;
        memcpy(wire+0x14, sArea.GetBuffer(len), len);  (vanilla inline
            dword+byte loops; ours GetBuffer + imported memcpy)
        memcpy(wire+0x24, m_terrainTable, 16);         (req+0x14 / +0x18)
        *(int*)(wire+0x34) = m_pathSmooth;             (req+0x24 / +0x28)
        *(int*)(wire+0x38) = m_collisionSearch;        (req+0x02 / +0x04)
        wire[0x3C] = m_collisionDelay;                 (req+0x01, BYTE)
        *(int*)(wire+0x3D) = m_exclusiveTargetPoints;  (req+0x28 / +0x2C)
        writePair(m_sourceId, m_sourceId):             (pair = 8 bytes at
            GetShare(id) hit -> wire = pobj ids + ReleaseShare(releaseId);
            miss -> (0, -1), no ReleaseShare; loop on 4/5)
        memcpy sourcePt (req+0x30 / +0x34, 8 bytes).  Cursor walk from
            0x14+len: terrain 16 -> 0x24+len, pathSmooth 4 -> 0x28+len,
            collisionSearch 4 -> 0x2C+len, delay 1 -> 0x2D+len, exclusive
            4 -> 0x31+len, source pair 8 -> 0x39+len, sourcePt 8 ->
            0x41+len, n1 party pairs (GetShare each), n2 target pairs
            (GetShare each), n3 raw 8-byte POINTs (no GetShare), then 5
            LONGs (minNodes maxNodes minNodesBack maxNodesBack m_bBump,
            req+0x44..0x54 / +0x48..0x58) = 0x14.  Final cursor =
            len + 0x41 + 0x14 + 8*(n1+n2+n3) = len + 0x55 + 8*counts,
            which is the count ours stores -- one MORE than the exe's
            formula. }
    UTIL_ASSERT(cnt == *dwSize);                       (0x5096E1)

KNOWN-DIVERGENCE (all four search sets, kept in the SETS on purpose): the
exe's size formula stores len+0x54+8*counts (0x509228) but the body writes
len+0x55+8*counts bytes -- the area name starts after the two bytes at
0x12/0x13, so 0x54 misses the nameLen byte.  The closing assert therefore
compares the true cursor against a count one byte short and ALWAYS fires
in the search arm: the exe run terminates in UtilAssert(0x780C00, noreturn,
"cnt == dwSize") while ours -- which reports the count it actually writes
(src/CMessage.cpp:18497 NOTE, port decision so the codec is testable) --
completes and destructs the CString.  One side terminating and the other
returning is a permanent DIFF (machine.py run_case).  Recorded, NOT copied
(copying the short formula would make ours write an unaccounted byte),
NOT masked.  The arm is dead in the game either way: nothing constructs
CMessage51 for sending -- 0x4EE020 is the dispatcher's construction site
(evidence 509100.md, parity waiver w121-msg2) -- and the point/miss arms
(exercised by set1/set2/set3/set8) pass the same assert because 0x12 is
exact.

KNOWN-DIVERGENCE (defect kept verbatim, NOT a diff): the source pair at
0x5093A8 SHARES request+0x2C but 0x509405 RELEASES this->m_sourceId
(never shared -- the request's share leaks).  Ours keeps it verbatim
(writePair(pRequest->m_sourceId, m_sourceId), src/CMessage.cpp:18571
NOTE): the recorded ReleaseShare arg is this->m_sourceId on BOTH sides,
so the stub args compare equal; the defect is in which id leaks, visible
only to the array, which is stubbed.

Per-side offsets (exe column vanilla; ours column = 2026-12-03 probe,
superseded -- _geo live-reads the build PDB, and ours' CSearchRequest
was since aligned to the exe stride so its ours offsets == exe):
CSearchRequest exe / ours -- m_collisionSearch +2/+4, m_sourceSide
+6/+8, counts +7/8/9 vs +9/A/B, m_removeSelf +0xA/+0xC, m_frontList
+0xE/+0x10, m_terrainTable +0x14/+0x18, m_pathSmooth +0x24/+0x28,
m_exclusiveTargetPoints +0x28/+0x2C, m_sourceId +0x2C/+0x30, m_sourcePt
+0x30/+0x34, m_partyIds/m_targetIds/m_targetPoints +0x38/3C/40 vs
+0x3C/40/44, trailing LONGs +0x44..0x54 vs +0x48..0x58 -- seeded per
side, values identical.  CGameObject::m_pArea exe +0x12 / ours +0x14;
CGameArea::m_resRef exe +0x1F0 / ours +0x1E4 (the exe's native resref
copy reads there; ours never derefs the area -- stub-driven).  The
chitin->game->array chain: exe inlines 0x8CF6DC -> +0x1C54 -> +0x372C;
ours inlines through its own globals and offsets (same codegen shape as
c4fae00).  Every ours-side offset above is read live from the build PDB
(c467a80 pattern, _geo below): the hard-coded 2026-12-03 values rotted
by 2026-12-06 (m_pObjectGame 0x17ec->0x1c54, m_cObjectArray
0x3690->0x36dc) and ours' CSearchRequest / CGameArea were aligned to the
exe stride (ours offsets now == exe, m_resRef 0x1e4->0x1f0).

Returns 'void' -- `virtual void MarshalMessage(BYTE**, DWORD*)`
(src/CMessage.h): EAX is not part of the contract.

MEASURED (oracle emu, 2026-12-06): 4 EQUAL + the four documented search
DIFFs above (2026-12-06 layout rot had made the point sets DIFF too;
live-PDB reads restored them); see docs/evidence/509100.md.
"""

import struct
from pathlib import Path

# Per-side offsets.  Exe column: vanilla literals (never rot).  Ours
# column is the stale 2026-12-03 measurement, kept as history only --
# _geo() below replaces it with live PDB reads at case-build time.
CHITIN_GAME = {'orig': 0x1C54, 'ours': 0x17EC}   # -> CInfGame*
GAME_ARRAY = {'orig': 0x372C, 'ours': 0x3690}    # embedded array offset
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x6C}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x70}
POBJ_AREA = {'orig': 0x12, 'ours': 0x14}         # CGameObject::m_pArea
AREA_RESREF = {'orig': 0x1F0, 'ours': 0x1E4}     # CGameArea::m_resRef
# CSearchRequest interior offsets, exe / ours (docstring table)
REQ = {
    'm_collisionDelay': {'orig': 0x01, 'ours': 0x01},
    'm_collisionSearch': {'orig': 0x02, 'ours': 0x04},
    'm_sourceSide': {'orig': 0x06, 'ours': 0x08},
    'm_nPartyIds': {'orig': 0x07, 'ours': 0x09},
    'm_nTargetIds': {'orig': 0x08, 'ours': 0x0A},
    'm_nTargetPoints': {'orig': 0x09, 'ours': 0x0B},
    'm_removeSelf': {'orig': 0x0A, 'ours': 0x0C},
    'm_frontList': {'orig': 0x0E, 'ours': 0x10},
    'm_terrainTable': {'orig': 0x14, 'ours': 0x18},
    'm_pathSmooth': {'orig': 0x24, 'ours': 0x28},
    'm_exclusiveTargetPoints': {'orig': 0x28, 'ours': 0x2C},
    'm_sourceId': {'orig': 0x2C, 'ours': 0x30},
    'm_sourcePt': {'orig': 0x30, 'ours': 0x34},
    'm_partyIds': {'orig': 0x38, 'ours': 0x3C},
    'm_targetIds': {'orig': 0x3C, 'ours': 0x40},
    'm_targetPoints': {'orig': 0x40, 'ours': 0x44},
    'm_minNodes': {'orig': 0x44, 'ours': 0x48},
    'm_maxNodes': {'orig': 0x48, 'ours': 0x4C},
    'm_minNodesBack': {'orig': 0x4C, 'ours': 0x50},
    'm_maxNodesBack': {'orig': 0x50, 'ours': 0x54},
    'm_bBump': {'orig': 0x54, 'ours': 0x58},
}

_GEO = {}


def _geo(side, pe):
    """Per-side offsets for build(): the exe side comes from the literal
    tables above (vanilla, never rot); the ours side is read live from the
    build PDB at case-build time (c467a80 pattern) -- the hard-coded
    2026-12-03 ours values rotted by 2026-12-06 (CBaldurChitin::
    m_pObjectGame 0x17ec->0x1c54, CInfGame::m_cObjectArray 0x3690->0x36dc)
    and ours' CSearchRequest / CGameArea were aligned to the exe stride
    (ours offsets now == exe, e.g. m_resRef 0x1e4->0x1f0)."""
    if side in _GEO:
        return _GEO[side]
    if side == 'orig':
        _GEO[side] = {'chitin': CHITIN_GAME['orig'],
                      'array': GAME_ARRAY['orig'],
                      'player': POBJ_PLAYER['orig'],
                      'object': POBJ_OBJECT['orig'],
                      'area': POBJ_AREA['orig'],
                      'resref': AREA_RESREF['orig'],
                      'req': {k: v['orig'] for k, v in REQ.items()}}
        return _GEO[side]
    import layout
    pdb = Path(pe.path).with_suffix('.pdb')
    req = layout.our_offsets(pdb, 'CSearchRequest')
    cg = layout.our_offsets(pdb, 'CGameObject')
    _GEO[side] = {'chitin': layout.our_offsets(
                      pdb, 'CBaldurChitin')['m_pObjectGame'][0],
                  'array': layout.our_offsets(
                      pdb, 'CInfGame')['m_cObjectArray'][0],
                  'player': cg['m_remotePlayerID'][0],
                  'object': cg['m_remoteObjectID'][0],
                  'area': cg['m_pArea'][0],
                  'resref': layout.our_offsets(
                      pdb, 'CGameArea')['m_resRef'][0],
                  'req': {k: req[k][0] for k in REQ}}
    return _GEO[side]

CASE = {
    'name': 'CMessage51::MarshalMessage',
    'short': 'CMessage51::Marshal',
    'exe': 0x509100,
    'ours': 'CMessage51::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage51',
    'this_size': 0x1C,                      # identical layouts both sides
    'members': ('m_targetId', 'm_sourceId', 'm_ptTarget', 'm_pSearchRequest',
                'm_frontList'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'copytostring_orig': 0x78A9F0,
              'copytostring_ours': ('map',
                                    '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
              'getbuffer_orig': 0x7FCFFE,
              'getbuffer_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
              'ctor_ours': ('map', '??0CString@@QAE@XZ'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
              # our rebuild imports memcpy; vanilla inlines the copies.
              'memcpyiat_ours': ('import', 'memcpy'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    g = _geo(side, pe)          # ours PDB only reachable in the ours build
    rl = len(inp['name'])
    n1, n2, n3 = inp['n1'], inp['n2'], inp['n3']
    wire_need = 8 + rl + 0x55 + 8 * (n1 + n2 + n3)
    this = blk_alloc(0x1C)
    ppdata = blk_alloc(max(0x100, wire_need + 8))   # wire at +8
    dwsize = blk_alloc(4)
    chitin = blk_alloc(max(0x1C58, g['chitin'] + 8))
    game = blk_alloc(0x3900)                 # one base, carved per side
    pobj = blk_alloc(0x78)
    area = blk_alloc(0x200)                  # exe's native resref copy reads
    req = blk_alloc(0x68)                    # ours sizeof 0x64
    party = blk_alloc(max(4, 4 * n1))
    targ = blk_alloc(max(4, 4 * n2))
    pts = blk_alloc(max(8, 8 * n3))
    rblk = blk_alloc(8 + rl + 4)             # fake CString data: len at -8
    rdata = rblk + 8
    game_side = game + (GAME_ARRAY['orig'] - g['array']
                        if side == 'ours' else 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('ppData', ppdata, max(0x100, wire_need + 8), 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    off = ctx['off'][side]
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceId'], struct.pack('<i', inp['sourceIdMsg']))
    m.uc.mem_write(this + off['m_ptTarget'],
                   struct.pack('<ii', inp['ptX'], inp['ptY']))
    m.set_this(off['m_pSearchRequest'],
               struct.pack('<I', req if inp['search'] else 0))
    m.set_this(off['m_frontList'], struct.pack('<B', inp['frontList']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + g['chitin'], struct.pack('<I', game_side))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(pobj + g['player'], struct.pack('<i', inp['playerId']))
    m.uc.mem_write(pobj + g['object'], struct.pack('<i', inp['objectId']))
    m.uc.mem_write(pobj + g['area'], struct.pack('<I', area))
    # the request block, seeded per side at the per-side offsets
    for i in range(16):
        m.uc.mem_write(req + g['req']['m_terrainTable'] + i,
                       bytes([0xA0 + i]))
    for k, fmt, val in (('m_collisionDelay', '<B', inp['delay']),
                        ('m_sourceSide', '<B', 2),
                        ('m_nPartyIds', '<B', n1),
                        ('m_nTargetIds', '<B', n2),
                        ('m_nTargetPoints', '<B', n3),
                        ('m_frontList', '<B', 5)):
        m.uc.mem_write(req + g['req'][k], struct.pack(fmt, val))
    for k, val in (('m_collisionSearch', 1), ('m_removeSelf', 1),
                   ('m_pathSmooth', 1), ('m_exclusiveTargetPoints', 1),
                   ('m_sourceId', inp['reqSourceId']),
                   ('m_minNodes', 0x01020304), ('m_maxNodes', 0x05060708),
                   ('m_minNodesBack', -1), ('m_maxNodesBack', -2),
                   ('m_bBump', 3)):
        m.uc.mem_write(req + g['req'][k], struct.pack('<i', val))
    m.uc.mem_write(req + g['req']['m_sourcePt'],
                   struct.pack('<ii', 11, 22))
    m.uc.mem_write(req + g['req']['m_partyIds'], struct.pack('<I', party))
    m.uc.mem_write(req + g['req']['m_targetIds'], struct.pack('<I', targ))
    m.uc.mem_write(req + g['req']['m_targetPoints'], struct.pack('<I', pts))
    for i, v in enumerate(inp['party'][:n1]):
        m.uc.mem_write(party + 4 * i, struct.pack('<i', v))
    for i, v in enumerate(inp['targs'][:n2]):
        m.uc.mem_write(targ + 4 * i, struct.pack('<i', v))
    for i, (x, y) in enumerate(inp['points'][:n3]):
        m.uc.mem_write(pts + 8 * i, struct.pack('<ii', x, y))
    m.uc.mem_write(rblk, struct.pack('<I', rl))
    m.uc.mem_write(rdata, inp['name'])

    # GetShare call order: target, source, party x n1, targets x n2 (points
    # loop shares nothing).  Both sides consume the same sequence; search
    # sets never reach a divergence point before the exe's assert.
    hit = {'writes': [(2, [pobj])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit if inp['hit'] else {'ret': 2},
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    rets = []
    if inp.get('retry'):
        rets = [5, 0]                       # top-level DENIED once, then hit
    elif inp['search'] and inp.get('srcRetry'):
        rets = [0, 5, 0] + [0] * (n1 + n2)  # source pair retries once
    elif inp['search'] and inp.get('partyMiss'):
        rets = [0, 0, 2] + [0] * (n1 - 1 + n2)   # party[0] misses
    if rets:
        gs['rets'] = rets
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CResRef::CopyToString', 'kind': 'code',
                'addr': addrs['copytostring_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'writes': [(0, [rdata])], 'ret': 0},
                'inline_ok': True})   # exe `this` is the stack temp CResRef,
                                      # ours' is area->m_resRef (docstring)
    m.add_stub({'name': 'CString::GetBuffer', 'kind': 'code',
                'addr': addrs['getbuffer_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': rdata}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})
    if side == 'ours':
        # vanilla inlines the local CString's default construction.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # vanilla inlines every copy (dword+byte loops); ours imports
        # memcpy through the vcruntime140 IAT.  The copy action still
        # performs the real copy, so the wire writes compare.
        m.add_stub({'name': 'memcpy', 'kind': 'iat', 'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # point arm: *dwSize = 0x12 exactly (header 0xA + 8 point bytes)
    'set1-point-hit': dict(targetId=0x1234, sourceIdMsg=0x5678,
                           playerId=0xAAAA, objectId=0x3333,
                           ptX=100, ptY=-200, frontList=1,
                           hit=True, search=False, retry=False,
                           n1=0, n2=0, n3=0, party=(), targs=(), points=(),
                           reqSourceId=0x111, name=b'AR1000', delay=3),
    # miss: *dwSize = 0, immediate return, no ReleaseShare / wire writes
    'set2-miss': dict(targetId=0x1234, sourceIdMsg=0x5678,
                      playerId=0xBEEF, objectId=-700,
                      ptX=1, ptY=2, frontList=0,
                      hit=False, search=False, retry=False,
                      n1=0, n2=0, n3=0, party=(), targs=(), points=(),
                      reqSourceId=0x111, name=b'AR1000', delay=3),
    # top-level DENIED once then SUCCESS, point arm
    'set3-retry-denied': dict(targetId=-2, sourceIdMsg=0x5678,
                              playerId=0x7FFFFFFF, objectId=-0x80000000,
                              ptX=-1, ptY=0, frontList=0xFF,
                              hit=True, search=False, retry=True,
                              n1=0, n2=0, n3=0, party=(), targs=(), points=(),
                              reqSourceId=0x111, name=b'AR1000', delay=3),
    # point boundary: zero ids, zero point, frontList 0
    'set8-point-zero': dict(targetId=0, sourceIdMsg=0,
                            playerId=0, objectId=-1,
                            ptX=0, ptY=0, frontList=0,
                            hit=True, search=False, retry=False,
                            n1=0, n2=0, n3=0, party=(), targs=(), points=(),
                            reqSourceId=0, name=b'AR1000', delay=0),
    # KNOWN-DIVERGENCE (docstring): exe's 0x54 size formula fires the
    # closing assert (noreturn) while ours completes -- permanent DIFF.
    'set4-search-hit': dict(targetId=0x1234, sourceIdMsg=0x5678,
                            playerId=0xAAAA, objectId=0x3333,
                            ptX=0, ptY=0, frontList=1,
                            hit=True, search=True, retry=False,
                            n1=1, n2=1, n3=1, party=(0x111,), targs=(0x333,),
                            points=((7, 8),), reqSourceId=0x222,
                            name=b'AR3000', delay=3),
    # source pair DENIED once then hit (writePair retry arm); still DIFF
    'set5-search-src-retry': dict(targetId=0x1234, sourceIdMsg=0x5678,
                                  playerId=0xAAAA, objectId=0x3333,
                                  ptX=0, ptY=0, frontList=1,
                                  hit=True, search=True, retry=False,
                                  srcRetry=1,
                                  n1=1, n2=1, n3=1, party=(0x111,),
                                  targs=(0x333,), points=((7, 8),),
                                  reqSourceId=0x222, name=b'AR3000', delay=3),
    # party[0] GetShare miss -> pair (0, -1), no ReleaseShare; still DIFF
    'set6-search-party-miss': dict(targetId=0x1234, sourceIdMsg=0x5678,
                                   playerId=0xAAAA, objectId=0x3333,
                                   ptX=0, ptY=0, frontList=1,
                                   hit=True, search=True, retry=False,
                                   partyMiss=1,
                                   n1=1, n2=1, n3=0, party=(0x111,),
                                   targs=(0x333,), points=(),
                                   reqSourceId=0x222, name=b'AR3000', delay=3),
    # empty area name (len 0 edge of the name copy); still DIFF
    'set7-search-empty-name': dict(targetId=0x1234, sourceIdMsg=0x5678,
                                   playerId=0xAAAA, objectId=0x3333,
                                   ptX=0, ptY=0, frontList=1,
                                   hit=True, search=True, retry=False,
                                   n1=0, n2=0, n3=0, party=(), targs=(),
                                   points=(), reqSourceId=0x222,
                                   name=b'', delay=3),
}
