"""0x5CDA70 CInfinity::DetachVRamRect() -- free the WED tile rects
(CInfinity::Render / InitViewPort / FreeWED call it before re-attach).

exe listing: /tmp/t110/5cda70.asm (disasm done in-session); ours
src/CInfinity.cpp `CInfinity::DetachVRamRect` (~1573).  Shape, from the
exe: gate rVRamRect.left < 0 -> xor eax,eax ret (FALSE, zero calls,
zero writes -- s1 pins both).  Cell walk y = rVRamRect.top..bottom
OUTER (0x5cda84 head, 0x5cdc2b y-increment), x = left..right INNER
(0x5cda97 head, 0x5cdc25 back-edge to the GetTileData call), per cell
GetTileData(0, x, y) 0x4011c0.  bFlags & 1 -> overlay, skip primary;
else GetTileList(0) 0x4012e0, NULL -> fall to layer section; then
wFlags & STATE_SECONDARY_TILE (frozen literal word [0x84ec0a] = 2):
  0x5cdad3 mov ax,[0x84ec0a]; test [esi+8],ax; je primary-loop
  0x5cdadf mov ax,[esi+4]; cmp ax,0xffff; je primary-loop   <-- -1 check
  0x5cdae9 movsx ecx,ax; push ecx; mov ecx,[ebp]; call DetachFromVRam
else primary num-loop: index 0..nNumTiles-1, tile = tl[index +
nStartingTile], arg ZERO-extended (0x5cdb0b mov ax,[edi+edx*2]).
Layer section: bFlags & 0x1E -> 4:2 8:3 16:4 default:1 (0x5cdb31-4d,
`sete bl; dec ebx; and bl,~2; add 4` = the 16/default pair), walks
GetLayerHeader(nLayer) 0x401190; NULL -> done; y < [lh+2] OUTER /
x < [lh+0] INNER (0x5cdc02/0x5cdb85 -- nTilesDown/nTilesAcross per the
pinned WED_LayerHeader_st order), GetTileData(nLayer, x, y) /
GetTileList(nLayer), NULL td or NULL list -> skip cell; per tile det
arg zero-extended (0x5cdbcb mov dx,[eax+ecx*2]).  rVRamRect reset to
(-1,-1,-1,-1) then TRUE.

FINDINGS (both in the secondary arm of OURS, src/CInfinity.cpp:1588):
exe tests nSecondary as SIGNED (cmp ax,0xffff skips when 0xffff) and
pushes it SIGN-EXTENDED (movsx), but ours reads WORD nSecondary and
writes `nSecondary != -1` -- WORD promotes to int, 65535 != -1 is
always true, so ours detaches the secondary slot on 0xffff and passes
it zero-extended.  s4 pins the gate (exe: num-loop detaches
tl[1..2]; ours pre-fix: DetachFromVRam(65535)), s5 pins the arg width
(0x8005: exe detaches -32763, ours pre-fix +32771).  Same pattern sits
in Render (~1273) and AttachVRamRect (~1338) -- their own rows' cases
cover those; NOT touched here.

Stubs: the three CResWED getters are scripted with per-set `rets`
streams (block addresses, exhaust -> 0/NULL) so the CALL ORDER and
(layer, x, y) / nLayer args are recorded and compared; the exhaustion
drives the cell-4 NULL-td arm in s9.  DetachFromVRam is OBSERVED (not
scripted): its recorded (tileset receiver, tile index) stream IS the
check -- receiver [this + 4*nLayer] catches layer routing, index
catches both findings.  Fixtures are planted per side with identical
bytes: WED_TILEDATA '<HHHBBH' (start, num, sec, bFlags, anim, wFlags),
tile lists '<10H', layer header '<HH' (nTilesAcross, nTilesDown).
Block addresses are identical across sides (BLK_PTR reset per set),
so scripted rets and recorded pointers compare EQUAL as raw numbers.

Expected det streams (doc; the verdict is differential):
  s2 (ts0,11)(ts0,22)(ts0,33);  s3 (ts0,7);
  s4 (ts0,22)(ts0,33)   [ours pre-fix: (ts0,65535) -> DIFF, finding 1]
  s5 (ts0,-32763)       [ours pre-fix: (ts0,32771)  -> DIFF, finding 2]
  s7 (ts4,91)(ts4,92) x2;
  s9 [(ts0,33)(ts3,71)] x3 (cell 4 has NULL td via rets exhaustion);
  s1/s6/s8: no det calls (FALSE arm / overlay-only / NULL list+header).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CInfinity::DetachVRamRect',
    'short': 'WED tile rect detach: secondary -1 gate + arg width',
    'exe': 0x5CDA70,
    'ours': 'CInfinity::DetachVRamRect',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x80,
    'members': ('pTileSets', 'pResWED', 'rVRamRect'),
    'field_mapped': False,
    'extra': {
        'gettiledata_orig': 0x4011C0,   # CResWED::GetTileData(I,HH) thunk
        'gettilelist_orig': 0x4012E0,   # CResWED::GetTileList(I) thunk
        'getlayerheader_orig': 0x401190,  # CResWED::GetLayerHeader(I) thunk
        'detach_orig': 0x5CB190,        # CInfTileSet::DetachFromVRam(H)
        'gettiledata_ours': ('map', '?GetTileData@CResWED@@QAEPAUWED_TileData_st@@IHH@Z'),
        'gettilelist_ours': ('map', '?GetTileList@CResWED@@QAEPAGI@Z'),
        'getlayerheader_ours': ('map', '?GetLayerHeader@CResWED@@QAEPAUWED_LayerHeader_st@@I@Z'),
        'detach_ours': ('map', '?DetachFromVRam@CInfTileSet@@QAEHH@Z'),
    },
    'returns': 'u32',
}

# fixture blocks, allocated in this order every set (identical
# addresses on both sides because BLK_PTR resets per set)
TDBLOCKS = ('A', 'B', 'C', 'C2', 'D', 'E', 'F', 'G', 'H', 'I')
TLBLOCKS = ('L0', 'L3', 'L4')
LHBLOCKS = ('H',)
TS_COUNT = 5

SETS = {
    # left < 0 -> FALSE, zero calls; top/right/bottom stay as planted
    's1-norect': {
        'rect': (-1, 5, 9, 11),
    },
    # primary list detach: tl[0..2] = 11,22,33 on tileset 0
    's2-primary': {
        'rect': (0, 0, 1, 0),
        'td': {'A': (0, 3, 9, 0x00, 0xAB, 0)},
        'gd': ['A'], 'tl': ['L0'], 'tlv': {'L0': (11, 22, 33, 44)},
        'exp': [(0, 11), (0, 22), (0, 33)],
    },
    # secondary tile 7: num-loop skipped entirely (num=2 armed)
    's3-secondary': {
        'rect': (0, 0, 1, 0),
        'td': {'B': (3, 2, 7, 0x00, 0, 2)},
        'gd': ['B'], 'tl': ['L0'], 'tlv': {'L0': (11, 22, 33, 44)},
        'exp': [(0, 7)],
    },
    # nSecondary = 0xffff: exe reads it SIGNED (-1) and skips to the
    # num-loop; ours pre-fix always takes the secondary arm -> DIFF
    's4-sec-ffff': {
        'rect': (0, 0, 1, 0),
        'td': {'C': (1, 2, 0xFFFF, 0x00, 0, 2)},
        'gd': ['C'], 'tl': ['L0'], 'tlv': {'L0': (11, 22, 33, 44)},
        'exp': [(0, 22), (0, 33)],
    },
    # nSecondary = 0x8005: both take the secondary arm, but exe pushes
    # it SIGN-EXTENDED (movsx) -> -32763; ours pre-fix +32771 -> DIFF
    's5-sec-8005': {
        'rect': (0, 0, 1, 0),
        'td': {'C2': (1, 2, 0x8005, 0x00, 0, 2)},
        'gd': ['C2'], 'tl': ['L0'], 'tlv': {'L0': (11, 22, 33, 44)},
        'exp': [(0, -32763)],
    },
    # bFlags overlay bit: cell walk only, no detach at all
    's6-overlayonly': {
        'rect': (0, 0, 1, 0),
        'td': {'D': (0, 2, 5, 0x01, 0, 0)},
        'gd': ['D'],
        'exp': [],
    },
    # layer 4 walk, 2x1 header: E (primary num=0) then F per cell
    's7-layer4': {
        'rect': (0, 0, 1, 0),
        'td': {'E': (0, 0, 5, 0x10, 0, 0), 'F': (0, 2, 0, 0, 0, 0)},
        'gd': ['E', 'F', 'F'],
        'tl': ['L0', 'L4', 'L4'], 'tlv': {'L0': (11,) * 4, 'L4': (91, 92)},
        'lh': ['H'], 'lhv': {'H': (1, 2)},
        'exp': [(4, 91), (4, 92), (4, 91), (4, 92)],
    },
    # bFlags 0x1E = 6 -> default layer 1; GetTileList(0) and
    # GetLayerHeader(1) both NULL -> no detach, reset still happens
    's8-default-null': {
        'rect': (0, 0, 1, 0),
        'td': {'I': (0, 4, 0, 0x06, 0, 0)},
        'gd': ['I'], 'tl': [0], 'lh': [0],
        'exp': [],
    },
    # 2x2 rect pins y-outer/x-inner: cells (1,1)(2,1)(1,2)(2,2); G
    # (bFlags 8 -> layer 3, primary tl[2]=33) + H per layer cell;
    # cell 4's GetTileData call exhausts the script -> NULL td arm
    's9-multicell': {
        'rect': (1, 1, 2, 2),
        'td': {'G': (2, 1, 5, 0x08, 0, 0), 'H': (0, 1, 0, 0, 0, 0)},
        'gd': ['G', 'H', 'G', 'H', 'G', 'H'],
        'tl': ['L0', 'L3', 'L0', 'L3', 'L0', 'L3'],
        'tlv': {'L0': (11, 22, 33, 44), 'L3': (71, 72, 73)},
        'lh': ['H', 'H', 'H'], 'lhv': {'H': (1, 1)},
        'exp': [(0, 33), (3, 71)] * 3,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    wed = blk_alloc(0x40)
    td = {n: blk_alloc(0x10) for n in TDBLOCKS}
    tl = {n: blk_alloc(0x14) for n in TLBLOCKS}
    lh = {n: blk_alloc(0x20) for n in LHBLOCKS}
    ts = [blk_alloc(0x40) for _ in range(TS_COUNT)]

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [])

    m.uc.mem_write(inf + off['pTileSets'], pack('<5I', *ts))
    m.uc.mem_write(inf + off['pResWED'], pack('<I', wed))
    m.uc.mem_write(inf + off['rVRamRect'], pack('<4i', *inp['rect']))
    for name, (start, num, sec, bflags, anim, wflags) in inp.get('td', {}).items():
        m.uc.mem_write(td[name], pack('<HHHBBH6x', start, num, sec,
                                      bflags, anim, wflags))
    for name, vals in inp.get('tlv', {}).items():
        m.uc.mem_write(tl[name], pack('<10H', *(list(vals) + [0] * 10)[:10]))
    for name, (across, down) in inp.get('lhv', {}).items():
        m.uc.mem_write(lh[name], pack('<HH28x', across, down))

    m.add_stub({'name': 'GetTileData', 'addr': addrs['gettiledata_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'rets': [td[n] if n else 0 for n in inp.get('gd', ())]})
    m.add_stub({'name': 'GetTileList', 'addr': addrs['gettilelist_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'rets': [tl[n] if n else 0 for n in inp.get('tl', ())]})
    m.add_stub({'name': 'GetLayerHeader',
                'addr': addrs['getlayerheader_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'rets': [lh[n] if n else 0 for n in inp.get('lh', ())]})
    # observed, not scripted: its recorded (receiver, tile) stream is
    # the whole check
    m.add_stub({'name': 'DetachFromVRam', 'addr': addrs['detach_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4, 'ret': 0})
    return m
