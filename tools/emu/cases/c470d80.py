"""CGameArea::GetHeightOffset (exe 0x470D80) vs ours.

exe decode (0x470D80..0x470E5F, ret 8: const CPoint& pt = [esp0+4],
BYTE listType = [esp0+8]):
- 0x470d80 mov al,[0x84c50e] (CGameObject::LIST_FLIGHT); 0x470d86 mov
  bl,[esp+0xc]; 0x470d8f cmp bl,al / jne -> listType == LIST_FLIGHT
  returns 0 before anything.
- 0x470d9a mov eax,[edi+0x3c0] (m_bmHeight.pRes, the inlined GetRes);
  test / je -> NULL returns 0.
- 0x470dad..0x470dbe pt.y / 12 (magic 0x2AAAAAAB, imul, sar edx,1 ->
  shift 33, shr 31 sign fix) -- matches ours' original /12; NOT a
  finding.  (A first decode of this sequence as /6 was wrong; the emu
  y-arg records pinned it: exe 6/12=0 and -13/12=-1.)
- 0x470dc2..0x470dd3 pushes bDemanded=1, y/12, x/16 (cdq/and 0xf/sar 4)
  and &listType -- the callee's BYTE& out home is the caller's own
  listType slot, read back at 0x470ddf mov edx,[esp+0x14] (= esp0+8,
  esp is esp0-12 after the 3 frame pushes) and & 0xff.  ecx = &m_bmHeight
  (0x470dd4 lea ecx,[edi+0x31c]); call 0x7B3000
  CVidBitmap::GetPixelValue(BYTE&,INT,INT,BOOLEAN).
- 0x470de9..0x470e03 nOffset = 8 - value; clamps +7 / -7 (0xfffffff9).
- 0x470e08 cmp bl,[0x84c50c] (LIST_FRONT) / jne 0x470e57: the dynamic
  arm runs on listType == LIST_FRONT.  Ours gated on
  nOffset == LIST_FRONT (the RESULT variable, not listType): FINDING,
  fixed.
- 0x470e10..0x470e21 y/12 again; 0x470e25..0x470e37 index =
  x/16 + [edi+0x852] (m_search.m_GridSquareDimensions.cx) * (y/12);
  0x470e39..0x470e42 index /= 2; 0x470e3c mov edx,[edi+0x8b8]
  (m_visibility.m_pDynamicHeight); 0x470e44 test byte [index+edx],0xf0
  -> set: 0x470e4a sub ecx,7; 0x470e4d..0x470e52 re-clamp to -7.

Stub plan: the 4-arg GetPixelValue is twin-stubbed (exe hooked at its
own 0x7B3000, ours via map ?GetPixelValue@CVidBitmap@@QAEHAAEHHE@Z)
with action store_arg k=0 writing the per-set pixel dword into the
BYTE& home -- exe reads dword & 0xff, ours reads the BYTE, both take
the low byte.  inline_ok stays off so the CALL RECORDS compare: the y
arg pins y/12 on both sides; this and the &value
home are per-side stack/this windows -> masked.  Planted:
m_bmHeight.pRes (exe this+0x3C0; ours nested m_bmHeight->pRes from the
build PDB), m_search.m_GridSquareDimensions.cx (exe this+0x852; ours
nested), m_visibility.m_pDynamicHeight (exe this+0x8B8; ours nested)
-> a 32-byte block-lane array filled with the per-set dyn byte (the
largest live index is (4 + 8*4)/2 = 18 < 32; the negative-coordinate
set takes no arm, so its negative index never reads the array).
"""

from struct import pack

CASE = {
    'name': 'CGameArea::GetHeightOffset',
    'short': 'c470d80',
    'exe': 0x470D80,
    'ours': 'CGameArea::GetHeightOffset',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xB00,     # covers m_visibility.m_pDynamicHeight 0x8B8+4
    'members': (),
    'field_mapped': False,
    'extra': {
        'gpv_orig': 0x7B3000,
        'gpv_ours': ('map', '?GetPixelValue@CVidBitmap@@QAEHAAEHHE@Z'),
    },
    'returns': 'u32',
    'vptr_norm': True,
}

_OFFS = {}

_EXE_OFFS = {
    # exe listing literals; ours-side values come from the build PDB.
    'pres': 0x3C0,   # 0x470d9a mov eax,[edi+0x3c0]  m_bmHeight.pRes
    'cx': 0x852,     # 0x470e27 imul ebx,[edi+0x852] m_search m_GridSquareDimensions.cx
    'pdyn': 0x8B8,   # 0x470e3c mov edx,[edi+0x8b8] m_visibility m_pDynamicHeight
}

_SETS_BASE = {
    'lt': 1,        # listType (LIST_BACK)
    'x': 64,
    'y': 24,
    'cx': 8,        # m_GridSquareDimensions.cx
    'dyn': 0xF0,    # dynamic-height byte planted across the array
    'pixel': 8,     # GetPixelValue out value (store_arg)
    'hasres': 1,    # m_bmHeight.pRes planted / NULL
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'pres': layout.nested_offset(pdb, 'CGameArea',
                                         ('m_bmHeight', 'pRes')),
            'cx': layout.nested_offset(
                pdb, 'CGameArea', ('m_search', 'm_GridSquareDimensions')),
            'pdyn': layout.nested_offset(
                pdb, 'CGameArea', ('m_visibility', 'm_pDynamicHeight')),
        }
    else:
        off = dict(_EXE_OFFS)
    for k, v in off.items():
        assert v + 4 <= CASE['this_size'], (k, hex(v))
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    npt = blk_alloc(8)        # const CPoint& -- pushed by reference
    nlt = blk_alloc(4)        # BYTE listType -- 'val' block
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pt', npt, 8, 'ref'), ('lt', nlt, 4, 'val')])
    m.uc.mem_write(npt, pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(nlt, pack('<B', inp['lt'] & 0xff))

    m.set_this(off['pres'], pack('<I', 0x21524F50 if inp['hasres'] else 0))
    m.set_this(off['cx'], pack('<i', inp['cx']))
    dynbuf = blk_alloc(32)
    m.uc.mem_write(dynbuf, bytes([inp['dyn'] & 0xff]) * 32)
    m.set_this(off['pdyn'], pack('<I', dynbuf))

    m.add_stub({
        'name': 'CVidBitmap::GetPixelValue(BYTE&,INT,INT,BOOLEAN)',
        'kind': 'func', 'addr': addrs['gpv_' + side],
        'conv': 'thiscall', 'nargs': 4, 'pop': 0x10,
        # this = &m_bmHeight and the BYTE& home (each side's own stack
        # slot) are per-side -> masked; x/y/demanded compare and pin
        # y/12 on both sides.
        'arg_masks': [0, None, None, None, None],
        'action': 'store_arg', 'k': 0, 'val': inp['pixel'],
        'ret': 0,
    })
    return m


SETS = {
    # listType == LIST_FLIGHT -> return 0 at 0x470d8f before the res
    # gate; zero stub calls.
    'flight-exit': {**_SETS_BASE, 'lt': 2},
    # m_bmHeight.pRes == NULL -> return 0 at 0x470da0 before the
    # GetPixelValue call; zero stub calls.
    'no-res': {**_SETS_BASE, 'hasres': 0},
    # Plain mid value, listType != LIST_FRONT -> arm skipped: 8-8 = 0.
    # FINDING PIN: ours' pre-fix gate compared nOffset == LIST_FRONT,
    # which is TRUE here (0), so ours entered the arm and returned -7.
    'mid-noarm': dict(_SETS_BASE),
    # listType == LIST_FRONT, 0xF0 bits set: nOffset = 8-5 = 3 -> -7 ->
    # -4; index = (4 + 8*4)/2 = 18.
    'front-bits': {**_SETS_BASE, 'lt': 0, 'pixel': 5},
    # listType == LIST_FRONT, 0xF0 bits clear: nOffset = 8-9 = -1
    # stays; index = (2 + 4*2)/2 = 5.
    'front-clear': {**_SETS_BASE, 'lt': 0, 'pixel': 9, 'x': 32, 'y': 12,
                    'cx': 4, 'dyn': 0x0F},
    # Clamp-high boundary 8-1 = 7, listType != LIST_FRONT -> no arm.
    'clamp-hi': {**_SETS_BASE, 'pixel': 1, 'x': 16, 'y': 6},
    # Clamp-high then arm with bits clear: 8-0 = 8 -> clamp 7; index
    # (3 + 4)/2 = 3, dyn 0 -> no sub -> 7.
    'pixel-zero': {**_SETS_BASE, 'lt': 0, 'pixel': 0, 'x': 48, 'y': 6,
                   'cx': 4, 'dyn': 0},
    # Clamp-low + arm re-clamp: 8-64 -> -7; bits set -> -14 -> re-clamp
    # -7 (exe 0x470e4d jg / 0x470e52 mov ecx,-7).  index = (0 + 2)/2 = 1.
    'clamp-lo-arm': {**_SETS_BASE, 'lt': 0, 'pixel': 0x40, 'x': 0, 'y': 6,
                     'cx': 2, 'dyn': 0xFF},
    # Negative coords: x/16 = -1, y/12 = -1 (VC6 magic truncates, ours'
    # C++ / truncates the same); 8-3 = 5.  No arm (listType 1), so the
    # negative index never reads the array.
    'neg-coords': {**_SETS_BASE, 'pixel': 3, 'x': -16, 'y': -13},
}
