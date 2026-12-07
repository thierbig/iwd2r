"""0x7ACC40 CVidImage::~CVidImage -- the last-image blend-table release.

The dtor proper is the three-line guard (listing 0x7ACC5D..0x7ACC8E):

  mov eax, [0x9068f8]; dec eax; mov [0x9068f8], eax; jne skip
  mov eax, [0x9060f0]; test eax, eax; je skip
  push eax; call operator delete 0x7FC984; mov [0x9060f0], 0

i.e. `if (--m_nBlendTableRefs == 0 && m_pBlendTable != NULL) {
delete[] m_pBlendTable; m_pBlendTable = NULL; }` -- the ==0 compare is
the raw 32-bit one (a 0 seed wraps to 0xFFFFFFFF and frees nothing),
and the NULL-pointer guard sits BETWEEN the count and the free.  After
the guard the compiler-epilogue member destruction runs: the exe tail
0x7ACC8E lea ecx, [edi+4]; call 0x7BEEE0 destroys the CVidPalette
member at this+4 (m_cPalette), whose dtor body (0x7BEEE0, listing)
frees its own m_pPalette when m_nType == TYPE_RANGE(1) &&
m_bPaletteOwner.  SEH frame setup/teardown around all of it (handler
0x84576b) is stack-only.

No other stubs besides operator delete: the exe's 0x7BEEE0 is small,
self-contained (two field reads + delete) and runs LIVE on both sides
-- ours compiled it into (or beside) the dtor the same way, so the
member-offset plumbing is exercised for real (ours' compiled palette
dtor at 0x844CD0: cmp word [ecx+0x14],1 / cmp byte [ecx+0x16],0 /
push 4 / push [ecx+8] / call ??3 -- same guards, sized-delete ABI).
The deletes are stubbed 'free' + inline_ok on both sides (the
established release-path treatment, c5549d0): the exe has ONE operator
delete for both frees; ours splits by flavor -- the blend table goes
through the UNSIZED array delete ??_V@YAXPAX@Z, the palette through
the SIZED scalar delete ??3@YAXPAXI@Z -- each hooked at the entry the
compiled code actually reaches, and what free should DO to the heap is
out of scope -- the OBSERVED release is the pointer zeroing + count,
in the image lane.

Statics -- CVidImage::m_nBlendTableRefs [0x9068F8] and
m_pBlendTable [0x9060F0] are class-scope static members (map symbols
?m_nBlendTableRefs@CVidImage@@2HA / ?m_pBlendTable@CVidImage@@2PAEA
on ours, both .bss zero-at-load: the exe's dynamic initializers never
run under emulation).  Both sides are seeded identically per set
through the ('map', ...) resolutions in extra.  The two pointers seed
to real mapped BLK blocks allocated in build() -- honest addresses a
free implementation could even inspect -- or NULL per set.

The CVidPalette member's fields are seeded at each side's OWN offsets
(exe: m_pPalette +0x8, m_nType +0x14, m_bPaletteOwner +0x16 from the
listing; ours: PDB-resolved m_cPalette inside CVidImage plus the
CVidPalette member offsets), same VALUES -- identical bytes despite a
different member layout, like c54d460's per-side chitin flag.

Watch lane -- CASE['image'] covers the two statics (refs + blend
pointer, 4 bytes each).  Verdict ceiling EQUAL(state): image-region
writes keep side-specific addresses in the write-seq.  The palette
frees are invisible to state (0x7BEEE0 zeroes nothing) and dropped
from calls_eq (inline_ok) -- the palette-dtor arms (ntype/owner/pPal)
are execution checks: a wrong ours-side member offset reads unseeded
zeros and skips the call, so any layout rot shifts the call STREAM
arity would catch if the deletes were not inline_ok... they are, so
s06/s07 only prove ours does not diverge where the exe skips; the
blend-table guard, which IS fully observable, carries the row.

No Catch2 test: m_nBlendTableRefs/m_pBlendTable are public statics but
the free needs the dtor call chain; the differential case is the
verification (s02 is the one that fails if ours reordered the guards).

Sets -- defaults refs=1, blend present, ntype=1 (TYPE_RANGE), owner=1,
palette array present, so s02 IS the free arm:
  s01 refs=2              dec to 1: no blend free, palette free runs
  s02 defaults            THE arm: refs 1->0, blend freed + NULLed
  s03 blend=NULL          refs hit 0 but the NULL guard skips the free
  s04 refs=3 blend=NULL   dec only, nothing anywhere
  s05 refs=0 blend        wraps to 0xFFFFFFFF: !=0, no free (the ==
                          compare is raw, no clamp)
  s06 ntype=2             refs arm frees the blend; palette dtor skips
                          on TYPE_RANGE mismatch
  s07 owner=0             palette dtor skips on the owner flag instead
  s08 pPal=NULL           palette dtor free(NULL) -- delete runs on a
                          NULL argument (0x7BEEE0 has no NULL guard),
                          plus the blend free
"""

from pathlib import Path
import struct

import layout

# The exe's .bss addresses (vanilla iwd2.exe, listing-verified).
EXE_REFS = 0x9068F8          # CVidImage::m_nBlendTableRefs
EXE_BLEND = 0x9060F0         # CVidImage::m_pBlendTable
EXE_DEL = 0x7FC984           # operator delete (VC6: one for all flavors)
EXE_PAL_OFF = 0x4            # m_cPalette inside CVidImage (lea ecx,[edi+4])
EXE_P_OFF = 0x8              # CVidPalette::m_pPalette
EXE_TYPE_OFF = 0x14          # CVidPalette::m_nType (word)
EXE_OWNER_OFF = 0x16         # CVidPalette::m_bPaletteOwner (byte)

CASE = {
    'name': 'CVidImage::~CVidImage',
    'short': '0x7ACC40 ~CVidImage',
    'exe': 0x7ACC40,
    'ours': ('map', '??1CVidImage@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,          # only the palette member's fields are read
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'refs_orig': EXE_REFS,
        'refs_ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'),
        'blend_orig': EXE_BLEND,
        'blend_ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'),
        'del_ours': ('map', '??_V@YAXPAX@Z'),    # UNSIZED operator delete[]:
                                                 # the flavor ours' compiled
                                                 # `delete[] BYTE*` calls
                                                 # (trivial dtor, no cookie)
        'del2_ours': ('map', '??3@YAXPAXI@Z'),   # SIZED operator delete:
                                                 # what ours' CVidPalette dtor
                                                 # enters (pushes size 4)
    },
    'image': [
        {'name': 'refs', 'orig': EXE_REFS,
         'ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'), 'size': 4},
        {'name': 'blend', 'orig': EXE_BLEND,
         'ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA'), 'size': 4},
    ],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pdb = Path(pe.path).with_suffix('.pdb')

    # `this` is a dummy 64-byte block; only the CVidPalette member's three
    # fields are read (deepest: this+4+0x16 on the exe).  The two freeable
    # arrays are real mapped blocks so the pointers seed to honest heap
    # addresses.
    this = blk_alloc(0x40)
    pblend = blk_alloc(0x10)
    ppal = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40, [])

    if side == 'orig':
        pal, p_off, type_off, owner_off = (EXE_PAL_OFF, EXE_P_OFF,
                                           EXE_TYPE_OFF, EXE_OWNER_OFF)
    else:
        pal = layout.our_offsets(pdb, 'CVidImage')['m_cPalette'][0]
        po = layout.our_offsets(pdb, 'CVidPalette')
        p_off = po['m_pPalette'][0]
        type_off = po['m_nType'][0]
        owner_off = po['m_bPaletteOwner'][0]

    blend = 0 if inp.get('no_blend') else pblend
    m.uc.mem_write(addrs['refs_' + side],
                   struct.pack('<I', inp.get('refs', 1)))
    m.uc.mem_write(addrs['blend_' + side], struct.pack('<I', blend))
    m.uc.mem_write(this + pal + type_off,
                   struct.pack('<H', inp.get('ntype', 1)))
    m.uc.mem_write(this + pal + owner_off,
                   bytes([inp.get('owner', 1)]))
    m.uc.mem_write(this + pal + p_off,
                   struct.pack('<I', 0 if inp.get('no_ppal') else ppal))

    # operator delete: exe 0x7FC984 (cdecl, callers clean via add esp,4);
    # ours splits the flavors: the blend table's `delete[] BYTE*` compiles
    # to a call of the UNSIZED array-delete ??_V@YAXPAX@Z through an ILT
    # slot (the trivially-destructible array skips the cookie code the
    # sized flavor carries), which tail-jumps into the shared delete body;
    # the palette's `delete RGBQUAD*` goes through the SIZED scalar flavor
    # ??3@YAXPAXI@Z (size 4 pushed) via its own ILT slot.  Both hooked
    # 'free' + inline_ok at the wrapper entry the compiled code actually
    # ENTERS: an ILT hop is a bare jmp, so the wrapper still sees the
    # dtor's return address and stack args exactly as a direct call would
    # deliver them (the 0xB9BDF2-sized-array wrapper one map step earlier
    # is NOT on the taken path -- first run faulted in the real delete
    # body with calls=0 on exactly that).  What free should DO to the heap
    # is out of scope; the OBSERVED release is the pointer zeroing +
    # count, in the image lane (c5549d0 treatment).
    if side == 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': EXE_DEL, 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del2_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    return m


SETS = {
    's01-refs2-keep': dict(refs=2),
    's02-defaults-free': {},
    's03-blend-null': dict(no_blend=1),
    's04-refs3-blend-null': dict(refs=3, no_blend=1),
    's05-refs0-wrap': dict(refs=0),
    's06-ntype2': dict(ntype=2),
    's07-owner0': dict(owner=0),
    's08-ppal-null': dict(no_ppal=1),
}
