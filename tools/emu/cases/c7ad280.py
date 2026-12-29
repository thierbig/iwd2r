"""0x7AD280 CVidCell::AddRangeAffect(nAffectType, nRangeId,
rgbAffectColor, pulsePeriod) [thiscall, four stack args].

Adds one palette-affect entry for a 0..6 colour range (caller
0x6CCAB0 CGameAnimationTypeCharacter::SetColorEffect, call at
0x6CCB30; our ports at src/CGameAnimationTypeMonsterQuadrant.cpp:635
et seq. -- the case measures the callee, not the callers).  The exe
checks the range first: `cmp di,WORD ds:0x85e84e; jb` 0x7AD288-7AD28F
against CVidPalette::NUM_RANGES, and on violation calls UtilAssert
(0x780C00) with line 0x20B = 523, file 0x8BAC90, expr 0x8BACC0, NULL
at 0x7AD291-7AD2A2 -- then FALLS THROUGH into the switch at 0x7AD2AA
(the exe's UtilAssert is not declared noreturn, so that continuation
is real but unreachable while asserts abort).  The switch masks
nAffectType to 16 bits (`and eax,0xffff` 0x7AD2AE), `cmp 3; ja
0x7ad368`, and jumps over the table at 0x7AD388:

    0 -> 0x7AD2C3  tints  : slot this+0x38+4*id, period this+0x54+id
    1 -> 0x7AD335  adds   : slot this+0x5C+4*id, period this+0x78+id
    2 -> 0x7AD2F6  lights : slot this+0x80+4*id, period this+0x9C+id
    3 -> 0x7AD335  adds   (shared arm)
    else 0x7AD368  UtilAssert(0x235 = 565, 0x8BAC90, 0x8A636C, NULL)
                   then pop edi/pop esi/ret 0x10 (returns!)

Each arm: `and edi,0xffff` on nRangeId, slot == NULL -> push 4;
call 0x7FC95B (operator new); add esp,4, store the block into the
slot, then `mov [slot],rgbAffectColor` (dword, 0x7AD2EB) and
`mov BYTE PTR [id+this+base],pulsePeriod` (0x7AD2ED/0x7AD329/0x7AD35F).

Ours (src/CVidCell.cpp:64-100, #binary-identical 0x7AD280) at
0x81BA10: `mov ax,WORD [ebp+0xc]; cmp ax,WORD ds:0xc79430; jae
0x81bad9` -- the same 16-bit unsigned range check against our
?NUM_RANGES@CVidPalette@@2GB -- then `movzx ecx,WORD [ebp+8]; cmp 3;
ja 0x81bac6; jmp [ecx*4+0x81baec]` over the table 0x81BAEC
[0x81BA3C tints, 0x81BA67 adds, 0x81BA92 lights, 0x81BA67 adds], the
same slots/periods at the SAME raw offsets, new via ILT 0x408729 ->
??2@YAPAXI@Z 0xB989D5, asserts via ILT 0x406A9B ->
?UtilAssert@CUtil@@SAXHPBD00@Z 0x814BB0.  NUM_RANGES needs no poke on
either side: both storages are .rdata-baked 0700 (exe VA 0x85E84E,
ours VA 0xC79430; raw bytes verified in both images), and dynamic
initializers are irrelevant for them.

UtilAssert is stubbed noreturn on BOTH sides (c5dbc80 precedent):
ours declares it __declspec(noreturn) (src/CUtil.h:12), so MSVC emits
no continuation after either assert block -- a returning stub would
walk assert #2 and then jump-table data.  The exe's real continuations
(fall-through into the switch on a bad range, pop/ret after the
default-arm assert) are therefore not exercised by any set; they are
exe-only epilogue shape around an aborting call, not semantics.
arg_masks [0,0,0,None] mask the three per-image assert arguments
(nLineNumber: exe's original-tree 523/0x20B and 565/0x235 vs ours'
__LINE__ 70/0x46 and 98/0x62 -- src/CVidCell.cpp:70 and :98; file and
expr are per-image .rdata strings); the fourth (pText, NULL on both
sides) is compared for real.  The masked asymmetry is not a FINDING:
both sides assert on the same conditions with NULL pText.

Class layout: field_mapped is False -- the layout.py exe-side join
computes m_paletteAffects at this+0x28 (CVidCell's vptr-before-vptr-
less-base rule is not modelled and the CVIDIMG_PALETTEAFFECT type is
unresolved), while exe disassembly and our PDB agree the struct sits
at this+0x2C on BOTH sides with identical member offsets (slots
0x38/0x5C/0x80, periods 0x54/0x78/0x9C, suppressTints 0xA3).  Raw
write comparison at those per-side literal offsets (documented facts
of CVidCell, not of this function) is exact, so the mapping machinery
would only normalize identical addresses.

Returns 'void' -- the slot/new-block/period writes and the presence
or absence of the operator new record carry the verdict.

Second read (2026-12-29), 0x7AD280-0x7AD399 against src/CVidCell.cpp:67-100:
same, no src change (range test `cmp di,[NUM_RANGES]; jb` 0x7AD288-0x7AD28F
is the unsigned USHORT nRangeId < 7; the switch masks to 16 bits 0x7AD2AE
with unsigned `ja` 0x7AD2B6; table 0x7AD388 = tints/adds/lights/adds; each
arm tests the slot, calls new(4), stores it, RELOADS the slot, stores the
dword colour and the byte period -- the source reloads too).  UtilAssert
0x780C00 ends in the virtual ShutDown call 0x780C67 and `jmp 0x7E9BB9`
(_purecall): it never returns, so the exe-only `add esp,0x10` continuations
0x7AD2A7 and 0x7AD37E are dead code (the two blocks no set reaches; ours,
declared noreturn, has no continuation at all).  CASE GAP closed: the slot
blocks were standalone blk_alloc blocks, a region final_state never
replays, so `*slot = rgbAffectColor` (0x7AD2EB/0x7AD327/0x7AD35D) was
carried by the write sequence only -- a side skipping it read EQUAL(state),
not DIFF.  Both blocks now sit inside the emu `this` (0x110 = new block,
0x114 = pre-existing block), seeded with garbage, this_init re-snapshotted
after the seeds.  Proof: a different content given to ONE side's new block
reads EQUAL on all 23 new-path sets (both store the colour over it) and
DIFF on the 6 reuse sets (the cell is compared); a one-sided stale colour
in the reused block reads EQUAL on all 6 reuse sets; a one-sided seed in an
unwritten cell reads DIFF on all 29 non-assert sets.  Six more sets: BYTE
truncation with a non-zero low byte (0x1FF -> 0xFF, one per arm), a stale
block overwritten with 0 and with 0xDEADBEEF, type 3 on a fresh slot at
range 6.  29 -> 35 sets, 35 EQUAL, 17/19 blocks.  NOT TESTED: a failing
operator new (throws), the real UtilAssert body.
"""

CASE = {
    'name': 'CVidCell::AddRangeAffect',
    'short': 'VidCell::AddRangeAffect',
    'exe': 0x7AD280,
    'ours': 'CVidCell::AddRangeAffect',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x120,
    'members': (),
    'field_mapped': False,
    'extra': {'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'new_orig': 0x7FC95B,
              'new_ours': ('map', '??2@YAPAXI@Z')},
    'returns': 'void',
}

# palette-affect struct at this+0x2C on BOTH sides (PDB + exe disasm);
# the raw offsets below are identical per side, so no per-side dict:
#   tints  slots this+0x38 + 4*id   periods this+0x54 + id
#   adds   slots this+0x5C + 4*id   periods this+0x78 + id
#   lights slots this+0x80 + 4*id   periods this+0x9C + id
_SLOT = {'tints': 0x38, 'adds': 0x5C, 'lights': 0x80}
_PERIOD = {'tints': 0x54, 'adds': 0x78, 'lights': 0x9C}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x120)
    # second read: the slot blocks live INSIDE the emu `this` (cells
    # 0x114 = pre-existing block, 0x110 = operator-new return; neither is
    # touched by the function otherwise).  final_state only replays the
    # 'this'/'arg:'/'heap' regions, so with standalone blk_alloc blocks the
    # `*slot = rgbAffectColor` store (0x7AD2EB/0x7AD327/0x7AD35D) was in no
    # compared state: a side that skipped it read EQUAL(state), not DIFF.
    oldblk = this + 0x114  # pre-existing slot block (reuse-path sets)
    newblk = this + 0x110  # operator-new stub return, same both sides
    atype = blk_alloc(4)
    rid = blk_alloc(4)
    color = blk_alloc(4)
    period = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x120,
                [('nAffectType', atype, 4, 'val'),
                 ('nRangeId', rid, 4, 'val'),
                 ('rgbAffectColor', color, 4, 'val'),
                 ('pulsePeriod', period, 4, 'val')])
    # blk_alloc memory is uninitialised: zero all 21 slot dwords, fill
    # the period arrays with garbage so a missing write is visible
    for arm in _SLOT:
        m.uc.mem_write(this + _SLOT[arm], struct.pack('<7I', *([0] * 7)))
        m.uc.mem_write(this + _PERIOD[arm], b'\x55' * 7)
    m.uc.mem_write(newblk, b'\x5a\x5a\x5a\x5a')   # uninitialised new block
    m.uc.mem_write(oldblk, b'\xa5\xa5\xa5\xa5')   # stale colour of the old block
    # this_init was snapshotted (all zero) in Machine.__init__, before the
    # seeds above: re-snapshot, else a store of 0 into slot/period cells
    # (and the garbage seeds) is invisible to the compare
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))
    pre = inp.get('pre')            # ('tints'|'adds'|'lights', id)
    if pre:
        base, pid = _SLOT[pre[0]], pre[1]
        m.uc.mem_write(this + base + 4 * pid, struct.pack('<I', oldblk))
    m.set_arg('nAffectType', 0, struct.pack('<I', inp['t'] & 0xFFFFFFFF))
    m.set_arg('nRangeId', 0, struct.pack('<I', inp['rid'] & 0xFFFFFFFF))
    m.set_arg('rgbAffectColor', 0, struct.pack('<I', inp['color'] & 0xFFFFFFFF))
    m.set_arg('pulsePeriod', 0, struct.pack('<I', inp['period'] & 0xFFFFFFFF))
    # noreturn on both sides -- see docstring; masked per-image args
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, None]})
    # scalar new(4): default ret = the pre-allocated block so the
    # following *slot = color write lands somewhere comparable.
    # pop MUST be 0: __cdecl operator new leaves the argument to the
    # caller's own `add esp,4` (exe 0x7AD2D9, ours the same) -- a
    # callee-pop stub here double-pops and shifts every later
    # esp-relative read one slot (the exe's [esp+0x14] color read and
    # the epilogue's ret both go off by 4; ours' ebp frame hides it)
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['new_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0,
                'default': {'ret': newblk}})
    return m


import struct


def _s(**kw):
    base = dict(t=0, rid=1, color=0x12345678, period=0x2A, pre=None)
    base.update(kw)
    return base


SETS = {
    # every arm x fresh slot (NULL -> operator new recorded) at the
    # 0 and 6 range edges
    't0-id0-new': _s(t=0, rid=0),
    't0-id6-new': _s(t=0, rid=6),
    't1-id0-new': _s(t=1, rid=0),
    't1-id6-new': _s(t=1, rid=6),
    't2-id0-new': _s(t=2, rid=0),
    't2-id6-new': _s(t=2, rid=6),
    't3-id0-new': _s(t=3, rid=0),
    't3-id6-new': _s(t=3, rid=6),
    # pre-seeded slot: reuse, NO new call, colour lands in the old
    # block, [slot] unchanged
    't0-id3-reuse': _s(t=0, rid=3, pre=('tints', 3)),
    't1-id2-reuse': _s(t=1, rid=2, pre=('adds', 2)),
    't2-id4-reuse': _s(t=2, rid=4, pre=('lights', 4)),
    't3-id5-reuse': _s(t=3, rid=5, pre=('adds', 5)),
    # 16-bit masking of both word arguments (exe and 0xffff / movzx)
    'type-high-bits': _s(t=0x10002, rid=1),          # low word 2 -> lights
    'type-high-bits-adds': _s(t=0x10001, rid=1),     # low word 1 -> adds
    'id-high-bits': _s(t=0, rid=0x10003),            # id 3, tints
    'id-high-bits-max': _s(t=0, rid=0xFFFF0006),     # id 6, tints
    # the default arm: type 4, 0xFFFF, and 0x10004 (mask BEFORE cmp)
    'default-type4': _s(t=4),
    'default-type-ffff': _s(t=0xFFFF),
    'default-type-0x10004': _s(t=0x10004),
    # range violations: UtilAssert fires before any slot access
    'id-7-tints-assert': _s(t=0, rid=7),
    'id-ffff-adds-assert': _s(t=1, rid=0xFFFF),      # high bits AND violation
    'id-7-lights-assert': _s(t=2, rid=7),
    # period is a BYTE argument: 0xFF stored, 0x100 truncates to 0
    'period-max': _s(t=0, rid=2, period=0xFF),
    'period-high-bits-zero': _s(t=0, rid=5, period=0x100),
    'period-max-adds': _s(t=1, rid=6, period=0xAB),
    'period-max-lights': _s(t=2, rid=6, period=0xCD),
    # colour extremes on every arm
    'color-ffffffff': _s(t=0, rid=4, color=0xFFFFFFFF),
    'color-80000000': _s(t=1, rid=1, color=0x80000000),
    'color-0': _s(t=2, rid=3, color=0),
    # second read: BYTE truncation with a non-zero low byte (0x100 -> 0
    # above could also be read as "period ignored"), reuse of a stale block
    # (0xA5 -> colour), and type 3 on a fresh slot at the last range
    'period-1ff-tints': _s(t=0, rid=1, period=0x1FF),
    'period-1ff-adds': _s(t=1, rid=1, period=0x1FF),
    'period-1ff-lights': _s(t=2, rid=1, period=0x1FF),
    'reuse-stale-color-0': _s(t=0, rid=6, pre=('tints', 6), color=0),
    'reuse-stale-color-adds': _s(t=3, rid=0, pre=('adds', 0), color=0xDEADBEEF),
    't3-id6-fresh-lights-untouched': _s(t=3, rid=6),
}
