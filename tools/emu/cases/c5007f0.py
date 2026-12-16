"""0x5007F0 CMessageFireProjectile::Run -- emulator case.

Shape (exe 0x5007F0..0x50095E; ours ?Run@CMessageFireProjectile@@UAEXXZ
0x693650..0x6937EA): the spell-caster's deny/retry loop around a projectile
launch.  Both sides: fetch the CGameObjectArray ([baldur]+0x1C54 exe inline;
ours GetObjectGame/GetObjectArray call pair), GetDeny(m_targetId,
THREAD_ASYNCH, &pObject, -1) and spin on SHARED/DENIED; a SUCCESS code
falls through a guard ladder -- service provider up?  sender is the local
player?  pObject's area set? -- where any miss releases the deny and
returns; a hit reads the object type through the vtable (slot +4) and
hands {type word, pObject-or-NULL, field_1E byte} to the static
DecodeProjectile (cdecl), then fires through the projectile's vtable slot
+0x6C with {area, GetId(), m_projectileTargetId, target x, target y,
m_height, 0} and releases the deny.

Dual-planted message layout (exe listing vs live PDB; ours' src/ comments
are stale):
    field            exe   ours            values planted distinct
    m_targetId        4     4              0x111
    m_projectileType  C w   C w            0x2A (not the whirlwind 0x130)
    m_projectileTargetId  E  10             0x222
    target x          12    14             0x333
    target y          16    18             0x444
    m_height          1A    1C             0x555
    field_1E          1E b  20 b           0x5A
    field_20 (wander seed) 20  24            0x666 (never read below)
    CGameObject::m_remotePlayerID 62 6C     inp
    CProjectile::m_projectileType 6E w 78 w 0x2A
    CGameObjectArray slot in CBaldurChitin 1C54 (same both sides)

Whirlwind arm (exe 0x5008FE/0x500906, ours 0x693738/0x69373E):
`ptype == 0x130 -> [proj+0x356/0x368] = this->field_20` is not exercised:
every set drives ptype 0x2A so the seed write never fires and the compared
stream stays on the decode/fire path this case pins.  The arm itself is
covered by the committed C++ unit test "projectile: CMessageFireProjectile
replicates the whirlwind's wander seed" (tests/test_projectile.cpp,
missile type 305, m_wanderSeed == 0x1234) -- documented omission, not a
divergence.

Mechanism divergences (same engine objects, ours calls what the exe
inlines): GetObjectGame/GetObjectArray (ours ILT pair, inline_ok),
CNetwork::GetServiceProvider on the CNetwork embedded at chitin+0x952 vs
the exe's inline pointer test at [chitin+0x96E], CGameObject::GetArea vs
the exe's inline [pObj+0x12] test, CGameObject::GetId vs the exe's inline
[pObj+0x5C] load.  All four are pure reads feeding a compare, stubbed
inline_ok with the same inp value the exe's planted bytes carry.
GetObjectType is recorded on both sides (virtual slot +4 through the fake
vtable), as are DecodeProjectile (static, cdecl on both sides) and Fire
(vtable slot +0x6C through the fake vtable).

Masks: GetDeny threadNum byte 0xFF (ours `mov cl,[THREAD_ASYNCH]` leaves
garbage in ecx's upper bytes, exe xor-cleans), the &pObject stack-local
slot masked 0 (per-side frame addresses), ReleaseDeny threadNum 0xFF,
DecodeProjectile field_1E byte 0xFF (ours pushes ecx with garbage upper,
exe xor-cleans); everything else unmasked -- notably the DecodeProjectile
obj argument (obj-or-NULL observable) and all seven Fire stack args.

Image constants verified, not planted: exe 0x85186C..0x851874 reads
00 01 02 03 04 05 06 00 (SUCCESS/SHARED/DENIED/THREAD_ASYNCH bytes in its
.rdata), ours' map-resolved ?SUCCESS/?SHARED/?DENIED/?THREAD_ASYNCH
@CGameObjectArray@@2EB carry the identical bytes (0xC52838/3C/3D/3F in the
current build), plus ours' ?TYPE_AIBASE@CGameObject@@2EB == 1 (exe tests
the type with the immediate `test al,1` -- same bit) and
?SERV_PROV_NULL@CNetwork@@2HB == 0.  The case asserts these live at build
time through the map-resolved addresses.

No CList node-pool traffic on either side.

Expected verdict: EQUAL per set -- stub writes land in the caller's stack
frame (filtered), state snapshots stay zeroed, and the recorded call
streams reduce per set: happy-ai/happy-nonai drive GetDeny, GetObjectType,
DecodeProjectile (obj vs NULL), Fire and the final ReleaseDeny; the two
retry sets add the second GetDeny; sp-null / local-player / no-area stop
at the guard ladder with exactly GetDeny + ReleaseDeny; deny-fail records
GetDeny alone.
"""

CASE = {
    'name': 'CMessageFireProjectile_Run',
    'short': 'fireproj',
    'exe': 0x5007F0,
    'ours': ('map', '?Run@CMessageFireProjectile@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageFireProjectile',
    'this_size': 0x28,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'dec_orig': 0x51EAF0,
        'dec_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAVCGameAIBase@@E@Z'),
        'baldur_orig': 0x8CF6DC,
        'baldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        # Ours reads its status/thread constants from named static const
        # globals; resolve them live through the map -- never a
        # build-specific literal.  The exe's frozen .rdata bytes sit at
        # 0x85186C/70/71/73.
        'suc_orig': 0x85186C,
        'suc_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shr_orig': 0x851870,
        'shr_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'den_orig': 0x851871,
        'den_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'ta_orig': 0x851873,
        'ta_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
        'aibase_ours': ('map', '?TYPE_AIBASE@CGameObject@@2EB'),
        'spnull_ours': ('map', '?SERV_PROV_NULL@CNetwork@@2HB'),
        'ogg_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gsp_ours': ('map', '?GetServiceProvider@CNetwork@@QAEHXZ'),
        'gar_ours': ('map', '?GetArea@CGameObject@@QAEPAVCGameArea@@XZ'),
        'gid_ours': ('map', '?GetId@CGameObject@@QAEHXZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    # Identical allocation order both sides: the recorded receivers
    # (pObject, the decoded projectile) compare raw.
    this = blk_alloc(0x28)
    bald = blk_alloc(0x2000)
    chit = blk_alloc(0x2000)
    game = blk_alloc(0x3800)
    obj = blk_alloc(0x100)
    vobj = blk_alloc(0x40)
    proj = blk_alloc(0x400)
    vprj = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # -- image constants (asserted, never planted) ------------------------
    if side == 'orig':
        raw = m.uc.mem_read(0x85186C, 8)
        assert raw == b'\x00\x01\x02\x03\x04\x05\x06\x00', raw.hex()
    else:
        assert m.uc.mem_read(addrs['suc_ours'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['shr_ours'], 1) == b'\x04'
        assert m.uc.mem_read(addrs['den_ours'], 1) == b'\x05'
        assert m.uc.mem_read(addrs['ta_ours'], 1) == b'\x00'
        assert m.uc.mem_read(addrs['aibase_ours'], 1) == b'\x01'
        assert m.uc.mem_read(addrs['spnull_ours'], 4) == b'\x00\x00\x00\x00'

    # -- per-side layout (live PDB for ours; listing literals for the exe) -
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mf = layout.our_offsets(pdb, 'CMessageFireProjectile')
        go = layout.our_offsets(pdb, 'CGameObject')
        pr = layout.our_offsets(pdb, 'CProjectile')
        # pack(2) since 12-16: ours now matches the exe's 0x24-byte layout.
        assert mf['m_targetId'] == (4, 4)
        assert mf['m_projectileType'] == (12, 2)
        assert mf['m_projectileTargetId'] == (14, 4)
        assert mf['m_projectileTarget'] == (18, 8)
        assert mf['m_height'] == (26, 4)
        assert mf['field_1E'] == (30, 1)
        assert mf['field_20'] == (32, 4)
        assert go['m_pArea'] == (18, 4)
        assert go['m_id'] == (92, 4)
        assert go['m_remotePlayerID'] == (98, 4)
        assert pr['m_projectileType'] == (110, 2)
        ofs = dict(target=mf['m_targetId'][0],
                   ptype=mf['m_projectileType'][0],
                   tid2=mf['m_projectileTargetId'][0],
                   ptx=mf['m_projectileTarget'][0],
                   pty=mf['m_projectileTarget'][0] + 4,
                   height=mf['m_height'][0],
                   f1e=mf['field_1E'][0],
                   seed=mf['field_20'][0],
                   remote=go['m_remotePlayerID'][0],
                   proj_ptype=pr['m_projectileType'][0])
    else:
        ofs = dict(target=4, ptype=0xC, tid2=0xE, ptx=0x12, pty=0x16,
                   height=0x1A, f1e=0x1E, seed=0x20, remote=0x62,
                   proj_ptype=0x6E)

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(addrs['baldur_' + side], struct.pack('<I', bald))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chit))
    m.uc.mem_write(bald + 0x1C54, struct.pack('<I', game))
    m.uc.mem_write(chit + 0x104C, struct.pack('<I', inp['idlocal']))
    if side == 'orig':
        # exe tests the network pointer inline at [chitin+0x96E]; ours gets
        # the same inp value back from the GetServiceProvider stub.
        m.uc.mem_write(chit + 0x96E, struct.pack('<I', inp['sp']))
        m.uc.mem_write(obj + 0x12, struct.pack('<I', inp['area']))
        m.uc.mem_write(obj + 0x5C, struct.pack('<I', inp['id']))
    for key, val, fmt in (('target', 0x111, '<I'), ('ptype', 0x2A, '<H'),
                          ('tid2', 0x222, '<I'), ('ptx', 0x333, '<I'),
                          ('pty', 0x444, '<I'), ('height', 0x555, '<I'),
                          ('f1e', 0x5A, '<B'), ('seed', 0x666, '<I')):
        m.uc.mem_write(this + ofs[key], struct.pack(fmt, val))
    m.uc.mem_write(obj + ofs['remote'], struct.pack('<I', inp['remote']))
    m.uc.mem_write(proj + ofs['proj_ptype'], struct.pack('<H', 0x2A))
    # fake vtables: GetObjectType at slot +4 (exe 0x5008CA/ours), Fire at
    # slot +0x6C (exe 0x500931/ours).  The slot targets are hook addresses
    # in the int3 padding between ours' Run body and the next map symbol
    # (code stubs hook by address, nothing is written there) -- no map
    # symbols of their own, so ours' is the first 5-byte int3 run after the
    # resolved entry, found by scan at run time.  The exe side is
    # frozen anyway.
    if side == 'orig':
        got, fire = 0x500960, 0x500964
    else:
        # first run of 5 int3 bytes after ours' entry = the padding after
        # Run's body; found by scan so a relink or layout change cannot
        # strand the hooks (a fixed +0x19B went stale on the 12-16 repack).
        body = bytes(m.uc.mem_read(addrs['ours'], 0x800))
        pad = body.find(b'\xcc' * 5)
        assert pad > 0, \
            'no int3 slack within 0x800 bytes of CMessageFireProjectile::Run'
        got = addrs['ours'] + pad
        fire = got + 4
    m.uc.mem_write(obj, struct.pack('<I', vobj))
    m.uc.mem_write(vobj + 4, struct.pack('<I', got))
    m.uc.mem_write(proj, struct.pack('<I', vprj))
    m.uc.mem_write(vprj + 0x6C, struct.pack('<I', fire))

    # -- stubs -------------------------------------------------------------
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['gd_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [obj])], 'ret': inp['rc']}}
    if inp.get('retry'):
        gd['rets'] = [inp['rc'], 0]
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})
    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0,
                'arg_masks': [None, None, 0xFF],
                'default': {'ret': proj}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': got, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': inp['aitype']}})
    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': fire, 'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'default': {'ret': 0}})
    if side == 'ours':
        # Ours calls what the exe inlines -- pure reads, scripted from the
        # same inp values the exe's planted bytes carry (inline_ok: filtered
        # from the compared streams on ours' side only).
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['ogg_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game},
                    'inline_ok': True})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': game + 0x372C},
                    'inline_ok': True})
        m.add_stub({'name': 'CNetwork::GetServiceProvider', 'kind': 'code',
                    'addr': addrs['gsp_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['sp']},
                    'inline_ok': True})
        m.add_stub({'name': 'CGameObject::GetArea', 'kind': 'code',
                    'addr': addrs['gar_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['area']},
                    'inline_ok': True})
        m.add_stub({'name': 'CGameObject::GetId', 'kind': 'code',
                    'addr': addrs['gid_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': inp['id']},
                    'inline_ok': True})
    return m


W = dict(rc=0, retry=0, sp=1, idlocal=0x1234, remote=0x5678, id=0x9AB,
         aitype=0x11, area=1)

SETS = {
    # Full path, AI type (DecodeProjectile sees the real pObject).
    'happy-ai': dict(W),
    # Same, but the object type's bit 0 clears -> DecodeProjectile(0).
    'happy-nonai': dict(W, aitype=0x10),
    # GetDeny spins once on SHARED / DENIED before the SUCCESS pass.
    'retry-shared': dict(W, rc=4, retry=1),
    'retry-denied': dict(W, rc=5, retry=1),
    # Guard ladder: no service provider -> release + return.
    'sp-null': dict(W, sp=0),
    # Sender is the local player -> release + return.
    'local-player': dict(W, idlocal=0x7777, remote=0x7777),
    # pObject's area is NULL -> release + return (guard precedes the
    # vtable read, so GetObjectType must not appear in the stream).
    'no-area': dict(W, area=0),
    # GetDeny returns an unrecognised code -> plain ret, no ReleaseDeny.
    'deny-fail': dict(W, rc=1),
}
