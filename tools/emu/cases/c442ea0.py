"""0x442EA0 CColorRanges::Unmarshal -- rebuild the color-range list from
the packed 2-byte save-file records (clone of the 0x4430A0 shape).

Vanilla 0x442EA0-0x442F08 (0x68 B, thiscall ret 8):
UTIL_ASSERT(nSize % 2 == 0) (0x442eb3..0x442ec8, line 0xaa, strings
0x8a7d38/0x8a7d6c, call 0x780c00 -- not driven, ExtendTable precedent);
count = nSize/2 (`shr esi,1` 0x442eab, `test al,1` 0x442ead);
empty skip (0x442ecd jle); per iteration @0x442ed4:
  operator new(2)  (call 0x7fc95b @0x442ed6, cdecl `add esp,4` 0x442edb);
  NULL check (je 0x442ee0 -> xor eax,eax @0x442eeb -- unreachable through
  the bump stub);
  inlined CColorRange ctor defaults: m_range = 0 @0x442ee2, m_color = 0
  @0x442ee5 (two byte stores);
  word record copy: `movsx ecx,di` @0x442eed, `mov dx,[ebx+ecx*2]`
  @0x442ef0, `mov [eax],dx` @0x442ef7 -- the packed 2-byte record layout
  equals the packed struct layout (m_range at +0, m_color at +1);
  AddTail(elem): push eax @0x442ef4, mov ecx,ebp @0x442ef5, call
  0x7fbe4e (CObList::AddTail, thiscall callee pops 4) @0x442efa.
  The exe never clears the list first -- pure append.
Ours 0x4a7a10-0x4a7a65 (map ?Unmarshal@CColorRanges@@QAEXPAEI@Z, ret 8):
assert arm `test bl,1; jne 0x4a7a68` (0x4a7a1a, line 0x51 strings
0xc4dba0/0xc4dbc8, call 0x4069ec -- not driven); `shr ebx,1` 0x4a7a1f;
empty skip (je 0x4a7a62 @0x4a7a21); per iteration @0x4a7a27:
  operator new(2) (call 0x408652 -> jmp ??2@YAPAXI@Z 0xb9bed5 @0x4a7a29);
  NULL check (je 0x4a7a43 -> xor ecx,ecx -- unreachable through the bump
  stub);
  REAL out-of-line CColorRange ctor: mov ecx,eax 0x4a7a38, call
  0x41ee89 -> jmp ??0CColorRange@@QAE@XZ 0x4a7280 @0x4a7a3a, whose whole
  body is ONE merged word store `mov word [ecx],0` (both defaults);
  record copies: TWO byte copies movzx/mov @0x4a7a45/0x4a7a48 and
  0x4a7a4a/0x4a7a4e;
  AddTail: push ecx 0x4a7a51, mov ecx,edi 0x4a7a52, call 0x41df0c ->
  jmp ?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z 0x901ee0 @0x4a7a54;
  add esi,2 / sub ebx,1 @0x4a7a59/0x4a7a5c, ret 8 @0x4a7a65.

Verdict: EQUAL(state) expected -- same final bytes but different store
granularity on two lanes: (a) ctor defaults (exe two byte stores
@0x442ee2/0x442ee5 vs ours one merged word 0x4a7280), (b) record copies
(exe one word @0x442ef0/0x442ef7 vs ours two bytes 0x4a7a45-0x4a7a4e).
AddTail is stubbed COMPARED (no action) on both sides: the row's
observable is the per-element (this, CColorRange*) sequence and the
loop count; the node-allocation machinery behind it (exe VC6 MFC plex
freelist vs ours' compat per-node `new CNode`) is compat-shim scope,
not this row's semantics (c443650 family note, c4430a0/c4808a0
precedent).  operator new is stubbed bump_new on both sides so the
per-element 2-byte allocations land at identical addresses.

this_size 0x1C: CColorRanges is a CPtrList like CColorEffects (exe ctor
0x448430 = CPtrList member ctor 0x7fb239 + vptr 0x8485a4); _build zeroes
it -> the planted empty list is implicit, and with AddTail stubbed it
stays so.  Returns 'void'.  Sets vary the record stream (count 0/1/3/5,
0x00/0xFF extremes, high-bit colors).
"""

import struct

EXE_NEW = 0x7FC95B
EXE_ADDTAIL = 0x7FBE4E      # VC6 CObList::AddTail

CASE = {
    'name': 'CColorRanges::Unmarshal',
    'short': 'CColorRanges::Unmarshal',
    'exe': 0x442EA0,
    'ours': '?Unmarshal@CColorRanges@@QAEXPAEI@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    # No vptr or image-pointer stores in this row (see c4430a0): the
    # vptr_norm zap pass would corrupt dword/word record-copy VALUES that
    # happen to fall in the image range -- fixture artifact.
    'vptr_norm': False,
    'extra': {
        'new_orig': EXE_NEW,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addtail_orig': EXE_ADDTAIL,
        'addtail_ours': ('map', '?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    recs = inp['recs']
    n = len(recs) * 2
    buf = blk_alloc(n)
    ncell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pData', buf, n, 'ref'), ('nSize', ncell, 4, 'val')])
    m.uc.mem_write(ncell, struct.pack('<I', n))
    for i, (rng, color) in enumerate(recs):
        m.uc.mem_write(buf + i * 2, struct.pack('<BB', rng, color))

    # operator new -- bump_new keeps the per-element 2-byte allocations
    # at identical addresses on both sides (c4808a0 rule).
    new_common = {'name': 'operator new', 'kind': 'code', 'conv': 'cdecl',
                  'nargs': 1, 'pop': 0, 'arg_masks': [None],
                  'action': 'bump_new'}
    m.add_stub(dict(new_common, addr=addrs['new_orig']))
    m.add_stub(dict(new_common, addr=addrs['new_ours']))
    # CObList/CPtrList::AddTail -- COMPARED, no action: the compared call
    # carries (this, elem); node allocation is out of scope (docstring).
    at_common = {'name': 'CObList::AddTail', 'kind': 'code',
                 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                 'arg_masks': [None]}
    m.add_stub(dict(at_common, addr=addrs['addtail_orig']))
    m.add_stub(dict(at_common, addr=addrs['addtail_ours']))
    return m


SETS = {
    # nSize 0: count 0, no loop, no calls.
    'empty': {'recs': ()},
    # one record.
    'one': {'recs': ((0x30, 0x40),)},
    # three records: all-zero fields, 0xFF extremes.
    'three': {'recs': ((0xFF, 0xFF), (0, 0), (1, 0x80))},
    # five records: high-bit colors, range 0xFF (SetColorRangeAll sentinel),
    # color 0xFF with range 0.
    'five': {'recs': ((2, 0x10), (0x3F, 0xC0), (0, 0xFF), (0xFF, 0),
                      (0x7F, 0x81))},
}
