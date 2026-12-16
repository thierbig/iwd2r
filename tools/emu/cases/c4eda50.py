"""emu case 0x4EDA50 CLUAConsole::~CLUAConsole (c4670c0 clone).

Trivial scalar dtor (0x4EDA50-0x4EDAA9, plain `ret`): SEH frame (fs:[0]
+ spill-slot stores -- stack/tib noise, dropped) then member teardown
in reverse declaration order -- `lea ecx,[esi+0x24]` call 0x7FB9C1
(CStringArray dtor), `lea ecx,[esi+0x10]` call 0x7FB93A (CDWordArray
dtor), `lea ecx,[esi+4]` call 0x7FCC1A (CString dtor).  ours
(map ??1CLUAConsole@@QAE@XZ, 0x668100 listing) destroys the same
members in the same order: the two compat arrays are MSVC-derived
(virtual dtors, vptr@0 + std::vector at +4) so the body inlines their
teardown -- `lea ecx,[esi+0x28]` call vector<CString> dtor (the
CStringArray base), vptr store [esi+0x24]=0xC44894, `lea
ecx,[esi+0x14]` call the CDWordArray's vector dtor, vptr store
[esi+0x10]=0xC44894 -- and tail-JMPs to ??1CString@@QAE@XZ with
receiver this+4 (668103/66810e/66810b/66811a/668121 listings).  The
member_4 offset is read off BOTH bodies (exe [esi+4] at 0x4EDA8A, ours
[esi+4] at 0x668121) -- no PDB lookup needed for a single verified
dword.

Stub/watch contract (c4670c0 precedent):

1. CString_dtor -- real compared call on BOTH sides (exe literal
   0x7FCC1A, ours map-named ??1CString@@QAE@XZ reached through the
   tail-jmp), plain no-write stub: the real bodies are not runnable
   here (exe VC6 COW release machinery vs ours compat Release/free of
   the bump blob) and their contract on this path -- "the field_4 blob
   is released; nothing observable in `this`" -- is identical.
2. The two ARRAY dtors are exe-side presence stubs, inline_ok=True
   (c4670c0's base-dtor watch is the mirror image: one-sided
   bookkeeping excluded from the count compare): ours' compiler
   INLINED both array teardowns, so there are no matching call sites
   to hook.  Their recorded args ([this+0x24], [this+0x10],
   arg_masks [0]) document the exe's teardown order in the inline-ok
   lane.
3. ours' vector dtors run REAL over empty (all-zero) arrays: no
   elements, no deallocation, no calls.  Non-empty array teardown is
   allocation SHAPE -- excluded by the frozen compat layer (c47bbd0
   waiver 1 precedent), not driven here.  Vptr stores (ours' two
   0xC44894 image-pointer stores) are normalized by norm_vptr to 0;
   the exe side's stubs never run their bodies, so it stores nothing
   -- final state compares 0 == 0, which is the engine's per-image
   vptr contract, not a stepped-around difference.  Seq still differs
   (ours records the two zapped stores, exe none) -> verdict
   EQUAL(state), same disposition as c4670c0.
4. Arrays are planted as ctor-EMPTY state (all zero, no vptrs planted
   -- neither side reads or writes a planted vptr: exe stubs don't
   run, ours stores its own); field_4 varies across the sets.

this_size 0x40 (fields at +0x38/+0x3C, no vftable -- the class has no
base and no virtuals).  returns 'void'; the dtor has one arm, so sets
vary only the planted field_4 blob.
"""

import struct

# exe listing literals (0x4EDA50 + 0x7FB9C1/0x7FB93A listings).
EXE_SADTOR = 0x7FB9C1   # CStringArray dtor entry (EH-wrapped, vptr 0x85FD00)
EXE_CDATOR = 0x7FB93A   # CDWordArray dtor entry (EH-wrapped, vptr 0x85FCE0)
EXE_STRDTOR = 0x7FCC1A  # CString::~CString

FIELD_4 = 4             # member offset verified on BOTH bodies (see docstring)


def _plant_string(m, side_this, word, nrefs):
    from machine import blk_alloc
    if word is None:
        return 0                       # null m_pchData edge (c4670c0 set3)
    n = len(word)
    data = blk_alloc(12 + n + 1)
    m.uc.mem_write(data, struct.pack('<iii', nrefs, n, n) + word + b'\0')
    return data + 12


CASE = {
    'name': 'CLUAConsole::~CLUAConsole',
    'short': 'console dtor: array teardown order + CString release',
    'exe': 0x4EDA50,
    'ours': ('map', '??1CLUAConsole@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CLUAConsole',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'sadtor': EXE_SADTOR,
        'cdator': EXE_CDATOR,
        'strdtor': EXE_STRDTOR,
        'strdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    BLK_PTR[0] = BLK_LO  # per-side bump reset (c4a4fc0 idiom)
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # field_4 CString: real blob pointer / null across the sets (note 4).
    member = _plant_string(m, this, inp['word'], inp['nrefs'])
    m.uc.mem_write(this + FIELD_4, struct.pack('<I', member))
    # arrays field_10/field_24 planted ctor-empty: all zero, nothing to
    # free, no elements to destroy (note 3); the rest of the object is
    # the blk's zero fill.
    m.add_stub({'name': 'CString_dtor', 'kind': 'code',
                'addr': a('strdtor'), 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'default': {'ret': 0}})
    # exe-side array teardowns: one-sided inline-ok bookkeeping (note 2).
    if side == 'orig':
        m.add_stub({'name': 'CStringArray_dtor', 'kind': 'code',
                    'addr': a('sadtor'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
        m.add_stub({'name': 'CDWordArray_dtor', 'kind': 'code',
                    'addr': a('cdator'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'inline_ok': True})
    return m


SETS = {
    # ordinary command word blob (nRefs 1) -- the live-console shape
    'word-blob': dict(word=b'Explosion', nrefs=1),
    # never-touched CString: null m_pchData, dtor must not deref
    'null-string': dict(word=None, nrefs=0),
    # CString() singleton shape: locked empty blob (nRefs -1)
    'locked-empty': dict(word=b'', nrefs=-1),
}
