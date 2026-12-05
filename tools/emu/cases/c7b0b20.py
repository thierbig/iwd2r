"""0x7B0B20 CVidMosaic::~CVidMosaic -- the CResHelper<CResMosaic,1004>
destructor with the CVidImage blend-table tail inlined.

Evidence (docs/evidence/7B0B20.md) + exe disasm: SEH frame (push -1 /
handler 0x8458C3 / fs:[0] chain); ebx = this, esi = this+0xA0; then the
inlined CResHelper body -- if *(this+0xA4) (pRes) non-null AND
CResRef::operator!= (0x78AB40) on cResRef (this+0xA8) vs the pooled
empty literal 0x8C5CF8 returns "different", then: if *(this+0xA0)
(bLoading) non-null, CRes::CancelRequest (0x77E370) on pRes and store
bLoading = 0; then ReleaseResObject (0x787CE0) via g_pChitin (ds:0x8CF6D8)
+ 0x542 (cDimm); unconditionally pRes = 0; then the inlined CVidImage
tail -- static counter ds:0x9068F8 (m_nBlendTableRefs) decremented, and
when it hits zero and ds:0x9060F0 (m_pBlendTable) is non-null, operator
delete (0x7FC984) + store NULL; finally CVidPalette::~CVidPalette
(0x7BEEE0) on this+0x4; unwind; bare ret.  NO vtable store on either
side (the exe head is the SEH chain straight into the pRes gate; ours
matches).

Ours is ??1CVidMosaic@@QAE@XZ (src/CVidMosaic.cpp): the same body via
the CResHelper<CResMosaic,1000+4> template dtor
(src/CRes.h:60 ~CResHelper: `if (pRes != NULL && cResRef != "") ...`
then `pRes = NULL;`) and the CVidImage base tail out-of-line as
??1CVidImage@@QAE@XZ (dec m_nBlendTableRefs, conditional free of
m_pBlendTable through the unsized ??_V@YAXPAX@Z when the counter hits
zero and the table is non-null, then CVidPalette::~CVidPalette on
this+0x4).  The compiled member offsets are the EXE offsets exactly
(both disasms read bLoading 0xA0 / pRes 0xA4 / cResRef 0xA8 / palette
+0x4), so the seed uses hardcoded constants and 'members' is left
empty -- the c634390 shape; the blend-table STATICS are per-side
addresses resolved live from the build map for ours (task-76b layout
rule; the frozen landing literals drifted with later .data changes).

The compare runs REAL and unstubbed on both sides and is semantically
EXACT: the exe's 0x78AB40 folds a-z by -0x20 on both operands (literal
side signed jl/jg+movsx, resref side unsigned jb/ja+and 0xFF -- ours'
source spells the same signedness in src/CResRef.cpp:87), compares, and
returns "different" at the first differing byte; when a byte compares
equal AND the literal's byte is NUL it returns "equal" early
(test ecx,ecx / je at 0x78AB7F).  Ours' operator!=(const char*)
(0x6EE7F0) is the same algorithm including the `c1 == '\\0' -> FALSE`
early-out, so for the pooled "" literal (ours 0xC454CB, exe 0x8C5CF8 --
byte 0 is NUL on both, verified in the images) both flavors stop at
byte 0: an empty cResRef compares "equal" and skips the release arm on
BOTH sides -- no allocator overread, no divergence; the '\\0' early-out
makes the 1-byte literal safe.  (An earlier byte-walk of ours' loop
without the early-out line wrongly predicted a DIFF here; the source
and both listings disprove it.)

Stub layout, ALL under the same names both sides: CRes::CancelRequest
(exe 0x77E370 / ours ?CancelRequest@CRes@@QAEHXZ, thiscall nargs 0,
this = pRes -- the same blk_alloc'd fake CRes block on both sides, so
the stub's this is compared in full); CDimm::ReleaseResObject (exe
0x787CE0 / ours ?ReleaseResObject@CDimm@@QAEXPAVCRes@@Z) with
arg_masks[0] -- our g_pChitin (0xEC7158) is unseeded on both sides so
the callee's this is 0+0x542 on the exe vs 0+0x304 on ours (our CDimm
sits at CChitin+0x304, the standing member-drift), a masked interior
this per the c536fc0 precedent while the pRes stack arg compares in
full; operator delete (exe 0x7FC984, ours BOTH ??_V forms per c634390,
nargs 1, 'free' action, NOT inline_ok -- the blend-table free IS part
of the compared sequence for the counter-zero set; blk_alloc'd fake
block, a real CRT free would crash the emulator); CVidPalette::
~CVidPalette (exe 0x7BEEE0 / ours ??1CVidPalette@@QAE@XZ) UNMASKED --
both sides pass this+0x4 (verified in both listings, stronger than a
mask).  Statics (counter/table) live outside the compared state
(machine.py replays named regions only), so the counter logic is
proven by the operator delete call record; g_pChitin stays NULL on
both sides.

Five sets over the branch matrix: null pRes (the whole helper arm
skipped, only the unconditional pRes = 0 and the counter/palette tail
run), full release (loading set, counter 1 -> delete fires), loaded
but not loading (CancelRequest arm skipped, release still fires),
empty cResRef (operator!= returns "equal" on both sides, release arm
skipped -- the equivalence proof above), and counter hits zero with a
NULL table pointer (delete gated OFF by the table guard).  Complete
dtor: no flags arg, returns 'void'; 'vptr_norm' False because neither
side stores a vtable.
"""

import struct

CASE = {
    'name': 'CVidMosaic::~CVidMosaic',
    'short': 'CVidMosaic::dtor',
    'exe': 0x7B0B20,
    'ours': '??1CVidMosaic@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CVidMosaic',
    'this_size': 0x100,          # real 0xB4 (m_bDoubleSize ends at 0xB4); padded
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,          # neither side stores a vtable
    'extra': {'cancel_orig': 0x77E370,
              'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
              'release_orig': 0x787CE0,
              'release_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
              'opdel_orig': 0x7FC984,
              'opdel_ours': ['??_V@YAXPAXI@Z', '??_V@YAXPAX@Z'],
              'palette_orig': 0x7BEEE0,
              'palette_ours': ('map', '??1CVidPalette@@QAE@XZ'),
              # blend-table statics, per side: counter m_nBlendTableRefs and
              # table m_pBlendTable.  exe frozen listing literals; ours
              # resolved live from the build map (task-76b layout rule --
              # the frozen 0x1025D24/0x1025D20 landing literals drifted
              # 0x2014 with later .data changes and ours dec'd a zeroed
              # cell, never firing the delete).
              'brefs_orig': 0x9068F8,
              'brefs_ours': ('map', '?m_nBlendTableRefs@CVidImage@@2HA'),
              'btbl_orig': 0x9060F0,
              'btbl_ours': ('map', '?m_pBlendTable@CVidImage@@2PAEA')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    if inp['res']:               # pRes -- same address both sides (fake CRes)
        res = blk_alloc(0x40)
        m.set_this(0xA4, struct.pack('<I', res))
    m.set_this(0xA0, struct.pack('<I', inp['loading']))          # bLoading
    ref = inp['ref'].encode().ljust(8, b'\0')                    # cResRef @0xA8
    m.set_this(0xA8, ref)
    refs, tbl = addrs['brefs_' + side], addrs['btbl_' + side]
    m.uc.mem_write(refs, struct.pack('<i', inp['refs']))
    if inp['table']:             # m_pBlendTable -- same address both sides
        tab = blk_alloc(0x400)
        m.uc.mem_write(tbl, struct.pack('<I', tab))
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CDimm::ReleaseResObject', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0]})
    dels = addrs['opdel_' + side]
    if not isinstance(dels, list):
        dels = [dels]
    for a in dels:               # exe 0x7FC984 / ours ??_V sized + unsized
        m.add_stub({'name': 'operator delete', 'kind': 'code', 'addr': a,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'action': 'free'})
    m.add_stub({'name': 'CVidPalette::~CVidPalette', 'kind': 'code',
                'addr': addrs['palette_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    return m


SETS = {
    'set1-null-res': dict(res=0, loading=1, ref='MOSAIC1', refs=2, table=0),
    'set2-full-release': dict(res=1, loading=1, ref='MOSAIC1', refs=1, table=1),
    'set3-not-loading': dict(res=1, loading=0, ref='MOSAIC1', refs=2, table=0),
    'set4-empty-resref': dict(res=1, loading=1, ref='', refs=2, table=0),
    'set5-counter0-null-table': dict(res=1, loading=1, ref='MOSAIC1',
                                     refs=1, table=0),
}
