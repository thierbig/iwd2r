"""0x425FB0 CBaldurChitin::SynchronousUpdate -- differential case.

exe body (docs/evidence/425FB0.md; thiscall void, no stack args):
  the whole override is one tail transfer: E9 BB AB 36 00 at 0x425FB0 =
  `jmp 0x790B70` (CChitin::SynchronousUpdate), NOP padding to 0x425FC0.
  It is vtable slot 0 of CBaldurChitin (vtable 0x847F90) and CChitin::WinMain
  calls it once per frame through `call [edx]` at 0x79284B.  A tail jmp
  cannot lose `this`: the caller's ECX is still ECX when EIP lands on the
  base body, and the base's `ret` returns straight to the WinMain caller.

ours body (live disasm 0x4906E0, ?SynchronousUpdate@CBaldurChitin@@UAEXXZ):
  push esi / mov esi,ecx
  call 0x404b06 -> jmp ?OnFrame@replay@platform@@YAXXZ   (cdecl, 0x8bc860)
  mov ecx, esi
  call 0x41a3f2 -> jmp ?SynchronousUpdate@CChitin@@UAEXXZ (0x4a0c30)
  pop esi
  jmp  0x41b199 -> jmp ?OnFrameEnd@replay@platform@@YAXXZ  (cdecl tail call,
                                                             0x8bcd80)
  i.e. OnFrame() around the same base call and OnFrameEnd() as the tail.

What this case pins -- the OVERRIDE's contract, not the base body:
  1. exe 0x425FB0 forwards to 0x790B70 with `this` propagated (the stub
     hooked at 0x790B70 records the call; a tail jmp keeps ECX).
  2. ours 0x4906E0 forwards to the same-named base with the same `this`
     (recorded arg is the fixture this block, allocated at the same
     address on both sides via BLK_PTR[0] = BLK_LO).
  3. the forwarding is unconditional on BOTH sides: the sets flip every
     gate field the base body would consult (modal gate +0x91C, bpp bytes
     +0xE1/+0xE2 + blitter-reset flag +0x8D8, CD arm +0x7D6, movie arm
     +0x1986, pActiveEngine +0x3C4) and every set still records exactly
     one base call per side.  The exe's E9 opcode is itself unconditional;
     ours' wrapper has no branch either (disasm above).

SUPPRESSED (single-side inline_ok, the established honest pattern):
  ?OnFrame@replay@platform and ?OnFrameEnd@replay@platform are ours-only
  additions around the base call -- the exe has no counterpart to record.
  Outside replay mode both are documented no-ops (docs/evidence/425FB0.md
  Notes; platform/replay reads a process flag that is false under the
  emulator), so stubbing them to no-ops with the call record suppressed is
  faithful.  The exe-side equivalent is the unpatched jmp itself: the
  original's recorder patches these same bytes (vanilla.json frame_hook,
  FrameTrampoline), which is why ours carries the hooks as real calls.

The base body (exe 0x790B70 / ours 0x4A0C30) is stubbed on BOTH sides:
it is a different address with its own evidence row; this case pins the
forwarding sandwich only.  Stub execution is proven by the recorded
`CChitin::SynchronousUpdate` call in every set (grep it from --verbose);
no stub ret here drives control flow (void base, void hooks), so the
usual ret-flip proof has no target in this shape.
"""

from pathlib import Path
from struct import pack

CASE = {
    'name': 'CBaldurChitin::SynchronousUpdate',
    'short': 'SyncUpdate',
    'exe': 0x425FB0,
    'ours': ('map', '?SynchronousUpdate@CBaldurChitin@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    # exe fact: m_pEngineProjector sits at +0x1C5C (docs/evidence/43F6D0.md),
    # so the exe object is larger than 0x1C60; slack to 0x1C80.  max() with
    # the live ours size below keeps the fixture valid if ours grows.
    'this_size': 0x1C80,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': False,   # nothing reads this+0 on either side
    'image': [],
    'extra': {
        'base': 0x790B70,   # exe CChitin::SynchronousUpdate (the jmp target)
        'base_ours': ('map', '?SynchronousUpdate@CChitin@@UAEXXZ'),
        'onf_ours': ('map', '?OnFrame@replay@platform@@YAXXZ'),
        'onfe_ours': ('map', '?OnFrameEnd@replay@platform@@YAXXZ'),
    },
    'strings': {},
}

# exe facts (Ghidra decode in docs/evidence/425FB0.md of the jmp target
# 0x790B70).  pActiveEngine is a named member ours' CChitin.h statically
# pins to the same 0x3C4; the rest are unnamed exe-side gate fields, planted
# symmetrically into the fixture block (c43f6d0 precedent) -- nothing on
# either side dereferences them because the base body is stubbed.
G_MODAL, BPP1, BPP2, G_RESET = 0x91C, 0xE1, 0xE2, 0x8D8
PAE = 0x3C4                    # pActiveEngine (CChitin.h static_assert)
CD, MOVIE = 0x7D6, 0x1986      # base-body arms the override must not consult


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO          # both sides allocate the same layout
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    for off, val in ((G_MODAL, inp['modal']), (BPP1, inp['bpp1']),
                     (BPP2, inp['bpp2']), (G_RESET, inp['reset']),
                     (PAE, inp['pae']), (CD, inp['cd']), (MOVIE, inp['movie'])):
        m.uc.mem_write(this + off, pack('<I', val & 0xffffffff))

    # -- stubs -------------------------------------------------------------
    # The base: hooked at its real entry on both sides.  exe 0x425FB0's
    # tail jmp lands directly on the patch (ECX preserved); ours reaches it
    # through the wrapper's `call 0x41a3f2` ILT thunk.  thiscall void,
    # no stack args: pop 0, this recorded raw (same blk address both sides).
    m.add_stub({'name': 'CChitin::SynchronousUpdate', 'kind': 'code',
                'addr': a('base'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # ours-only replay hooks: inline_ok, no-op bodies (see module docstring).
    m.add_stub({'name': 'platform::replay::OnFrame', 'kind': 'code',
                'addr': addrs['onf_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'platform::replay::OnFrameEnd', 'kind': 'code',
                'addr': addrs['onfe_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    return m


# Every set flips a different gate the base body consults; all four must
# record exactly one base call per side with the same `this`.
W = dict(modal=0, bpp1=16, bpp2=16, reset=0, pae=0x1000, cd=0, movie=0)
SETS = {
    'idle':    dict(W),
    'modal':   dict(W, modal=1),                   # +0x91C set: base gate 1 skipped
    'bppflip': dict(W, bpp1=16, bpp2=32, reset=1, pae=0),  # bpp bytes differ
    'cdmovie': dict(W, cd=1, movie=1, pae=0x2000),  # CD + movie arms armed
}
