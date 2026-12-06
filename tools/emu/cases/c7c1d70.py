"""0x7C1D70 CVidPolyEdgeCache::CVidPolyEdgeCache -- the static-exit
poly-edge-cache constructor: CPtrList(10) base + embedded CCriticalSection.

Evidence (docs/evidence/7C1D70.md) + listing (annotate): SEH frame (push -1
/ handler 0x845C28 / fs:[0] chain); esi = this; push 0xA; call the CPtrList
constructor 0x7FB239 (thiscall, callee pops the 4-byte block-size arg; it
zeros +4..+0x14, stores the CObject vtable 0x85f9a0 at +0 and 10 at +0x18,
all emu-runnable); vtable 0x85EB34 into this+0 (the during-construction
CPtrList vtable); edi = this+0x1C; push 0; call the CCriticalSection
constructor helper 0x7E6C5E (thiscall, ret 4 -- three instructions: zero
m_hObject at this+0x20 and store the CSyncObject vtable 0x85FC44 at
this+0x1C); vtable 0x848218 (CSyncObject) over this+0x1C; edi += 8 ->
this+0x24; InitializeCriticalSection(this+0x24) through the KERNEL32 IAT
slot 0x8472D4 (stdcall); final vtable 0x85EB24 into this+0; unwind; bare
ret with eax = this (the caller is the static initializer 0x7C0CC5, same
as ours').  Both callees run for real in the emulator -- only the
InitializeCriticalSection IAT slot stays stubbed (an unstubbed KERNEL32
IAT jump goes to garbage).

Ours is the anonymous-namespace CVidPolyEdgeCache ctor of src/CVidPoly.cpp
(requested by the build-independent friendly name -- the MSVC anon-ns hash
in the decorated symbol ??0CVidPolyEdgeCache@?A0x<hash>@@QAE@XZ is
build-specific and truth._map_matches wildcards it; this case used to
hard-code ?A0x578baf65 and died on the next rebuild).  Compiled ctor
(disasm 0x8477a0, current build): SEH frame + /GS cookie; NSDMI zero
stores +4..+0x14 and 10 at +0x18 (the CPtrList(10) base inlined); the
FINAL vtable at +0 (one store -- the compiler folded the base vtable
stores); the CCriticalSection vtable at +0x1C; operator new(0x30) through
an ILT thunk to ??2@YAPAXI@Z, whose result is zeroed and then receives
the fully-inlined std::recursive_mutex init (the 0x102 mutex-type and
-1 thread-id stores; no out-of-line mutex-ctor call in this build) with
a NULL arm storing 0 at +0x20; the heap pointer into m_pvMutex at
this+0x20; eax = this.

LAYOUT now matches: compat/mfc_sync.h's CCriticalSection is 32 bytes
(vptr + m_pvMutex + reserved m_sect[24]) at this+0x1C on both sides, so
sizeof CVidPolyEdgeCache is 0x3C on both sides -- the crit-at-ours+0x10 /
0x44-vs-0x3C drift the committed dtor row c7c0cf0 records is FIXED by
main's compat layout and that row gets its rework separately.

MEASURED RESULT -- DIFF, honestly (run 2026-12-05, fresh --build, current
map hash ?A0x93688776; the friendly 'ours' name resolved through it, where
the old hard-coded ?A0x578baf65 died).  Three measured components:

1. write ORDER differs but the store SET is identical: the exe's real
   CPtrList ctor 0x7FB239 emits its zero-stores +0xC/+0x10/+8/+4 in its
   own order with the during-construction vtable stores interleaved
   (five stores 0x85f9a0/0x85EB34/0x85FC44/0x848218/0x85EB24, two of them
   overwrites at +0 and +0x1C), ours emits the same values in ascending
   NSDMI order with the compiler-folded single final vtable at +0 and
   the crit vtable at +0x1C -- under 'vptr_norm' all of those zap to 0
   and the final state agrees.
2. final `this` state differs in exactly ONE dword: +0x20 -- ours stores
   the operator-new heap pointer there (m_pvMutex, measured 0x11001000),
   the exe's CSyncObject base zeros m_hObject there.  Bytes 0x21/0x23
   differ; everything else (zeros +4..+0x14, 10 at +0x18, reserved
   m_sect +0x24..+0x3B at seed zeros) matches.
3. the heap block behind m_pvMutex: ours zeroes the 48-byte operator-new
   block and inlines the std::recursive_mutex init (0x102 mutex-type at
   +0, -1 owner at +0x28), the exe writes no heap at all.

That is the documented CCriticalSection shim substitution itself
(compat/mfc_sync.h) -- no sanctioned mechanism reconciles it: stubbing
ours' operator new to 0, or masking the +0x20 dword, is precisely the
"seed or size the sides differently to hide a known difference" the
brief forbids.  The case is committed anyway, c4028a0 precedent, as the
honest executable record of the standing divergence -- NOT passed to
--write-evidence; the row keeps its documented-divergence status.  One
set: the ctor takes no inputs and has no branch arms (a fresh static
object every time).
"""

CASE = {
    'name': 'CVidPolyEdgeCache::CVidPolyEdgeCache',
    'short': 'CVidPolyEdgeCache::ctor',
    'exe': 0x7C1D70,
    'ours': 'CVidPolyEdgeCache::CVidPolyEdgeCache',
    'convention': 'thiscall',
    'this_class': 'CVidPolyEdgeCache',
    'this_size': 0x3C,           # both sides (32-byte CCriticalSection at +0x1C)
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,           # every compared store is an image vtable value
    'extra': {'initcs_orig': 0x8472D4,      # InitializeCriticalSection IAT slot
              'newscalar_ours': ('map', '??2@YAPAXI@Z')},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    if side == 'orig':
        # the real CPtrList ctor 0x7FB239 and CCriticalSection helper
        # 0x7E6C5E run unstubbed (emu-runnable, stores checked above);
        # only the KERNEL32 IAT slot needs a stub
        m.add_stub({'name': 'InitializeCriticalSection', 'kind': 'iat',
                    'addr': addrs['initcs_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'inline_ok': True})
    else:
        # ours' recursive_mutex init is fully inlined; the one call is
        # scalar operator new (through an ILT thunk into the map public)
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['newscalar_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
    return m


SETS = {
    'set1-ctor': dict(),
}
