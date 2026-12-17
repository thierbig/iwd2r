"""emu case 0x533AE0 CProjectileSprayCell::AddVisualToArea (ours 0x6d9c80).

AddVisualToArea(CGameArea*, const CPoint&, LONG) is the spray-cell
sound (re)arm: store pArea, join the object array (Add(&m_id, this,
-1); SUCCESS gate -> deleting dtor on failure), AddToArea(pArea, pt,
height, listType), Stop(m_sound), then the SetResRef-inlined tail:
fire(")=="" exits; fire!=stored releases the old request (pRes &&
stored!="" && bLoading -> CancelRequest), and reloads via GetResObject
(fire, 4, 1) -- miss: pRes=0 + op=(pchar) stored="" (fold+pad); hit:
pRes=pRes, bLoading=1, Request, op=(CResRef&) stored=fire -- finally
loop!=0 -> SetLoopingFlag(1), SetChannel(0xf, pArea),
Play(m_pos.x, m_pos.y, 0, 0).

Expected verdict: EQUAL or EQUAL(state,layout) on every set.  'returns'
is 'void'; the observed channel is the stub/watch call stream plus the
this-object state (m_pArea, pRes, bLoading, stored cResRef bytes,
bridged by the class field map).

Waivers (all listing-verified under /tmp/task97-nsb9f):

 1. Shared-pointer folding: every pointer handed to a stubbed callee
    lives in the STACK region and normalizes to the generic 'STACK*'
    -- G/OA0/DIMM/H(pRes hit)/H2(pRes release) and the derived
    receivers (exe derives the Add receiver through real code
    [0x8cf6dc]->G->[G+0x1c54]->OA0->+0x372c; ours through two stubbed
    getters rets G/OA0).  Receivers are compared UNMASKED; equality
    rests on the stack fold.  Seeded stack bytes are execution inputs
    only (snapshots predate seeding; stack writes are dropped by the
    verdict).

 2. Masked args neutralize layout/fixture drift, never behavior:
    Add's &m_id (exe +0x5c vs ours +0x64, PDB-asserted) -> 0; the four
    CSound stubs' m_sound receiver (+0xee vs +0x10c) -> 0;
    GetResObject's &resref (exe &localA stack copy vs ours &fire
    field +0x170) -> 0; op='s recv (+0xfa vs +0x118) and src (exe
    'STACK*' local / "" literal 0x8c5cf8 vs ours field / "" literal
    0xc434cb) -> 0.  VALUES that drive branches (height, listType,
    m_pos for Play) stay unmasked.

 3. Ours-only stubs GetObjectGame/GetObjectArray are inline_ok=True
    (the exe inlines the same derivation); they are filtered from
    calls_eq -- the Add receiver equality carries the check.  The
    SUCCESS gate byte (exe [0x85186c] / ours [0xc528e8]) and the
    listType byte (exe [0x84c50c] / ours [0xc52488]) are real image
    0x00 on both sides (pefile-verified) -- no seed, real reads.

 4. Native compare watches run the REAL compare functions on both
    sides (branch outcomes come from the seeded resref bytes), with
    inline_ok=True because the call streams differ: exe compares
    fire-vs-stored INLINE as two dword reads (0x533b8f/0x533ba3) where
    ours calls op!=(CResRef const&), and exe gates the empty-reload
    with op==(char const*) where ours reuses op!=(char const*).  Both
    comparisons are byte-exact (no folding) on both sides -- the
    'fold-mismatch' set pins that agreement.

 5. COMPARED op= watches (inline_ok=False) run native too: sret slots
    are stack (dropped), the memcpy/memset+fold writes land in this
    via the field map.  MSVC memset/copy write granularity may differ
    between the generations, which can demote the seq lane to
    EQUAL(state,layout) -- state stays byte-equal; layouts unchanged.

 6. The Dimm receiver source is SEEDED both sides (ours derives the
    GetResObject receiver DIMM+0x542 through real code over [g_pChitin],
    map-resolved -- the build-time literal 0xEC5150 died in the pack(2)
    relink; current g_pChitin = 0xEC61A0).  Exe seeds [0x8cf6dc]=G,
    [G+0x1c54]=OA0, [0x8cf6d8]=DIMM for the same reason.  The remaining
    ours image literals below ("" source 0xc434cb, SUCCESS 0xc528e8,
    listType 0xc52488) are drift-asserted, not seeded.

 7. Exe quirk kept: the loop word is read into EAX and parked in the
    pArea ARG SLOT ([esp+0x20], 0x533b68, read back 0x533c69) -- the
    arg slot is stack, dropped; ours keeps it in a register then the
    field (+0x178).  Both read the same seeded value, so the
    SetLoopingFlag gate fires identically.  Exe has no /GS cookie in
    this frame; ours' cookie read/[ebp-4] store/check are stack or
    read-only image traffic.

 8. add-fail arm: the virtual deleting dtor is reached through the
    SEEDED REAL vptr (exe 0x84e724 slot 0, ours the mapped
    ??_7CProjectileSprayCell@@6B@ slot 0 -- never a fake table), and
    the stub at the real dtor body records [this, 1] on both sides.
    The recorded dtor record is compared.

 9. Ours-side member offsets are read live from the build PDB
    (our_offsets + nested_offset through m_sound); exe offsets are
    header-annotated literals with relational asserts.  The class
    size/packing family (exe 0x2a2 vs ours 0x2c8+) stays as-is.

 10. CGameObject::AddToArea (0x4C7BE0) runs NATIVELY on both sides.
    Its body guard reads the BASE members m_posVertList/m_pArea (exe
    [esi+0x16]/[esi+0x12] per the 0x4C7BE0 listing; ours' real offsets
    via our_offsets(pdb, 'CGameObject'), asserted posZ+4==m_pArea==
    posVertList-4) -- a DIFFERENT member pair from the spray-cell
    shadow m_pArea (0xea on both sides since the task-107 relayout)
    that THIS function stores
    and its tail re-reads.  Both guard members are seeded with the
    pArea argument value (identical, stack-region) so the if-body --
    whose CGameArea::AddObject walk is 0x4C7BE0's own evidence, not
    this row's -- early-returns deterministically on both sides.
    Skipping needs no invented helper: the guard is the exe's own
    "already positioned" state, and the call itself is still made and
    compared (receiver this, pArea, &pt, height, listType all equal).
"""

import struct
from pathlib import Path

import layout

STACK_LO = 0x10000000           # machine.STACK_LO

H = STACK_LO + 0x400            # pRes 'hit' seed (stub rets / state)
H2 = STACK_LO + 0x800           # pRes 'release' seed
DIMM = STACK_LO + 0x70000       # CDimm receiver base (both sides)
G = STACK_LO + 0x80000          # g_pChitin seed (exe derives OA0)
OA0 = STACK_LO + 0x90000        # CGameObjectArray base (Add receiver)

# exe literals (CProjectileSprayCell / CResHelper member layout)
EXE_MID = 0x5C                  # m_id
EXE_POSX = 6                    # m_pos.x
EXE_POSY = 0xA                  # m_pos.y
EXE_AREA = 0xEA                 # m_pArea
EXE_SND = 0xEE                  # m_sound (CResHelper receiver)
EXE_BL = 0xF2                   # m_sound.bLoading
EXE_PR = 0xF6                   # m_sound.pRes
EXE_CR = 0xFA                   # m_sound.cResRef (char[8])
EXE_FIRE = 0x152                # m_fireSoundRef
EXE_LOOP = 0x15A                # m_loopFireSound

# exe BASE CGameObject members (0x4C7BE0 listing: guard reads
# [esi+0x16] then [esi+0x12]) -- DISTINCT from the CProjectileSprayCell
# shadow m_pArea at 0xEA that this function stores (re-read 0x533c7a)
EXE_GUARD_AREA = 0x12           # CGameObject::m_pArea
EXE_GUARD_PVL = 0x16            # CGameObject::m_posVertList

# exe fixture globals (seeded: the exe derives receivers through real code)
EXE_CHITIN_GLOB = 0x8CF6DC      # g_pChitin (Add path)
EXE_CHITIN_OFF = 0x1C54         # [G+0x1c54] -> object-array base
EXE_BALDUR_GLOB = 0x8CF6D8      # chitin ptr (Dimm receiver +0x542)
EXE_VPTR = 0x84E724             # real cell vptr (slot 0 = deleting dtor)

# ours-side Dimm receiver source: the live g_pChitin global (map
# resolved, relink-stable -- the old 0xEC5150 literal died in the
# pack(2) relink); seeded like the exe, see waiver 6
OURS_VPTR_NAME = '??_7CProjectileSprayCell@@6B@'

CASE = {
    'name': 'CProjectileSprayCell::AddVisualToArea',
    'short': 'SprayAddVisual',
    'exe': 0x533AE0,
    'ours': ('map', '?AddVisualToArea@CProjectileSprayCell@@UAEX'
                    'PAVCGameArea@@ABVCPoint@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileSprayCell',
    'this_size': 0x2A2,         # exe extent 0x2a2; ours grows via ctx
    'members': (),
    'field_mapped': True,
    'vptr_norm': False,
    'extra': {
        # object-array join + failure dtor
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAV'
                           'CGameObject@@I@Z'),
        'dtor_orig': 0x533910,
        'dtor_ours': ('map', '??_ECProjectileSprayCell@@UAEPAXI@Z'),
        # exe-only inline derivation on ours -> stubbed getters
        'ggame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAV'
                              'CInfGame@@XZ'),
        'garr_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAV'
                             'CGameObjectArray@@XZ'),
        # sound + res plumbing
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'gres_orig': 0x786DF0,
        'gres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABV'
                             'CResRef@@GH@Z'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'loopf_orig': 0x7AA690,
        'loopf_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play_orig': 0x7A9DB0,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        # native compared calls
        'addarea_orig': 0x4C7BE0,
        'addarea_ours': ('map', '?AddToArea@CGameObject@@UAEXPAV'
                                'CGameArea@@ABVCPoint@@HE@Z'),
        'asn_ref_orig': 0x78AC30,
        'asn_ref_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'asn_pch_orig': 0x78AD40,
        'asn_pch_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        # native inline watches (filtered)
        'cmp_pne_orig': 0x78AB40,
        'cmp_pne_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'cmp_peq_orig': 0x78ABB0,
        'cmp_rne_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        # real vptrs for the delete arm
        'vptr_orig': EXE_VPTR,
        'vptr_ours': ('map', OURS_VPTR_NAME),
        # seeded Dimm receiver source (mirror of exe 0x8cf6d8): live
        # g_pChitin global, map resolved -- relink-stable
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}

_GEO = {}


def _geo(side, pe):
    if side == 'orig':
        assert EXE_AREA + 4 == EXE_SND
        assert EXE_SND + 4 == EXE_BL
        assert EXE_SND + 8 == EXE_PR
        assert EXE_SND + 0xC == EXE_CR
        assert EXE_POSY == EXE_POSX + 4
        assert EXE_FIRE + 8 == EXE_LOOP
        # base-class guard order (posZ/m_pArea/posVertList at 0xe/0x12/0x16)
        assert EXE_GUARD_AREA == EXE_POSX + 0xC
        assert EXE_GUARD_PVL == EXE_GUARD_AREA + 4
        return {'posx': EXE_POSX, 'posy': EXE_POSY,
                'bl': EXE_BL, 'pr': EXE_PR, 'cr': EXE_CR,
                'fire': EXE_FIRE, 'loop': EXE_LOOP,
                'garea': EXE_GUARD_AREA, 'gpvl': EXE_GUARD_PVL}
    pdb = Path(pe.path).with_suffix('.pdb')
    tr = layout.our_offsets(pdb, 'CProjectileSprayCell')
    assert tr['m_id'][0] == 0x5C
    assert tr['m_pos'][0] == 6
    assert tr['m_pos'][0] + 4 == 0xA
    assert tr['m_pArea'][0] == 0xEA
    assert tr['m_sound'][0] == 0xEE
    assert tr['m_pArea'][0] + 4 == tr['m_sound'][0]
    assert tr['m_fireSoundRef'][0] == 0x152
    assert tr['m_loopFireSound'][0] == 0x15A
    assert tr['m_fireSoundRef'][0] + 8 == tr['m_loopFireSound'][0]
    bl = layout.nested_offset(pdb, 'CProjectileSprayCell',
                              ('m_sound', 'bLoading'))
    pr = layout.nested_offset(pdb, 'CProjectileSprayCell',
                              ('m_sound', 'pRes'))
    cr = layout.nested_offset(pdb, 'CProjectileSprayCell',
                              ('m_sound', 'cResRef'))
    assert bl == tr['m_sound'][0] + 4 == 0xF2
    assert pr == tr['m_sound'][0] + 8 == 0xF6
    assert cr == tr['m_sound'][0] + 0xC == 0xFA
    # BASE CGameObject guard members (ours' real offsets via the PDB;
    # querying CGameObject avoids the derived shadow m_pArea)
    tr2 = layout.our_offsets(pdb, 'CGameObject')
    garea = tr2['m_pArea'][0]
    gpvl = tr2['m_posVertList'][0]
    assert tr2['m_posZ'][0] + 4 == garea
    assert garea + 4 == gpvl
    assert garea < 0x100 and gpvl < 0x100
    assert garea != tr['m_pArea'][0]
    return {'posx': tr['m_pos'][0], 'posy': tr['m_pos'][0] + 4,
            'bl': bl, 'pr': pr, 'cr': cr,
            'fire': tr['m_fireSoundRef'][0],
            'loop': tr['m_loopFireSound'][0],
            'garea': garea, 'gpvl': gpvl}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # fixed allocation order on both sides -> identical 'blk+...' addrs
    area = blk_alloc(0x40)
    ptp = blk_alloc(8)
    htp = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('area', area, 0x40, 'ref'),
        ('pt', ptp, 8, 'ref'),
        ('height', htp, 4, 'val'),
    ])
    geo = _geo(side, pe)

    # cell state the flow reads (execution inputs only -- snapshots
    # predate seeding, so none of this is compared directly)
    m.uc.mem_write(this, struct.pack('<I', addrs['vptr_' + side]))
    m.uc.mem_write(this + geo['fire'],
                   inp['fire'].encode().ljust(8, b'\x00')[:8])
    m.uc.mem_write(this + geo['cr'],
                   inp['stored'].encode().ljust(8, b'\x00')[:8])
    m.uc.mem_write(this + geo['pr'], struct.pack('<I', inp.get('pres', 0)))
    m.uc.mem_write(this + geo['bl'], struct.pack('<B', inp.get('bload', 0)))
    m.uc.mem_write(this + geo['loop'], struct.pack('<i', inp.get('loop', 0)))
    m.uc.mem_write(this + geo['posx'], struct.pack('<i', inp.get('posx', 7)))
    m.uc.mem_write(this + geo['posy'], struct.pack('<i', inp.get('posy', 9)))
    m.uc.mem_write(ptp, struct.pack('<ii', inp.get('ptx', 11),
                                    inp.get('pty', 13)))
    m.uc.mem_write(htp, struct.pack('<i', inp.get('height', 3)))
    # base CGameObject guard members non-NULL (identical `area` value
    # both sides) -> the native 0x4C7BE0 bodies take the guard early
    # return instead of walking CGameArea internals (waiver 10)
    m.uc.mem_write(this + geo['garea'], struct.pack('<I', area))
    m.uc.mem_write(this + geo['gpvl'], struct.pack('<I', area))
    if side == 'orig':
        # exe derives its receivers through real code (waiver 6)
        m.uc.mem_write(EXE_CHITIN_GLOB, struct.pack('<I', G))
        m.uc.mem_write(G + EXE_CHITIN_OFF, struct.pack('<I', OA0))
        m.uc.mem_write(EXE_BALDUR_GLOB, struct.pack('<I', DIMM))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], struct.pack('<I', DIMM))

    # stubbed callees (intercepted, COMPARED).  pops match the real
    # thiscall callee-cleanup so native and stub frames stay balanced.
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain',
                'arg_masks': [None, 0, None, None],
                'rets': [inp.get('add_ret', 0)]})
    m.add_stub({'name': 'CProjectileSprayCell::~CProjectileSprayCell'
                       ' (deleting)', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0,
                'arg_masks': [0]})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['gres_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'action': 'plain',
                'arg_masks': [None, 0, None, None],
                'rets': [inp.get('gres_ret', 0)]})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CSound::SetLoopingFlag', 'kind': 'code',
                'addr': addrs['loopf_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0,
                'arg_masks': [0, None]})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['chan_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': 'plain', 'ret': 0,
                'arg_masks': [0, None, None]})
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'action': 'plain', 'ret': 0,
                'arg_masks': [0, None, None, None, None]})
    if side == 'ours':
        # exe inlines this derivation; stubbed + filtered (waiver 3)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['ggame_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain',
                    'rets': [G], 'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['garr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain',
                    'rets': [OA0], 'inline_ok': True})

    # native watches -- the REAL compare runs on both sides and the
    # branch outcomes come from the seeded bytes (waivers 4/5)
    m.add_watch({'name': 'CResRef::op!=(char const*)', 'conv': 'thiscall',
                 'nargs': 1, 'addr': addrs['cmp_pne_' + side],
                 'inline_ok': True})
    if side == 'orig':
        m.add_watch({'name': 'CResRef::op==(char const*)',
                     'conv': 'thiscall', 'nargs': 1,
                     'addr': addrs['cmp_peq_orig'], 'inline_ok': True})
    else:
        m.add_watch({'name': 'CResRef::op!=(CResRef const&)',
                     'conv': 'thiscall', 'nargs': 1,
                     'addr': addrs['cmp_rne_ours'], 'inline_ok': True})
    m.add_watch({'name': 'CResRef::op=(CResRef const&)', 'conv': 'thiscall',
                 'nargs': 2, 'addr': addrs['asn_ref_' + side],
                 'arg_masks': [0, None, 0]})
    m.add_watch({'name': 'CResRef::op=(char const*)', 'conv': 'thiscall',
                 'nargs': 2, 'addr': addrs['asn_pch_' + side],
                 'arg_masks': [0, None, 0]})
    m.add_watch({'name': 'CGameObject::AddToArea', 'conv': 'thiscall',
                 'nargs': 4, 'addr': addrs['addarea_' + side]})
    return m


SETS = {
    # fire == "" -> exit right after Add/AddToArea/Stop; no sound tail
    'empty-new': dict(fire='', stored='ZZZZ', height=0),
    # stored == fire -> c3 skips release+reload; tail plays, loop off
    'same-ref': dict(fire='ABCD', stored='ABCD', height=-1,
                     ptx=-32768, pty=32767),
    # stored == fire with loop -> SetLoopingFlag(1) fires
    'same-ref-loop': dict(fire='ABCD', stored='ABCD', loop=1,
                          height=0x7FFFFFFF, posx=-1, posy=-2),
    # raw dword-vs-memcmp c3 must agree on a case mismatch (no folding
    # on either side), then the miss reload runs
    'fold-mismatch': dict(fire='abcd', stored='ABCD'),
    # lookup miss: GetResObject 0 -> pRes=0, op=(pchar) folds+pads
    # stored to UPPERCASE fire on both sides (state-compared bytes)
    'lookup-miss': dict(fire='newref', stored='OLDREF'),
    # lookup hit: pRes=H, bLoading=1, Request, op=(CResRef&) copies raw
    'lookup-hit': dict(fire='newref', stored='OLDREF', gres_ret=H,
                       height=0x7FFFFFFF, ptx=0, pty=0),
    'lookup-hit-loop': dict(fire='newref', stored='OLDREF', gres_ret=H,
                            loop=1, posx=99999, posy=-99999),
    # release arm: pRes + flag + stored all live -> CancelRequest, hit
    'release-hit': dict(fire='NEWREF', stored='OLDREF', pres=H2,
                        bload=1, gres_ret=H),
    # bLoading 0 gates the release off even with a live pRes
    'release-skip-flag0': dict(fire='NEWREF', stored='OLDREF', pres=H2,
                               gres_ret=0),
    # stored "" fails the op!=("") gate -> release skipped even live
    'release-skip-storedempty': dict(fire='NEWREF', stored='', pres=H2,
                                     bload=1, gres_ret=H),
    # Add failure: virtual deleting dtor through the real vptr, rest skipped
    'add-fail': dict(fire='X', stored='Y', add_ret=2),
}
