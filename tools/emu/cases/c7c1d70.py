"""0x7C1D70 CVidPolyEdgeCache::CVidPolyEdgeCache -- the static-exit
poly-edge-cache constructor: CPtrList(10) base + embedded CCriticalSection.

Evidence (docs/evidence/7C1D70.md) + listing (annotate): SEH frame (push -1
/ handler 0x845C28 / fs:[0] chain); esi = this; push 0xA; call the CPtrList
constructor 0x7FB239 (thiscall, callee pops the 4-byte block-size arg);
vtable 0x85EB34 into this+0 (the during-construction CPtrList vtable);
edi = this+0x1C; push 0; call the CCriticalSection constructor helper
0x7E6C5E (thiscall, the exe's partially-inlined CCriticalSection ctor --
named CRes_UnknownSubstruct2_Construct in the project's Ghidra naming);
vtable 0x848218 (CSyncObject) into this+0x1C; edi += 8 -> this+0x24;
InitializeCriticalSection(this+0x24) through the KERNEL32 IAT slot
0x8472D4; final vtable 0x85EB24 into this+0; unwind; bare ret with eax =
this (the caller is the static initializer 0x7C0CC5, same as ours').

Ours is the anonymous-namespace CVidPolyEdgeCache ctor (src/CVidPoly.cpp;
mangled ??0CVidPolyEdgeCache@?A0x<hash>@@QAE@XZ -- the MSVC anon-namespace
hash is build-specific, this build's map carries ?A0x578baf65, same hash
the sibling dtor case resolves against):
`: CPtrList(10) {}` -- and the compiled body is the same SHAPE (a CPtrList
vtable store at +0, a CSyncObject vtable store into the embedded
CCriticalSection, the final CVidPolyEdgeCache vtable at +0, eax = this)
but its base and crit-sect construction is the compat shim's, not MFC's:
compat/mfc_list.h's CList ctor ignores the block size and stores nothing
(the shim has no MFC block allocator), and compat/mfc_sync.h's
CCriticalSection is a std::recursive_mutex wrapper whose default ctor
replaces the exe's CRITICAL_SECTION init (no InitializeCriticalSection
call).  That shim substitution is the standing, documented divergence for
this class -- c7c0cf0 (the dtor row, kind: trace) already records its
layout consequence: the crit-sect object sits at ours+0x10 vs exe+0x1C and
sizeof is ours 0x44 vs exe 0x3C.

MEASURED RESULT -- this row is NEEDS-STATE and the case honestly reports
DIFF.  The row's own surface is fine: under 'vptr_norm' the three exe
vtable stores (0x85EB34 / 0x848218 / 0x85EB24 at +0 / +0x1C / +0) and
ours' two (CPtrList at +0, CCriticalSection at +0x10) all zap to 0, and
both sides return eax = this ('ptr', listing 0x7C1DC9 `mov eax, esi`).
The exe-only inline_ok stubs (CPtrList ctor 0x7FB239, the CCriticalSection
helper 0x7E6C5E, the InitializeCriticalSection IAT slot 0x8472D4) filter
its base/crit plumbing from the calls lists; ours needs no stubs -- its
compiled ctor emits no calls at all (icount 22 vs exe 33), because the
CPtrList shim ctor stores nothing and the recursive_mutex init is fully
inlined.  What cannot be reconciled is that shim's real mutex-body
state: ours' inlined init writes _Type 0x102 at this+0x14 and the
thread-id sentinel -1 at this+0x3C, while the exe side can never mirror
those bytes -- its InitializeCriticalSection must stay a stub (an
unstubbed KERNEL32 IAT slot jumps to garbage in the emulator) and the
real Win32 CRITICAL_SECTION would not match the shim's bytes either.
No sanctioned mechanism excludes those state bytes: field_map cannot
(different crit offsets per side), vptr_keep normalizes store VALUES not
state, zero-seeding is identical on both sides, and shrinking this_size
below 0x14 would also hide the exe's +0x1C CSyncObject vtable store --
exactly the "sizing this to hide a field" the brief forbids.  Per the
c4028a0 precedent (KNOWN LAYOUT DRIFT reported NEEDS-STATE: "Fixing the
layout means ... coordinator scope, not a row fix", evidence left
kind: read-only) the divergence is the standing compat/mfc_sync.h
CCriticalSection substitution -- crit object at ours+0x10 vs exe+0x1C,
sizeof ours 0x44 vs exe 0x3C, already recorded on the committed dtor
row c7c0cf0 -- not a porting error in this function (`: CPtrList(10) {}`
is a faithful reconstruction).  Fixing it means re-shaping the shared
MFC sync shim: coordinator scope that would invalidate c7c0cf0's
committed trace, so the row stays out of --write-evidence.  The case is
committed anyway, c4028a0-style, as the honest executable record of the
drift -- there it stayed EQUAL(state) because the drifted flag sat above
this_size; here the mutex-body bytes land inside the object, so the
verdict is DIFF.

One set: the ctor takes no inputs and has no branch arms (a fresh static
object every time), so there are no edge inputs to cover.
"""

CASE = {
    'name': 'CVidPolyEdgeCache::CVidPolyEdgeCache',
    'short': 'CVidPolyEdgeCache::ctor',
    'exe': 0x7C1D70,
    'ours': '??0CVidPolyEdgeCache@?A0x578baf65@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CVidPolyEdgeCache',
    'this_size': 0x48,           # exe real 0x3C, ours 0x44 (crit-sect shapes differ)
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # every compared store is an image vtable value
    'extra': {'ptrctor_orig': 0x7FB239,     # CPtrList::CPtrList(int)
              'helper_orig': 0x7E6C5E,      # CCriticalSection ctor helper
              'initcs_orig': 0x8472D4},     # InitializeCriticalSection IAT slot
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # -- exe-only base/crit plumbing, hidden as inline_ok on its side --
    if side == 'orig':
        m.add_stub({'name': 'CPtrList::CPtrList', 'kind': 'code',
                    'addr': addrs['ptrctor_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'CCriticalSection::CCriticalSection', 'kind': 'code',
                    'addr': addrs['helper_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': addrs['initcs_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
