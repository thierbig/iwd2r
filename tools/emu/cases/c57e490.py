"""0x57E490 CProjectileSpellHit::CProjectileSpellHit(this, CString, &ve) --
DecodeSpellHitProjectile's projectile ctor (vtable 0x851234, evidence
docs/evidence/57E490.md).

Vanilla: builds the resource-key CString temp IN the caller's param slot via
CString_Construct 0x7FCC88 (ecx=&param slot, key dword), converts it to a
stack CResRef through 0x78A970 -> 0x78ACC0 (len at [data-8], min(len,8)
copy, zero pad, a-z uppercase, written to BOTH this and the out-local),
pushes the two by-value CResRef dwords to the CProjectileSingleTarget base
ctor 0x578110 (ret 8), destroys the temp with 0x7FCC1A, then stamps the
derived fields: +0x2AE=0 +0x2AF=0 +0x2B0=0 +0x2B4=0 +0x2B8=1 +0x2B9=1
(dword +0x1D4=0 WORD +0x1D8=1 byte +0x16A=0 dword +0x1C2=0), vtable, and
copies the first 12 bytes of the IcewindCVisualEffect ref to +0x2A2/+0x2A6/
+0x2AA.  eax = this, ret 8.

Ours (0x6E2EC0): same shape -- CResRef(sResRef) temp through the real
0x6EE5B0 -> 0x6EE6A0 chain (semantic twin of 0x78A970/0x78ACC0: len at
[data-8], min(len,8) via memcpy IAT, movq zero pad, same uppercase rule,
dual store to the temp and the out-local), pushes the temp's two dwords to
our base ('map' ??0CProjectileSingleTarget@@QAE@VCResRef@@@Z, ret 8), then
the same stamps at our offsets (+0x2BC/+0x2C0/+0x2C4/+0x1E0/+0x1E6/+0x17C/
+0x1D8, ve movq+dword to +0x2B0/+0x2B8), destroys the by-value CString
param (callee-side, ??1CString@@QAE@XZ), eax = this, ret 8.

Input shape: every registered arg block is pushed as one argument, so
exactly two blocks -- ('sResRef', 0x20 bytes, 'val') then ('ve', 12 bytes,
'ref') -- give the ctor its (CString, const ve&) pair.  'val' pushes the
block's FIRST DWORD, which is laid out as the VC6 by-value CString's
m_pchData: [X] = X+0x10 (pushed = the char-data pointer D), header
{nRefs,len,alloc} at X+4/X+8/X+0xC so len sits at D-8 = X+8, chars at
X+0x10 = D.  Both sides then read the same bytes: ours' reference chain
(&param slot -> CResRef(const CString&) worker) ends at the slot content D
and reads len at D-8; the exe's arg IS the char* key, and the
CString_Construct stub takes deref=False so the param-slot temp's m_pchData
= D -- its conversion reads the identical len/data.  Both CResRef
conversions run REAL, so the by-value CResRef dwords reaching the base
ctor prove len-at-[ptr-8], min(len,8) cap, zero pad and a-z uppercase
agree.

Stubbing (representation plumbing only):
- base ctor: NOT inline_ok -- the by-value CResRef dwords are THE compared
  observable (see above).
- exe CString_Construct: 'assign_ecx' + deref=False + inline_ok -- the arg
  value is already the char-data pointer (see Input shape); kills
  AllocBuffer/lstrlenA/memcpy allocator plumbing so no exe-only heap
  writes exist (the heap region is compared).  The m_pchData store lands
  in the dropped stack region.
- both CString dtors: inline_ok no-op (exe 0x7FCC1A on the stack temp,
  ours' compat dtor on the by-value param) -- symmetric suppression of the
  refcount/free tail; both temps live in stack regions and the seeds are
  read-only, so nothing observable is lost.
- ours memcpy IAT slot: action 'copy' + inline_ok (exe lowers the same copy
  to inline rep movsd); one-sided call kept out of calls_eq while the copy
  itself still happens.

field_mapped through CProjectileSingleTarget/CProjectile (m_visualEffect
+0x2A2, field_1D4/field_1D8/field_1C2/m_bHasHeight, and the six derived
fields the header pins at 0x2AE-0x2B9); the exe's separate byte pairs
(+0x2B8/+0x2B9, +0x2AE/+0x2AF) vs our fused WORD stores and exe's three
dword ve stores vs our movq+dword lower to EQUAL(state,layout) granularity.

Regression fix (2026-12-05): the this fixture was sized for ours' LANDING
layout (0x2D0 = max derived offset 0x2C9 aligned).  The main layout move
(+0xC, the c509730 rot pattern) pushed ours' live derived members past
it -- m_nLoopCount now 0x2D0, the fused m_bPickRandomSequence/
m_bDestroyOnEndOfSequence WORD now 0x2D4/0x2D5 -- and since blk_alloc is
sequential, the two stamp stores landed INSIDE the sResRef arg block and
were recorded as ('arg:sResRef', 0/4) writes.  The this block is now
sized LIVE from the PDB field map (max member end, 4-aligned, floored at
the exe's 0x2D0) on both sides; the offsets themselves were already
live-resolved (field_map).

SETS cover the conversion arms: len 0 (both jle/je zero arms), len 6
(copy + uppercase below the cap), len 12 (min(len,8) truncation + uppercase
at the cap), and an all-zero IcewindCVisualEffect ref against distinctive
dwords.  The seed header shape (nRefs/len/alloc at data-12/8/4) is shared:
VC6 CString_Construct buffers and ours' compat CStringData put nDataLength
at m_pchData-8 identically.

MEASURED (oracle emu, 2026-12-03): EQUAL(state,layout) on all four sets
(calls 1/1; icount 211/162, 92/99, 242/184, 211/162).  The base ctor's
by-value CResRef dwords agree per set: 'AbjurH' -> 0x554A4241/0x00004852
('ABJU','RH\0\0'), empty -> 0/0, 'abcdefghijkl' -> 0x44434241/0x48474645
('ABCD','EFGH', the min(len,8) cap).  m_visualEffect reads back the seed
0x11223344/0x55667788/0x99AABBCC on both sides (ours as one movq =
0x5566778811223344).  What is left agrees in final state: the vtable
store (vptr_norm), field_1D4/field_1D8/field_1C2/m_bHasHeight and the six
derived fields via field_map.  The store order/granularity differs (exe
separate BYTEs +0x2AE/+0x2AF and +0x2B8/+0x2B9 vs our fused WORD stores;
exe three DWORD ve stores vs our movq+dword) -- codegen, not a port
disagreement.  First run note: arg blocks are pushed one-per-block in
registration order, so a three-block first draft silently fed the ctor a
wrong (CString, ve) pair and ran EQUAL vacuously -- the two-block
'val'+'ref' layout above is what makes the observable real.
"""

import struct

CASE = {
    'name': 'CProjectileSpellHit::CProjectileSpellHit',
    'short': 'CProjectileSpellHit::ctor',
    'exe': 0x57E490,
    'ours': 'CProjectileSpellHit::CProjectileSpellHit',
    'convention': 'thiscall',
    'this_class': 'CProjectileSpellHit',
    'this_size': 0x2D0,
    'members': ('m_bDrawBehind', 'm_bLoopingSequence', 'm_nLoopingSequence',
                'm_nLoopCount', 'm_bPickRandomSequence',
                'm_bDestroyOnEndOfSequence', 'm_visualEffect', 'field_1D4',
                'field_1D8', 'field_1C2', 'm_bHasHeight'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {'base_orig': 0x578110,
              'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
              'cstr_ctor_orig': 0x7FCC88,
              'cstr_dtor_orig': 0x7FCC1A,
              'cstr_dtor_ours': ('map', '??1CString@@QAE@XZ'),
              'memcpy_ours': ('import', 'memcpy')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # this_size: the exe max annotation 0x2D0 is the floor; ours' live end
    # comes from the PDB-resolved field map (ctx['our_end'], precomputed on
    # both sides) -- the +0xC layout drift pushed m_nLoopCount to 0x2D0 and
    # the fused TRUE word to 0x2D4/0x2D5, PAST the exe-sized block, so those
    # two stamp stores spilled into the sequentially allocated sResRef arg
    # block and were recorded as 'arg:sResRef' writes (the c509730 rot
    # pattern applied to the block size, not an offset).  Both sides get the
    # same padded block; the exe leaves the tail zeros untouched.
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    s = inp['s']
    # Two pushed args == (CString, const ve&).  'val' pushes the block's
    # first dword = the VC6 by-value CString's m_pchData (X+0x10), so the
    # header {1,len,alloc} at X+4/X+8/X+0xC puts len at data-8 = X+8 and
    # the chars at X+0x10; ours' reference chain ends at the slot content
    # and the exe's Construct stub stores the arg value (deref=False) --
    # both conversions then read the same len/data.
    sr = blk_alloc(0x20)
    ve = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sResRef', sr, 0x20, 'val'), ('ve', ve, 12, 'ref')])
    m.set_arg('sResRef', 0, struct.pack('<Iiii', sr + 0x10, 1, len(s),
                                        len(s)) + bytes(s) + b'\0')
    m.set_arg('ve', 0, struct.pack('<III', *inp['ve']))
    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    if side == 'orig':
        # CString_Construct(key): store the key dword (= our seed data
        # pointer) into ecx (&temp in the param slot); allocator plumbing
        # suppressed, write lands in the dropped stack region.
        m.add_stub({'name': 'CString_Construct', 'kind': 'code',
                    'addr': addrs['cstr_ctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                    'deref': False, 'inline_ok': True})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstr_dtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstr_dtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        # exe lowers the min(len,8) copy to inline rep movsd; ours calls
        # through the IAT -- keep the call out of calls_eq, keep the copy.
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    'set1-abjurh': dict(s=b'AbjurH',
                        ve=(0x11223344, 0x55667788, 0x99AABBCC)),
    'set2-empty': dict(s=b'',
                       ve=(0x11223344, 0x55667788, 0x99AABBCC)),
    'set3-long': dict(s=b'abcdefghijkl',
                      ve=(0x11223344, 0x55667788, 0x99AABBCC)),
    'set4-vezero': dict(s=b'AbjurH', ve=(0, 0, 0)),
}
