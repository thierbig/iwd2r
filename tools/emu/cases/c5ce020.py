"""0x5CE020 CInfinity::FreeWED -- differential emu case.

exe: thiscall, plain ret, BOOL.  Listing /tmp/task113/5CE020.asm
(end 0x5CE09B); ours src/CInfinity.cpp:1798-1823 `// 0x5CE020`.
Shape:

  gate:    [this+0x2C] bWEDDemanded == 0 -> 0x5ce02a xor eax,eax /
           ret (FALSE), nothing written.
  body:    0x5ce039 [this+0x28] bInitialized = 0 FIRST (before any
           call); 0x5ce02e mov al,[this+0x15E] field_15E then
           0x5ce041 call 0x5cd2e0 CancelRequestRect -- the pushed
           dword is (bWEDDemanded & 0xffffff00) | field_15E via the
           partial `mov al`, i.e. exactly field_15E when
           bWEDDemanded==1 (every driven set keeps it 1); sets:
           0x5ce048 DetachVRamRect 0x5cda70; pResWED [this+0x14]:
           0x5ce050 CResWED::Release 0x401310 + 0x5ce058 CRes::
           CancelRequest 0x77e370 (both non-virtual direct calls);
           delete loop 0x5ce064-0x5ce084: five pTileSets slots at
           this+0x0..0x10, non-NULL -> 0x5ce06c ~CInfTileSet
           0x5caf50 + 0x5ce072 operator delete 0x7fc984 (cdecl,
           caller cleans) + slot = NULL; tail 0x5ce08a-0x5ce090:
           bWEDDemanded 0x2c = 0, nTilesX 0x38 = 0, nTilesY 0x3c
           = 0; return 1.

Ours matches arm-for-arm in the same order (bInitialized store,
CancelRequestRect(field_15E), DetachVRamRect(), Release,
CancelRequest, 5-slot delete loop, three tail zero stores).
Header pins the same offsets (src/CInfinity.h:234-245/290).
CInfTileSet has no virtuals (src/CInfinity.h:64-102) and
CRes::Release is non-virtual (src/CRes.h:39) -- all callee calls
are direct on both sides.

Stubs: all six callees stubbed (thiscall, receivers compared);
CInfTileSet::~CInfTileSet by name on both sides; ours' scalar
`delete` goes through operator delete -- both CRT flavors
registered under the same name ('operator delete') so whichever
ours' MSVC emits (?$3 unsized or sized) hits a stub; the exe side
registers 0x7fc984 under the same name.

Fixture: bare CInfinity this (0x160 exe; ours may be larger ->
blob max(this_size, our_end), c5cc710 rule), one CResWED blob,
three CInfTileSet blobs (content irrelevant -- dtor stubbed).
BLK allocations mirror across sides so pointer args compare
equal.

Sets:
  A-mixed        wed=1, tilesets [0]/[2]/[4] live, [1]/[3] NULL
                 (3 dtor+delete pairs), field_15E=0x5A
  B-empty        wed=1, all tilesets NULL (calls fire, no dtors)
  C-not-demanded wed=0 (junk planted, early FALSE, no writes)
"""

CASE = {
    'name': 'CInfinity::FreeWED',
    'short': 'FreeWED: bWEDDemanded gate, detach calls, tileset '
             'delete loop, tail zeroing',
    'exe': 0x5CE020,
    'ours': 'CInfinity::FreeWED',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x160,
    'members': ('pTileSets', 'pResWED', 'bInitialized', 'bWEDDemanded',
                'nTilesX', 'nTilesY', 'field_15E'),
    'field_mapped': True,
    'extra': {
        'crr_orig': 0x5CD2E0,         # CInfinity::CancelRequestRect
        'dvr_orig': 0x5CDA70,         # CInfinity::DetachVRamRect
        'rel_orig': 0x401310,         # CResWED::Release
        'can_orig': 0x77E370,         # CRes::CancelRequest
        'dts_orig': 0x5CAF50,         # CInfTileSet::~CInfTileSet
        'od_orig': 0x7FC984,          # operator delete
        'crr_ours': 'CInfinity::CancelRequestRect',
        'dvr_ours': 'CInfinity::DetachVRamRect',
        'rel_ours': 'CResWED::Release',
        'can_ours': 'CRes::CancelRequest',
        'dts_ours': 'CInfTileSet::~CInfTileSet',
        'od_u_ours': ('map', '??3@YAXPAX@Z'),
        'od_s_ours': ('map', '??_V@YAXPAXI@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    res = blk_alloc(0x40)               # CResWED blob (callees stubbed)
    ts0 = blk_alloc(0x10)
    ts2 = blk_alloc(0x10)
    ts4 = blk_alloc(0x10)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [])

    m.uc.mem_write(inf + off['pResWED'], p('<I', res))
    m.uc.mem_write(inf + off['bInitialized'], p('<i', 0x5150))
    m.uc.mem_write(inf + off['bWEDDemanded'], p('<I', inp['wed']))
    m.uc.mem_write(inf + off['nTilesX'], p('<i', 7))
    m.uc.mem_write(inf + off['nTilesY'], p('<i', 9))
    m.uc.mem_write(inf + off['field_15E'], p('<B', inp.get('f15e', 0x5A)))
    for slot, obj in enumerate((ts0, None, ts2, None, ts4)):
        val = obj if obj is not None else 0
        m.uc.mem_write(inf + off['pTileSets'] + 4 * slot, p('<I', val))
    if inp.get('clean'):
        # not-demanded set: junk the would-be-tail fields so the
        # early return is an observed no-write
        m.uc.mem_write(inf + off['bInitialized'], p('<i', 0x5150))

    m.add_stub({'name': 'CInfinity::CancelRequestRect', 'kind': 'code',
                'addr': addrs['crr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfinity::DetachVRamRect', 'kind': 'code',
                'addr': addrs['dvr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CResWED::Release', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['can_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfTileSet::~CInfTileSet', 'kind': 'code',
                'addr': addrs['dts_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['od_orig'], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
    if side != 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['od_u_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0}})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['od_s_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    'A-mixed': dict(wed=1, f15e=0x5A),
    'B-empty': dict(wed=1, f15e=0x00),
    'C-not-demanded': dict(wed=0, f15e=0x77, clean=True),
}
