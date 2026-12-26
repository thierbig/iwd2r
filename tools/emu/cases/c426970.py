"""Differential emu case for exe 0x426970 CBaldurChitin::GetGameSpyCode
(CString& out) -- the GameSpy join-code decoder (ours src/CBaldurChitin.cpp
under `// 0x426970`).  Shape, verified on the exe listing
(0x426970..0x4269d8, /tmp/task116b/426970.asm) and ours' compiled body
(0x48cf60):

  operator=(char const*) with the empty literal (exe push 0x8c5cf8 /
  ours push 0xc494eb) on the out ref, then a 6-iteration loop appending
  one decoded char per call to operator+=(char).  Per iteration the exe
  loads the four static CString objects' m_pchData and folds byte k:

    mov eax,[0x8cb1a8]  ; obj <- "_0#9fJ" (ours' CODE4)   @0x42698a
    mov edx,[0x8cd340]  ; obj <- "Si8F5s" (ours' CODE3)   @0x42698f
    xor ecx,ecx
    mov cl,[esi+eax]
    xor cl,[esi+edx]                                    @0x42699c
    mov eax,[0x8cd440]  ; obj <- "^@FH?2" (ours' CODE2)   @0x42699d
    and cl,[esi+eax]    ; THE AND                         @0x4269a2
    mov edx,[0x8cd358]  ; obj <- "]s{=$b" (ours' CODE1)   @0x4269a5
    xor cl,[esi+edx]                                    @0x4269ab
    push ecx / mov ecx,ebx / call 0x7fcfd1  ; operator+=(char)

  i.e. the exe computes ((CODE4 ^ CODE3) & CODE2) ^ CODE1 -- the AND is
  the third fold step, between two xors, which pins the source tree as
  (A^B)&C^D (source `A^B&C^D` would compile the AND first).  The
  object-to-literal mapping is pinned by the exe's static initializers
  (0x421d41 push 0x8a6c10 "_0#9fJ" -> obj 0x8cb1a8; 0x421d01 push
  0x8a6c08 "Si8F5s" -> 0x8cd340; 0x421d81 push 0x8a6c18 "^@FH?2" ->
  0x8cd440; 0x421dc1 push 0x8a6c20 "]s{=$b" -> 0x8cd358).  With the real
  literals the exe decodes "Q3yu7P" (printable -- a GameSpy join code);
  ours' current all-XOR body decodes gibberish.  Ours reads the same
  four objects in the same CODE4,CODE3,CODE2,CODE1 order (0xecc41c /
  0xecc434 / 0xecc418 / 0xecc428 via ILTs 0x41ff3c -> 0x9007d0
  operator=(char const*) and 0x4042b9 -> 0x900b20 operator+=(char)) but
  xors all four.

Stub design: the two CString ops are stubbed at the real bodies (exe
direct calls / ours ILT-thunked -- c78eef0 pattern).  operator= has an
image-local literal pointer as arg1 (0x8c5cf8 vs 0xc494eb) -> that lane
masked; its receiver is the out-ref arg block ('arg:sGameSpyCode' both
sides -- recorded, it pins where the assignment lands).  operator+='s
arg1 is the DECODED CHAR -- the payload lane, left live so the fold
difference shows per set.  The four CString objects are planted per set
with pointers to 6-byte+NUL char blocks: exe at the listing object
literals above, ours at the map-resolved statics
(?BALDUR_GAMESPY_CODEn@CBaldurChitin@@2VCString@@B).  Only m_pchData is
read on either side, so a planted pointer fully binds the fold.

SETS: 'lits' (the real literal bytes -> exe "Q3yu7P") and 'alt'
(synthetic 0x11/0x22/0x33/0x44 arrays -> exe 0x77 per byte vs ours'
all-xor 0x44, distinguishing the trees independently of the literals).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (0x426970 listing / static inits)
EXE_OBJ4 = 0x8CB1A8   # CString obj <- "_0#9fJ" (ours' CODE4)
EXE_OBJ3 = 0x8CD340   # CString obj <- "Si8F5s" (ours' CODE3)
EXE_OBJ2 = 0x8CD440   # CString obj <- "^@FH?2" (ours' CODE2)
EXE_OBJ1 = 0x8CD358   # CString obj <- "]s{=$b" (ours' CODE1)

CASE = {
    'name': 'CBaldurChitin::GetGameSpyCode',
    'short': 'CBaldurChitin-GetGameSpyCode',
    'exe': 0x426970,
    'ours': ('map', '?GetGameSpyCode@CBaldurChitin@@UAEXAAVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x4B00,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'op_eq': 0x7FCD57,
        'op_eq_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'op_addeq': 0x7FCFD1,
        'op_addeq_ours': ('map', '??YCString@@QAEAAV0@D@Z'),
        'obj4': EXE_OBJ4,
        'obj4_ours': ('map', '?BALDUR_GAMESPY_CODE4@CBaldurChitin@@2VCString@@B'),
        'obj3': EXE_OBJ3,
        'obj3_ours': ('map', '?BALDUR_GAMESPY_CODE3@CBaldurChitin@@2VCString@@B'),
        'obj2': EXE_OBJ2,
        'obj2_ours': ('map', '?BALDUR_GAMESPY_CODE2@CBaldurChitin@@2VCString@@B'),
        'obj1': EXE_OBJ1,
        'obj1_ours': ('map', '?BALDUR_GAMESPY_CODE1@CBaldurChitin@@2VCString@@B'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'ours':
        import layout
        # the body never reads this, but keep the block class-sized via the
        # live map (same idiom as c4237a0)
        _ = layout.our_offsets(pdb, 'CBaldurChitin')

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    b = blk_alloc(4)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('sGameSpyCode', b, 4, 'ref')])

    # -- plants ------------------------------------------------------------
    # four char blocks (6 literals + NUL + pad), then each CString object's
    # m_pchData points at its block
    blk = {}
    for tag in ('c4', 'c3', 'c2', 'c1'):
        p = blk_alloc(8)
        m.uc.mem_write(p, bytes(inp[tag]) + b'\x00\x00')
        blk[tag] = p
    for tag, objkey in (('c4', 'obj4'), ('c3', 'obj3'),
                        ('c2', 'obj2'), ('c1', 'obj1')):
        m.uc.mem_write(a(objkey), struct.pack('<I', blk[tag]))

    # -- stubs -------------------------------------------------------------
    # operator=(char const*): receiver = out ref (recorded), literal arg1
    # masked (image-local pointer, differs by side)
    m.add_stub({'name': 'CString::operator=(char const*)', 'kind': 'code',
                'addr': a('op_eq'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, 0], 'default': {'ret': 0}})
    # operator+=(char): receiver recorded; arg1 = THE DECODED CHAR, live
    m.add_stub({'name': 'CString::operator+=(char)', 'kind': 'code',
                'addr': a('op_addeq'), 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'arg_masks': [None, None], 'default': {'ret': 0}})
    return m


W = dict(
    c4=b'_0#9fJ',   # BALDUR_GAMESPY_CODE4 literal
    c3=b'Si8F5s',   # BALDUR_GAMESPY_CODE3 literal
    c2=b'^@FH?2',   # BALDUR_GAMESPY_CODE2 literal
    c1=b']s{=$b',   # BALDUR_GAMESPY_CODE1 literal
)

SETS = {
    # the real literals: exe decodes "Q3yu7P"
    'lits': dict(W),
    # synthetic arrays: exe ((0x11^0x22)&0x33)^0x44 = 0x77 per byte,
    # all-xor would give 0x44 -- distinguishes the trees without literals
    'alt': dict(W, c4=b'\x11' * 6, c3=b'\x22' * 6,
                c2=b'\x33' * 6, c1=b'\x44' * 6),
}
