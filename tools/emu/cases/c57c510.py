"""0x57C510 IcewindCProjectileChainLightning::IcewindCProjectileChainLightning(
const std::set<LONG>&) -- the chain-lightning carrier's ctor (leaf vtable
0x850F14; evidence docs/evidence/57C510.md).  Builds the base
CProjectileSingleTarget(0x578110) on a by-value CResRef("CLightT") temp --
VC6 constructs the temp IN the base-ctor argument slot (`mov ecx,esp`, no
pushes; base `ret 8` pops the two content dwords; ours pushes the same two
dwords -- identical bytes reach the base stub either way) -- then copies
the struck-target std::set argument into the member at this+0x2AE (exe:
comp bytes src+0/+1 -> +0x2AE/+0x2AF, _Multi src+8 -> +0x2B6, _Buynode
0x4C5770 spare+head, CS locks 0x7F9A11/0x7F9AAD, NIL sentinel ds:0x8D48B4
+ refcount ds:0x8D48B0, spare delete 0x7FC984, _Myhead -> +0x2B2, _Mysize
0 -> +0x2BA, range insert 0x4C49A0 -- empty source, no iterations) and
ours folds the identical copy through MSVC STL (operator new + the
_Copy_nodes 0x4AAA10 head splice).  Retune tail on BOTH sides: leaf
vtable, SequenceSet(m_animation, 0) on the CVidCell* (exe 0x7AE290 on
[esi+0x192] / ours 0x821CE0 on [edi+0x1A8]), WORD 0x10 -> field_1D8 (exe
+0x1D8 / ours +0x1E6), CResRef::operator=("TRA_09") into m_fireSoundRef
(exe +0x152 / ours +0x164, left REAL and unstubbed on both sides --
precedent 43EA70), m_speed WORD <<1 (exe +0x70 / ours +0x7A, native WORD
shift), sub_586A90(m_visualEffect, 1) (exe +0x2A2 / ours +0x2B0),
m_bHasHeight = 0 (exe +0x16A / ours +0x17C), field_1C2 = 0 (exe +0x1C2 /
ours +0x1D8); returns this (ret 4).

Stub waivers, none hiding a semantic diff:
- Base ctor stubbed BOTH sides (ret ecx, nargs 2 / pop 8 -- the by-value
  CResRef is two content dwords; c5806c0 template).  The base is its own
  row (docs/evidence/578110.md); its arg dwords are the witness that both
  sides forward the same "CLightT" bytes.
- SequenceSet stubbed BOTH sides, NO arg mask: m_animation is seeded with
  the SAME pointee block at the per-side offsets (0x192/0x1A8), so this
  compares in full; its body is video-system-owned (c52cce0 rationale).
- sub_586A90 stubbed BOTH sides with arg_masks [0, None]: the
  IcewindCVisualEffect subobject sits at drifted embed offsets -- exe
  +0x2A2 / ours +0x2B0 -- an interior this that cannot be seeded equal
  (c57ead0 member-dtor precedent); the byte arg 1 still compares.
- The VC6 set-copy internals (_Buynode x2, the two CS locks, the spare
  operator delete) are exe-ONLY stubs marked inline_ok: they are the
  compiler-inlined stdlib body the exe ctor carries and ours replaces with
  its own MSVC STL inline (operator new + _Copy_nodes), so no counterpart
  exists to pair with.  Ours' operator new is the same waiver
  mirror-image.  The insert 0x4C49A0 and ours' _Copy_nodes 0x4AAA10 are
  left REAL on both sides: the fixture source set is empty (head wired
  nil/isnil on each side's convention), so both take their no-iteration
  arms -- traced: _Copy_nodes early-outs on the isnil source byte at
  0x4AAA42 and returns eax = dest _Myhead at 0x4AAAB1 (ret 8), which
  self-wires the MSVC head; VC6's insert with head->_Left == NIL does no
  iterations.

Layout: exe native 0x2BE (DecodeProjectile news 0x2BE), ours sizeof 0x2C4
(the standing VC6-vs-MSVC std::set member drift: exe std::set<LONG> 0x10
bytes at +0x2AE ending 0x2BE, ours MSVC set 8 bytes at +0x2BC ending
0x2C4); this_size 0x2C4 zero-fills.  field_mapped: the set member joins as
unknown on the exe side (layout's per-member bail), so the anchors
(+0x2AE/+0x2B2/+0x2B6/+0x2BA vs +0x2BC/+0x2C0) have no field_map rows.

MEASURED (oracle emu --build, 2026-12-03): DIFF on both sets (ret = this
both sides; matched calls 3/3: base forwards the same "CLightT" content
dwords 0x47494c43/0x00545448, SequenceSet(blk+0x340 = m_animation
pointee, 0), sub_586A90 byte 1), and irreducible for the same reason as
the batch-5 stdlib-representation family (c56fdc0 / c56fe30 / c57d4c0):
the VC6-vs-MSVC std::set<LONG> copy is INLINED on both sides with no
enclosing callee to stub, so the per-side representation stores are the
function's own writes.  Residue (orig kept 26 / ours kept 23 writes) --
- exe-only member stores: comp bytes at +0x2AE/+0x2AF, _Multi byte at
  +0x2B6 (ours' 8-byte MSVC set has no comp/_Multi members), the
  critical-section global `inc ds:0x8D48B0` refcount, exe _Myhead +0x2B2
  / _Mysize +0x2BA (stored twice: ctor + insert) with no field_map rows
  (the set member bails in layout), and the VC6 node wiring (n+0 x3 /
  n+8 x2 / n+4 x1, never +0xC) vs ours' MSVC wiring (n+0/n+4/n+8 +
  WORD n+0xC = 0x0101 init, then the _Copy_nodes n+4 splice and the
  n+0/n+8 re-wires) -- the c57d4c0 node-shape residue;
- ours-only: the two zero pre-stores at +0x2BC/+0x2C0, ours _Myhead
  +0x2BC / _Mysize +0x2C0, and the single 8-byte TRA_09 zero store where
  the exe does two 4-byte zeros;
- vtable store POSITION differs (exe mid-body after the insert, ours
  right after the base call) -- same zap-normalized value.
In the mapped space the retune-tail aligns element-for-element
(field_1D8 WORD 0x10, the six TRA_09 bytes, m_speed seeded-100 -> 200
WORD shift, m_bHasHeight = 0, field_1C2 = 0), so the FINAL state
differs only in the set-member bytes -- but the comparison is an
order-sensitive write list and the per-side set-copy stores interleave
differently, so the tail can never align in the sequence.

Report: NEEDS-STATE (VC6-vs-MSVC std::set<LONG> inlined copy-construct --
per-side representation stores are the function's own body; the batch-5
stdlib family, c57d4c0 precedent).

Evidence docs/evidence/57C510.md carries the standing parity_waiver for
exactly this inlined copy (node alloc / locks / range insert / spare
delete + CResRef::operator=); the survey's premise that the set
internals are hookable callees is corrected here -- the copy is inlined,
there is no callee boundary on either side.
"""

import struct

CASE = {
    'name': 'IcewindCProjectileChainLightning::IcewindCProjectileChainLightning',
    'short': 'ChainLightning::ctor',
    'exe': 0x57C510,
    'ours': 'IcewindCProjectileChainLightning::IcewindCProjectileChainLightning',
    'convention': 'thiscall',
    'this_class': 'IcewindCProjectileChainLightning',
    'this_size': 0x2C4,
    'members': ('m_speed', 'm_fireSoundRef', 'm_bHasHeight', 'm_animation',
                'field_1C2', 'field_1D8', 'm_visualEffect',
                'm_struckTargets'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x578110,
              'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
              'seqset_orig': 0x7AE290,
              'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
              'subeff_orig': 0x586A90,
              'subeff_ours': ('map', '?sub_586A90@IcewindCVisualEffect@@QAEXE@Z'),
              # exe-only inlined VC6 set-copy internals (inline_ok)
              'buynode_orig': 0x4C5770,
              'lock1_orig': 0x7F9A11,
              'lock2_orig': 0x7F9AAD,
              'sparefree_orig': 0x7FC984,
              # ours-only inlined MSVC set-copy internals (inline_ok)
              'newop_ours': ('map', '??2@YAPAXI@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    setsrc = blk_alloc(0x10)               # the set& argument
    node = blk_alloc(0x20)                 # shared dest head/leaf block
    hsrc = blk_alloc(0x20)                 # exe source _Myhead (VC6 head)
    srcnode = blk_alloc(0x20)              # ours source _Myhead (MSVC head)
    anim = blk_alloc(0x10)                 # CVidCell* pointee
    # 'ref' pushes the block address itself (mode 'val' would read the
    # block content at start() time, which the per-side seeds overwrite)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('setsrc', setsrc, 4, 'ref')])

    def seed(addr, fmt, *vals):
        m.uc.mem_write(addr, struct.pack(fmt, *vals))

    # retune-tail members seeded with the SAME values at the per-side
    # offsets (drifted offsets are fixture seeding, not masking) -- a
    # side reading a wrong offset would consume unseeded zero instead.
    # Resolved LIVE via ctx['off'][side] (exe from header comments, ours
    # from the build PDB) so a layout move in ours can never rot the
    # seeds into a phantom 0-vs-value diff (static literals did: the
    # 2026-12-25 re-run showed ours writing m_speed=0 from an unseeded
    # slot while the PDB-live field_map still mapped the true write).
    off_s = ctx['off'][side]
    seed(this + off_s['m_animation'], '<I', anim)
    seed(this + off_s['m_speed'], '<H', inp.get('speed', 100) & 0xFFFF)
    seed(this + off_s['m_bHasHeight'], '<B', 1)
    seed(this + off_s['field_1C2'], '<I', 0x51515151)
    seed(this + off_s['field_1D8'], '<H', inp.get('f1d8', 0xBEEF) & 0xFFFF)
    seed(this + off_s['m_fireSoundRef'], '<8B', *([0xEE] * 8))

    # shared MSVC/VC6 node block: pre-seeded to the MSVC empty-head
    # self-wiring so the two sides' residue is only their own writes
    # (exe never touches +4/+0xC; ours rewrites them to the same values)
    seed(node, '<III', node, node, node)
    seed(node + 0xC, '<H', 0x0101)

    if side == 'orig':
        # VC6 set argument: comp bytes +0/+1, _Myhead +4, _Multi +8,
        # _Mysize +0xC.  Head wired per VC6 _Init: children -> the NIL
        # sentinel global (pre-seeded to `node`), isnil bytes set at both
        # conventions (+0xD leaf pair / +0x10 after the 4-byte value).
        seed(setsrc, '<BB', inp.get('comp1', 0x5A), inp.get('comp2', 0xA5))
        seed(setsrc + 4, '<I', hsrc)
        seed(setsrc + 8, '<B', inp.get('multi', 0))
        seed(setsrc + 0xC, '<I', 0)
        seed(hsrc, '<III', node, node, node)
        seed(hsrc + 0xD, '<B', 1)
        seed(hsrc + 0x10, '<B', 1)
        seed(0x8D48B4, '<I', node)     # ds:0x8D48B4 NIL sentinel (live)
    else:
        # MSVC set argument: _Myhead +0, _Mysize +4.  Head nil (isnil
        # byte at +0xD set via the WORD pair at +0xC).
        seed(setsrc, '<II', srcnode, 0)
        seed(srcnode, '<III', srcnode, srcnode, srcnode)
        seed(srcnode + 0xC, '<H', 0x0101)

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 0})
    m.add_stub({'name': 'IcewindCVisualEffect::sub_586A90', 'kind': 'code',
                'addr': addrs['subeff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 0,
                'arg_masks': [0, None]})   # drifted member subobject in ECX
    if side == 'orig':
        # inlined VC6 stdlib internals -- exe-only, inline_ok
        m.add_stub({'name': 'std::_Tree::_Buynode', 'kind': 'code',
                    'addr': addrs['buynode_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8,
                    'rets': [node, node], 'default': {'ret': node},
                    'inline_ok': True})
        m.add_stub({'name': 'std::_Tree::_Lock', 'kind': 'code',
                    'addr': addrs['lock1_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'ret': 0, 'inline_ok': True})
        m.add_stub({'name': 'std::_Tree::_Unlock', 'kind': 'code',
                    'addr': addrs['lock2_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'ret': 0, 'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['sparefree_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'ret': 0, 'inline_ok': True})
    else:
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newop_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': node},
                    'inline_ok': True})
    # 0x4C49A0 (exe insert) / 0x4AAA10 (ours _Copy_nodes) left REAL:
    # empty-source fixture -> no-iteration arms on both sides (docstring).
    return m


SETS = {
    # the ctor has no data-dependent branches; the sets vary only the
    # source-set bytes the exe copy carries into +0x2AE/+0x2AF/+0x2B6
    # (set2 exercises the _Multi (allow-duplicates) byte)
    'set1-clight': dict(comp1=0x5A, comp2=0xA5, multi=0),
    'set2-multi': dict(comp1=0x01, comp2=0x02, multi=1),
}
