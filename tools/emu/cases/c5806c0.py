"""0x5806C0 CProjectileLightningBolt::CProjectileLightningBolt(char*) --
the line-beam carrier's ctor (vtable 0x8513BC; evidence
docs/evidence/5806C0.md; Lightning Bolt / Smashing Wave / Lance of
Disruption / half-dragon acid breath decode through it).

Shape reused from c531360/c52cce0 (the ctor-row template): SEH frame;
CResRef temp built at [esp] by CResRef::CResRef 0x78A9D0; base
CProjectileSingleTarget(CResRef) 0x578110 (by-value resref, `ret 8`);
beam +0x2AE DWORD = 0x190 (400, store 0x580707); map ctor 0x55ACC0
on lea ecx,[esi+0x2B2]; vtable stamp; map owner +0x2B6 = this; strike
interval +0x2D2 = 0x21 (33); service period +0x2CA = 2; eax = this.

Stub waivers, none hiding a semantic diff:
- Base ctor stubbed BOTH sides (`ret ecx`, nargs 2 / pop 8 -- the
  by-value CResRef is two content dwords on the stack): the base is its
  own row (docs/evidence/578110.md) and its body runs the real
  palette/vidcell internals (video system, cannot run under the
  emulator -- the c52cce0 rationale).  Its two recorded arg dwords are
  the witness that both sides forward the same resref bytes.
- The CResRef temp ctor is stubbed on NEITHER side: the exe calls
  0x78A9D0 on its stack temp, ours folds the temp inline (header ctor),
  and the only observable either way is the temp CONTENT reaching the
  base call -- identical string block both sides, so the base stub's
  arg dwords compare.  (Neither side's temp stores leave the stack
  region; the default diff drops them.)
- IcewindCProjectileTargetMap ctor stubbed BOTH sides, NOT inline_ok,
  arg_masks [0]: the member subobject sits at the drifted embed address
  (exe +0x2B2 vs ours' PDB offset), the mask covers ECX alone, and the
  call record is the presence+order witness.  Its body builds the
  std::map / RB-tree internals -- the batch-5 NEEDS-STATE stdlib
  representation family (c57d4c0) -- abstracted identically on both
  sides.
- vtable stamps land in the zap on both sides (vptr_norm); they compare
  as equal kept (this,0,4,0) writes.

No vptr_keep_members needed in this shape: with the base ctor stubbed
on both sides the CVidPalette/CVidCell member constructions (and any
0xFFFFFF tint immediates inside them) never run on either side, so no
data store can fall into the ours-only image-span zap.  (The raw-scan
concern behind the run prompt applies only if the base ctor is left
unstubbed; the sanctioned ctor-row shape stubs it.)

Layout: exe sizeof 0x2E8 (0x2B2 + the map's 0x34 + 2 pad), ours larger
by the standing CString->std::string base drift, so the case is
field_mapped (exe offset comments live on the CProjectileLightningBolt
block in src/CProjectileSingleTarget.h: m_beamRange 02AE, m_targetMap
02B2; the nested map members bridge through _byte_map recursion into
IcewindCProjectileTargetMap's own offsets -- owner exe 0x2B6, service
period 0x2CA, strike interval 0x2D2).  this_size 0x310 covers both
snapshots with zero-fill.

SETS: two resref cell names -- the ctor has no data-dependent branches
(the only conditional in any user is the decoder's operator-new null
check, excluded per brief), so the sets differ only in the eight bytes
the CResRef temp carries into the base call.

Second read (task 259, whole listing 0x5806C0-0x580747 against
src/CProjectile.cpp:6529 and our listing 0x6F38C0): same, no src change.
The body is straight-line and the call order (resref temp ctor, base
ctor, map ctor) is the same.  Every member store carries a non-zero
constant over the zero-filled object (beam 0x190, owner = this, 0x21, 2),
so each is visible in the state without a seed and a skipped or swapped
store would read DIFF (the two map constants differ, so the field map
cannot hide a swap).  Only the interleaving differs: the exe stores the
beam range BEFORE the map ctor call (store 0x580707, call 0x580711),
ours after it (call 0x6F391C, store 0x6F3921); the map ctor is a stub and writes are not
ordered against calls, so nothing can observe it.  Masked by design: the
vtable stamp (vptr_norm), the stack temp and the try-level store
([esp+0x14] = 0 at 0x5806FD, stack).  No branch, no set added: 2 sets
EQUAL, 4/4 blocks.  NOT TESTED: the base ctor and the map ctor bodies
(their own rows).
"""

import struct

CASE = {
    'name': 'CProjectileLightningBolt::CProjectileLightningBolt',
    'short': 'CProjectileLightningBolt::ctor',
    'exe': 0x5806C0,
    'ours': 'CProjectileLightningBolt::CProjectileLightningBolt',
    'convention': 'thiscall',
    'this_class': 'CProjectileLightningBolt',
    'this_size': 0x310,
    'members': ('m_beamRange', 'm_targetMap'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x578110,
              'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
              'mapctor_orig': 0x55ACC0,
              'mapctor_ours': ('map', '??0IcewindCProjectileTargetMap@@QAE@XZ')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    this = blk_alloc(CASE['this_size'])
    cellname = blk_alloc(16)
    szarg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sz', szarg, 4, 'val')])
    m.uc.mem_write(cellname, inp['cell'].encode() + b'\0')
    m.set_arg('sz', 0, struct.pack('<I', cellname))
    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'IcewindCProjectileTargetMap::IcewindCProjectileTargetMap',
                'kind': 'code', 'addr': addrs['mapctor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0},
                'arg_masks': [0]})         # drifted member subobject in ECX
    return m


SETS = {
    'set1-lightnt': dict(cell='LightnT'),
    'set2-swavex': dict(cell='SWaveX'),
}
