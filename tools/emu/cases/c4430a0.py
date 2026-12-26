"""0x4430A0 CColorEffects::Unmarshal -- rebuild the tint-effect list from
the packed 8-byte save-file records.

Vanilla 0x4430A0-0x443124 (0x84 B, thiscall ret 8):
UTIL_ASSERT(nSize % 8 == 0) (0x4430b4..0x4430c9, line 0x16d, strings
0x8a7d90/0x8a7d38, call 0x780c00 -- not driven, ExtendTable precedent);
count = nSize/8 (`shr esi,3` 0x4430ab, `test al,7` 0x4430ae);
empty skip (0x4430cc jle); per iteration @0x4430d5:
  operator new(8)  (call 0x7fc95b @0x4430d7, cdecl `add esp,4`);
  NULL check (je 0x4430fc -- unreachable through the bump stub);
  inlined CColorEffect ctor defaults: m_effectType = byte [0x8483d0]
  (0xFF) @0x4430e3/0x4430e9, m_range = 0 @0x4430eb, m_tintColor = 0
  @0x4430ef, m_periodLength = 1 @0x4430f6;
  two dword copies from the record: [ebp+edx*8] -> [eax] @0x443101/
  0x443105 and [ebp+edx*8+4] -> [eax+4] @0x443107/0x44310e -- the packed
  record layout equals the packed struct layout (CColorEffects.h
  static_asserts: m_tintColor at +2, m_periodLength at +6);
  AddTail(elem): push eax @0x44310b, mov ecx,ebx @0x44310c, call
  0x7fbe4e (CObList::AddTail, thiscall callee pops 4) @0x443111.
  The exe never clears the list first -- pure append.
Ours (map ?Unmarshal@CColorEffects@@QAEXPAEI@Z, 0x4a7960): same shape --
assert arm 0x4a79cc..0x4a79e2 (line 0xc1, call 0x4069ec), `shr ebx,3`
0x4a796f, empty skip 0x4a7974, loop @0x4a7980: call 0x408652 -> jmp
??2@YAPAXI@Z 0xb9bed5 (op new, cdecl); REAL out-of-line ctor call
0x405cbd -> jmp ??0CColorEffect@@QAE@XZ 0x4a7210 (`mov word [ecx],0xff`
0x4a7210, `mov dword [ecx+2],0` 0x4a7217, `mov byte [ecx+6],1`
0x4a721e); field copies byte/byte/dword/byte (0x4a79a0/0x4a79a6/
0x4a79ab/0x4a79b2); AddTail via call 0x41df0c -> jmp
?AddTail@CPtrList@@QAEPAU__POSITION@@PAX@Z 0x901ee0 @0x4a79b8.

Verdict: EQUAL(state) expected -- same final bytes but different store
granularity on two lanes: (a) ctor defaults (exe 4 stores incl. the
[0x8483d0] constant load vs ours' merged `word 0xff` + dword + byte),
(b) record copies (exe 2 dwords vs ours byte+byte+dword+byte).
AddTail is stubbed COMPARED (no action) on both sides: the row's
observable is the per-element (this, CColorEffect*) sequence and the
loop count; the node-allocation machinery behind it (exe VC6 MFC plex
freelist vs ours' compat per-node `new CNode`) is compat-shim scope,
not this row's semantics (c443650 family note, c4808a0 precedent).
operator new is stubbed bump_new on both sides so the per-element
8-byte allocations land at identical addresses (c4808a0 rule).

this_size 0x1C (vptr + CList head/tail/count/free/blocks, c443650
layout); _build zeroes it -> the planted empty list is implicit, and
with AddTail stubbed it stays so.  Returns 'void'.  Sets vary the
record stream (count 0/1/3/5, tint values crossing the +2 dword
boundary, 0x00/0xFF extremes, period 0 and 0xFF).
"""

import struct

EXE_NEW = 0x7FC95B
EXE_ADDTAIL = 0x7FBE4E      # VC6 CObList::AddTail

CASE = {
    'name': 'CColorEffects::Unmarshal',
    'short': 'CColorEffects::Unmarshal',
    'exe': 0x4430A0,
    'ours': '?Unmarshal@CColorEffects@@QAEXPAEI@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    # No vptr or image-pointer stores in this row -- only byte constants
    # and record bytes.  vptr_norm's zap pass (machine.py zeroes every
    # this/heap write whose VALUE lands in [image_base, base+span]) would
    # corrupt the exe's dword record copies whose VALUES happen to fall in
    # that range (0x00808000 / 0x007FFFFF in the five-record set) while
    # ours' finer-grained copies of the SAME bytes survive, i.e. a fixture
    # artifact, not a behavioral difference.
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
    n = len(recs) * 8
    buf = blk_alloc(n)
    ncell = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C,
                [('pData', buf, n, 'ref'), ('nSize', ncell, 4, 'val')])
    m.uc.mem_write(ncell, struct.pack('<I', n))
    for i, (typ, rng, tint, period) in enumerate(recs):
        m.uc.mem_write(buf + i * 8,
                       struct.pack('<BBIB', typ, rng, tint, period))

    # operator new -- bump_new keeps the per-element 8-byte allocations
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
    # one record: tint crossing bytes 2..5, period 6.
    'one': {'recs': ((5, 0x40, 0x00102030, 6),)},
    # three records: ctor-default overwrites (0xFF type, 0 tint), all-zero
    # fields, 0xFF period.
    'three': {'recs': ((0xFF, 0xFF, 0x00000000, 1),
                       (0, 0, 0xFFFFFF00, 0xFF),
                       (1, 2, 0x11223344, 3))},
    # five records: tint 0xFF0000FF straddles the dword boundary, extremes
    # on every field, tint bit31 set.
    'five': {'recs': ((2, 0x10, 0xFF0000FF, 0),
                      (3, 0x20, 0xAABBCCDD, 1),
                      (4, 0x30, 0x00000001, 2),
                      (0x7F, 0x7F, 0x80000000, 0x80),
                      (0x80, 1, 0x7FFFFFFF, 0x7F))},
}
