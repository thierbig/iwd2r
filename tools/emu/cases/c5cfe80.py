"""Emulator case: CInfinity::RequestRect.

exe 0x5CFE80: BOOL RequestRect(x1, y1, x2, y2).  Builds CRect
r(0, 0, nTilesX, nTilesY) inline (0x5cfe88/0x5cfe8b), cancels the
pending request with CancelRequestRect(field_15E) (arg loaded 0x5cfe90,
call 0x5cfeac), recomputes the request flags from word m_areaType
[esi+0x158]: test cl,0x40 (0x5cfeb8) -> flags = byte
m_requestDayNightCode [esi+0x15d] (0x5cfebd) else 1 (0x5cfec5); test
cl,4 + dword nCurrentRainLevel [esi+0x128] != 0 -> flags |= 4
(0x5cfec7/0x5cfed0/0x5cfed8); stores byte field_15E (0x5cfee4).  Clamps
via the setl/dec/and idiom: interior [max(x1+3,0), min(x2-3,nTilesX-1))
x [max(y1+3,0), min(y2-3,nTilesY-1)) (0x5cfeea-0x5cff2c) requested at
priority HIGH; then two PtInRect-gated MEDIUM border walks (delta
0..2): horizontal (x, y1+delta) 0x5cff9b / (x, y2-delta) 0x5cffbc over
x in [x1,x2), vertical (x1+delta, y) 0x5d0021 / (x2-delta, y) 0x5d0042
over y in [y1+3, y2-3); tail stores field_68/6C/70/74 = x1/y1/x2/y2
(0x5d0089-0x5d00a1), field_196 = 0 (0x5d0094, dword), returns TRUE
(ret 0x10).

Finding (fixed in c4b976dc3): ours re-tested the NEAR edge in both
border walks -- (x, y1-delta) and (x1-delta, y) -- where the exe walks
the OPPOSITE edge: the y-down cursor loads y2 into [esp+0x10]
(0x5cff7a) and decrements it per delta round (0x5cffe8-0x5cffea), the
second horizontal test is (x, y2-delta) with the RequestTile call at
0x5cffd1; the x-down cursor loads x2 (0x5d000e), decrements
(0x5d0065-0x5d0067), second vertical test (x2-delta, y), call
0x5d0057.  With a fully-inside rect the old ours requested the
top/left border twice and never the bottom/right rows/columns.

Fixture: CInfinity receiver with planted nTilesX/nTilesY, m_areaType,
m_requestDayNightCode, field_15E (the old request flags CancelRequestRect
must receive), nCurrentRainLevel and the four tail fields + field_196
as distinct sentinels.  Callees are stubbed: CancelRequestRect and
RequestTile record (receiver + args) -- the (x, y, flags, priority)
stream is the observable; user32!PtInRect is stubbed through each
side's OWN import slot (exe [0x8474f8]; ours the dllimport wrapper in
compat/win_types.h -> __imp__PtInRect@12) with the per-set 'ptin' ret:
'ptin-zero' flips it to 0 and must drop every MEDIUM border request
while leaving the unconditional HIGH interior -- the ret-flip proof.
RequestTile's flags arg is masked to a byte (arg_masks): the exe
reloads it with mov ebx,[esp+0x10] where only the low byte was stored
(0x5cfeca/0x5cfeda), leaving the high bytes undefined.
"""

CASE = {
    'name': 'CInfinity::RequestRect',
    'short': 'tile-rect request: day-night/rain flag chain, clamped HIGH '
             'interior, PtInRect-gated MEDIUM opposite-edge border walks, '
             'tail field stores',
    'exe': 0x5CFE80,
    'ours': ('map', '?RequestRect@CInfinity@@QAEHHHHH@Z'),
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('nTilesX', 'nTilesY', 'field_68', 'field_6C', 'field_70',
                'field_74', 'nCurrentRainLevel', 'm_areaType',
                'm_requestDayNightCode', 'field_15E', 'field_196'),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        'crr_orig': 0x5CD2E0,          # CInfinity::CancelRequestRect
        'crr_ours': ('map', '?CancelRequestRect@CInfinity@@QAEHE@Z'),
        'rt_orig': 0x5D0AD0,           # CInfinity::RequestTile
        'rt_ours': ('map', '?RequestTile@CInfinity@@QAEXHHEH@Z'),
        'pir_orig': 0x8474F8,          # user32!PtInRect IAT slot
        'pir_ours': ('map', '__imp__PtInRect@12'),
    },
}

# exe member offsets (src/CInfinity.h offset comments, loads/stores cited
# in the header docstring); the orig side never reads ours' layout, so
# the plants just use ctx['off'][side] on both sides.
EXE_NTILES = (20, 20)   # r = CRect(0, 0, 20, 20) on both sides

SETS = {
    # Rect fully inside the 20x20 mesh: 4x4 = 16 unconditional HIGH
    # interior tiles, plus 84 PtInRect-passing MEDIUM border tiles
    # (60 horizontal over x in [5,15), 24 vertical over y in [8,12)).
    # PtInRect always says "inside" -> every border probe requests.
    'full-mesh': {
        'x1': 5, 'y1': 5, 'x2': 15, 'y2': 15, 'ptin': 1,
    },
    # Same rect, PtInRect ret 0: only the 16 HIGH interior requests
    # survive -- the ret-flip proof against 'full-mesh' (and the proof
    # that the interior lane never consults PtInRect).
    'ptin-zero': {
        'x1': 5, 'y1': 5, 'x2': 15, 'y2': 15, 'ptin': 0,
    },
    # Flag chain: m_areaType = 0x44 -> both the 0x40 and 0x4 arms fire;
    # flags = m_requestDayNightCode (2) | 4 = 6 (the old dnc=0x55 value
    # is NOT used: 0x40 set).  Rect (0,0,2,2) is too small for the
    # clamped interior or the vertical walk, and PtInRect ret 0 kills
    # the 12 horizontal probes -> the set's records are CancelRequestRect
    # (this, old field_15E = 0x33) and the field_15E store 0x33 -> 6.
    'daynight-rain': {
        'x1': 0, 'y1': 0, 'x2': 2, 'y2': 2, 'ptin': 0,
        'area_type': 0x44, 'dnc': 2, 'rain': 3, 'old15e': 0x33,
    },
    # Fully off-mesh negative rect: clamped interior is empty
    # ([max(-1,0), min(-5,19)) is inverted), the horizontal walk still
    # probes x = -4,-3 at y = -4..-2 / -2..-4 and PtInRect ret 1
    # requests them -- negative coords must flow through the stub args
    # and the tail field stores unchanged.
    'negative-offrect': {
        'x1': -4, 'y1': -4, 'x2': -2, 'y2': -2, 'ptin': 1,
    },
    # Oversized rect clamped to the mesh: interior
    # [max(-7,0), min(97,19)) = [0,19) x [0,19) -> 361 HIGH tiles pins
    # the min(x-3, nTiles-1) clamp arm; the border walks then run the
    # full [-10,100) x-range (660 probes) and [-7,97) y-range (624)
    # against the 20x20 rect, all requested (ptin = 1).
    'clamp-to-tiles': {
        'x1': -10, 'y1': -10, 'x2': 100, 'y2': 100, 'ptin': 1,
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    # both sides allocate the identical sequence -> identical addresses
    # (single-plant), so recorded thiscall receivers compare equal
    BLK_PTR[0] = BLK_LO

    p = struct.pack
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [
        ('x1', blk_alloc(4), 4, 'val'),
        ('y1', blk_alloc(4), 4, 'val'),
        ('x2', blk_alloc(4), 4, 'val'),
        ('y2', blk_alloc(4), 4, 'val'),
    ])
    for name in ('x1', 'y1', 'x2', 'y2'):
        m.set_arg(name, 0, p('<I', inp[name] & 0xFFFFFFFF))

    # Object state: 20x20 mesh, day-night inputs, the OLD request flags
    # CancelRequestRect receives (0x33 -- every set overwrites it with
    # the recomputed chain value), rain level, and the tail sentinels
    # the stores must replace.
    m.uc.mem_write(inf + off['nTilesX'], p('<i', EXE_NTILES[0]))
    m.uc.mem_write(inf + off['nTilesY'], p('<i', EXE_NTILES[1]))
    m.uc.mem_write(inf + off['m_areaType'],
                   p('<H', inp.get('area_type', 0x0011)))
    m.uc.mem_write(inf + off['m_requestDayNightCode'],
                   p('<B', inp.get('dnc', 0x55)))
    m.uc.mem_write(inf + off['field_15E'], p('<B', inp.get('old15e', 0x33)))
    m.uc.mem_write(inf + off['nCurrentRainLevel'], p('<i', inp.get('rain', 0)))
    m.uc.mem_write(inf + off['field_68'], p('<i', 0x11111111))
    m.uc.mem_write(inf + off['field_6C'], p('<i', 0x22222222))
    m.uc.mem_write(inf + off['field_70'], p('<i', 0x33333333))
    m.uc.mem_write(inf + off['field_74'], p('<i', 0x44444444))
    m.uc.mem_write(inf + off['field_196'], p('<i', 0x55555555))

    # CancelRequestRect: the (this, old field_15E) record is the
    # observable; the byte arg is masked at declared width.
    m.add_stub({'name': 'CInfinity::CancelRequestRect',
                'addr': addrs['crr_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': (None, 0xFF), 'default': {'ret': 1}})

    # RequestTile: the (x, y, flags, priority) stream is the observable.
    # The flags arg is masked to a byte: the exe reloads it from the
    # stack temp only its low byte was ever stored to (0x5cfeca/0x5cfeda).
    m.add_stub({'name': 'CInfinity::RequestTile',
                'addr': addrs['rt_' + side], 'kind': 'code',
                'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
                'arg_masks': (None, None, None, 0xFF, None),
                'default': {'ret': 0}})

    # user32!PtInRect(&r, x, y) through each side's own import slot
    # (exe 0x8474f8; ours the dllimport wrapper -> __imp__PtInRect@12).
    # inline_ok: ours may keep the CRect::PtInRect header-inline wrapper
    # out of line, adding an un-stubbed real hop before the IAT call.
    # ret = the per-set 'ptin' value -- 'ptin-zero' flips it and drops
    # every border request (ret-flip proof).
    m.add_stub({'name': 'user32!PtInRect',
                'addr': addrs['pir_' + side], 'kind': 'iat',
                'conv': 'stdcall', 'nargs': 3, 'pop': 0xC,
                'inline_ok': True, 'default': {'ret': inp['ptin']}})

    return m
