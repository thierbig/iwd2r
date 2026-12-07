"""0x503E60 CMessage112::Run().

Shape (exe 0x503E60-0x504067; sibling of MarshalMessage 0x503AA0):

    CSound cSound;                    ctor 0x7A8BB0 inlined at 0x503e80 onto
        a stack local (NATIVE both sides: plants CSound::m_pSoundMixer
        [0x9060EC] = g_pChitin + 0x3C8 -- image lane compares that static).
    cSound.SetResRef(m_cResSound, TRUE, TRUE)   -- the exe inlines the
        CResHelper swap at 0x503e85-0x503f53: fresh-temp resref-equal
        early-out (0x503ea3 je); stale-pRes CancelRequest 0x77E370 gate
        (pRes != NULL && cResRef != "" && bLoading); m_cResSound == ""
        op== 0x78ABB0 -> pRes = NULL + cResRef = empty (0x78AD40); else
        GetResObject 0x786DF0 on [0x8CF6D8]+0x542 (nType 4, warn 1) ->
        NULL: pRes = NULL + empty, else pRes = blob, bLoading = 1,
        Request 0x77E610, cResRef op= 0x78AC30.  Ours: the CResHelper
        header-inline SetResRef (src/CRes.h) compiled into Run -- NATIVE.
    if (cSound.m_nLooping == 0) cSound.SetFireForget(TRUE)   -- 0x503f55:
        NOTHING writes the stack CSound's m_nLooping between ctor and
        check, so the != arm (0x503f5b) is data-unreachable and
        SetFireForget 0x7A8F60 ALWAYS runs -- NATIVE both sides, records
        nothing; the dtor looping arms are pinned by tests/test_sound.cpp.
    do { rc = GetShare(m_targetId, THREAD_ASYNCH, &pObject, INFINITE); }
        while (rc == SHARED || rc == DENIED)   -- GetShare 0x599A50 on
        g_pBaldurChitin -> +0x1C54 game -> +0x372C array (stubbed;
        THREAD_ASYNCH byte [0x851873] = 0 both sides; the stub writes the
        shared CGameObject* through stack slot 2 = &pObject).
    rc == SUCCESS  (0x503fbd): SetChannel(m_nChannel, pObject->GetArea())
        [0x7AA4B0, stubbed; exe reads m_pArea at [out+0x12], ours at
        +0x14 live], Play(m_x, m_y, 0, FALSE) [0x7A9DB0, stubbed],
        ReleaseShare 0x599E70.
    rc != SUCCESS  (0x504011): SetChannel(2, game_areas[byte
        [game+0x37E0]]) + Play(FALSE) -- exe table byte 0x37E0 / dwords
        0x37E2, ours at live offsets behind game_pad, planted with the
        SAME values; no ReleaseShare.
    ~CSound 0x7A8E20 at 0x504052 (NATIVE): mixer uninitialized +
        m_nLooping == 0 -> NO mixer call and NO ExclusiveStop (f2d64febd
        made ours match); resref tail CancelRequest 0x77E370 THEN
        ReleaseResObject 0x787CE0 when the resref was loaded.

Evidence 503E60.md.  CResRef ops, CSound ctor/dtor, SetFireForget,
GetArea and GetVisibleArea run NATIVE on both sides (unstubbed natives
record nothing; their writes are stack writes, dropped).

Seams: g2.plant_g2 dual-plants chitin -> CInfGame -> +0x372C array
(inp['tstop']/inp['tcast'] planted 0 -- this function has NO time-stop
gate); the same chitin blob is ALSO written to g_pChitin because the
exe's CDimm chain AND the CSound ctor/dtor mixer static both go through
g_pChitin while GetShare goes through g_pBaldurChitin.  game_pad
(0x372C - ours m_cObjectArray) makes ours' outlined GetObjectGame/
GetObjectArray land on game + 0x372C exactly like the exe's inline lea.

this is allocated 0x40: the exe object ends at 0x1E (m_y+4), ours at 0x20
(m_x/m_y aligned to 0x18/0x1C); Run only READS this, so one shared 0x40
base covers both.  Returns 'void'.

Kept divergences (documented, masked): none expected.  If a set DIFs,
suspect ours' SetResRef arm order or the GetShare &out slot first.

SETS cover:
  success      loaded resref, GetShare SUCCESS first try: GetResObject ->
               Request -> SetChannel(m_nChannel, area1) -> Play(x, y) ->
               ReleaseShare, and the loaded dtor tail CancelRequest +
               ReleaseResObject (end-to-end check of the f2d64febd dtor
               fix on the success path).
  empty-resref m_cResSound all-zero == the fresh temp's cResRef: the whole
               SetResRef swap is skipped (no GetResObject/Request),
               success arm still runs, dtor inert (pRes stays NULL).
  load-miss    GetResObject returns NULL: cResRef reset empty, NO Request,
               success arm still runs, dtor inert.
  share-retry  SHARED(4) then DENIED(5) then SUCCESS: three GetShare
               recordings, one success arm.
  share-fail   GetShare DELETED(2), vis = 1: fail arm SetChannel(2,
               area2) + Play(FALSE), NO ReleaseShare, but the resref WAS
               loaded so the dtor still CancelRequest + ReleaseResObject.
  edges        8-char resref (CResRef boundary), channel byte 0, x = -1,
               y = INT_MIN, id = -1, vis = 1 -> area2.
"""
import struct
from pathlib import Path

THIS_SIZE = 0x40
VIS_AREA_ORIG = 0x37E0        # exe 0x50401f: mov cl, byte [eax+0x37e0]
GAME_AREAS_ORIG = 0x37E2      # exe 0x504025: mov eax,[eax+ecx*4+0x37e2]
PAOBJ_AREA_ORIG = 0x12        # exe 0x503fc1: mov eax,[eax+0x12]
MIXER_STATIC_ORIG = 0x9060EC  # CSound::m_pSoundMixer

CASE = {
    'name': 'CMessage112::Run',
    'short': 'CMessage112::Run',
    'exe': 0x503E60,
    'ours': 'CMessage112::Run',
    'convention': 'thiscall',
    'this_class': 'CMessage112',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_sourceId', 'm_cResSound',
                'm_nChannel', 'm_x', 'm_y'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (GetShare chain)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gchitin_orig': 0x8CF6D8,  # g_pChitin (CDimm chain + mixer static)
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'request_orig': 0x77E610,
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancelreq_orig': 0x77E370,
        'cancelreq_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'relres_orig': 0x787CE0,
        'relres_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'getshare_orig': 0x599A50,
        'getshare_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'relshare_orig': 0x599E70,
        'relshare_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'setchan_orig': 0x7AA4B0,
        'setchan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'playpos_orig': 0x7A9DB0,
        'playpos_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'playbool_orig': 0x7A9B10,
        'playbool_ours': ('map', '?Play@CSound@@QAEHH@Z'),
    },
    'image': [{
        'name': 'csound-mixer-static',
        'orig': MIXER_STATIC_ORIG,
        'ours': ('map', '?m_pSoundMixer@CSound@@2PAVCSoundMixer@@A'),
        'size': 4,
    }],
    'returns': 'void',
}

W = dict(resref=b"SND001\0\0", load=True, share=(), id=0x1234, ch=3,
         x=100, y=-200, vis=0, tstop=0, tcast=0)

SETS = {
    # GetResObject hits, Request fires, shared object's area plays, share
    # released, loaded dtor tail runs CancelRequest + ReleaseResObject.
    'success': dict(W),
    # SetResRef's equal-compare early-out (0x503ea3): fresh temp's cResRef
    # is 8 zero bytes (CResRef() memsets; exe empty literal 0x8C5CF8 reads
    # 00*8), so the whole swap is skipped and the dtor stays inert.
    'empty-resref': dict(W, resref=b"\0" * 8),
    # GetResObject NULL (0x503f18 jne not taken): cResRef reset empty, no
    # Request, success arm still plays, dtor inert.
    'load-miss': dict(W, load=False),
    # 0x503fa1/0x503fae retry loop: SHARED(4) then DENIED(5) then the
    # default SUCCESS -- three GetShare recordings, one success arm.
    'share-retry': dict(W, share=(4, 5)),
    # 0x503fbb jne taken: fail arm plays game_areas[vis] = area2 on
    # channel 2 with Play(FALSE), no ReleaseShare; the resref WAS loaded
    # so the dtor tail still CancelRequest + ReleaseResObject.
    'share-fail': dict(W, share=(2,), vis=1),
    # Boundaries: full 8-char resref, channel byte 0, INT_MIN/INT_MIN+...,
    # id -1; vis=1 selects table entry 1.
    'edges': dict(W, id=0xFFFFFFFF, ch=0, x=-1, y=-2**31,
                  resref=b"ABCDEFGH", vis=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
        vis_area = layout.our_offsets(pdb, 'CInfGame')['m_visibleArea'][0]
        game_areas = layout.our_offsets(pdb, 'CInfGame')['m_gameAreas'][0]
        parea = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
    else:
        g2offs = None
        vis_area, game_areas, parea = VIS_AREA_ORIG, GAME_AREAS_ORIG, PAOBJ_AREA_ORIG
        assert PAOBJ_AREA_ORIG == 0x12   # 0x503fc1: mov eax,[eax+0x12]

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    share = blk_alloc(0x40)   # shared CGameObject; only m_pArea is read
    cres = blk_alloc(0x40)    # CRes* handed around, never dereferenced
    area1 = blk_alloc(0x40)   # address-only sentinels
    area2 = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)   # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    off = ctx['off'][side]
    if side == 'orig':
        # frozen listing offsets (0x503e85-0x50403d)
        assert off['m_targetId'] == 4
        assert off['m_cResSound'] == 0xC
        assert off['m_nChannel'] == 0x14
        assert off['m_x'] == 0x16
        assert off['m_y'] == 0x1A
    m.set_this(off['m_targetId'], struct.pack('<I', inp['id']))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0xFEEDFACE))  # never read
    m.set_this(off['m_cResSound'], inp['resref'].ljust(8, b'\0'))
    m.set_this(off['m_nChannel'], struct.pack('<B', inp['ch']))
    m.set_this(off['m_x'], struct.pack('<i', inp['x']))
    m.set_this(off['m_y'], struct.pack('<i', inp['y']))

    # chitin -> CInfGame -> +0x372C array on both sides (tstop/tcast are
    # planted 0; 0x503E60 has no time-stop gate).
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)
    # Fail-arm visible-area table: exe byte[game+0x37E0] index, dword
    # table at game+0x37E2; ours at live offsets behind game_pad.  Same
    # values, different offsets -- aux 'other' region, exempt.  The vis
    # byte goes FIRST: the exe table starts 2 bytes after it.
    m.uc.mem_write(game + game_pad + vis_area, struct.pack('<B', inp['vis']))
    m.uc.mem_write(game + game_pad + game_areas, struct.pack('<I', area1))
    m.uc.mem_write(game + game_pad + game_areas + 4, struct.pack('<I', area2))
    # The shared object's area pointer: exe [out+0x12] / ours [out+0x14].
    # Build-time plant, never written at run time -- invisible to the
    # state compare (c503aa0 POBJ_PLAYER precedent).
    m.uc.mem_write(share + parea, struct.pack('<I', area1))
    # CSound ctor/dtor + CDimm chain read g_pChitin; GetShare reads
    # g_pBaldurChitin -- one chitin blob serves both (c503aa0 pattern).
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    hit = {'writes': [(2, [share])], 'ret': 0}   # stack slot 2 = &pObject
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'default': hit,
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp['share']:
        gs['rets'] = list(inp['share'])   # SHARED/DENIED/DELETED scripting
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['relshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    # raw args: this, &cNewResRef (per-side), nType (4), bWarningIfMissing (1)
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['getres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'default': {'ret': cres if inp['load'] else 0},
                'arg_masks': [None, 0, None, None]})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancelreq_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::ReleaseResObject', 'kind': 'code',
                'addr': addrs['relres_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setchan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                'arg_masks': [None, 0xFF, None]})   # BYTE channel
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['playpos_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::Play(bool)', 'kind': 'code',
                'addr': addrs['playbool_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
