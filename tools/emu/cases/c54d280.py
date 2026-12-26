"""0x54D280 CSwitchCDStatus::CSwitchCDStatus, differential emu.

Default ctor, thiscall no stack args, returns this.  Exe (0x54D280
listing): array-constructs field_8[4] CVidMosaic (elem 0xb4) through
the MSVC eh-vector-ctor helper 0x7e79d2 (ctor fn 0x7b0aa0, dtor fn
0x7b0b20, stdcall pop 0x14; 0x54D298-B3), then directly constructs
field_2D8/field_38C/field_440 CVidMosaic (0x7b0aa0; 0x54D2B8-E6) and
field_4F4/field_9F4 CVidFont (0x792ca0; 0x54D2EB-306), builds the
embedded CCriticalSection at +0xEF8 -- CSyncObject base ctor 0x7e6c5e
with one stack arg 0, ret 4, which stores the CSyncObject vptr and
clears +4 (0x54D30B-1A) -- then overwrites the CCriticalSection vptr
0x848218 at +0xEF8 (0x54D31F) and calls InitializeCriticalSection
through the IAT slot [0x8472d4] on &this+0xF00 (0x54D325-9), finally
zeroes field_0, field_4, m_bActivateEngine (+0xEF4; 0x54D333-40) and
returns this (0x54D34B).

Ours (??0CSwitchCDStatus@@QAE@XZ, map) is the same call shape: its own
eh-vector helper through ILT 0x40bd39 (same 5-arg stdcall, no caller
clean-up), CVidMosaic via ILT 0x40c8b5 -> ??0CVidMosaic@@QAE@XZ and
CVidFont via ILT 0x414259 -> ??0CVidFont@@QAE@XZ, all at the same
member offsets (the header pins them 0008/02D8/038C/0440/04F4/09F4).
The embedded CCriticalSection is where the images diverge structurally:
the exe embeds the CRITICAL_SECTION inline at +0xF00 (object 0xF18),
ours' compat shim (compat/, off-limits; the leaf divergence adjudicated
in Task 138c) stores its vptr at +0xEF8, heap-allocates a 0x30-byte
CRITICAL_BLOCK with operator new (ILT 0x408652 -> ??2@YAPAXI@Z) and
initialises it there, converging on [esi+0xefc] = block-or-NULL.  Both
shim leaves are stubbed to their agreed no-op intersection, NOT stepped
around silently:
  * exe IAT kernel32!InitializeCriticalSection @0x8472d4: no action,
    single-side inline_ok -- the CRITICAL_SECTION contents are shim
    territory and ours' copy is heap memory, so no object-byte
    comparison of it is possible either way;
  * ours operator new: ret 0, so the shim takes its NULL arm
    (0x7e22ab je 0x7e22e4) and converges on [esi+0xefc] = 0 -- exactly
    the value the exe's CSyncObject base ctor leaves at +4.
The compared claim: the 7 CVidMosaic + 2 CVidFont ctor calls with the
same this addresses (paired compared stubs; the array helper calls the
stub 4x per side), one own-image vptr stored at +0xEF8 (norm_vptr
zeroes the value on both sides), 0 at +0xEFC, and the three zero
stores field_0/field_4/m_bActivateEngine.

Fixture: this = zeroed block (0xF18 exe extent; ours ends at +0xF00).
No inputs -- a default ctor is deterministic, so one set.
"""

CASE = {
    'name': 'CSwitchCDStatus::CSwitchCDStatus',
    'short': 'SwitchCDStatus::ctor',
    'exe': 0x54D280,
    'ours': ('map', '??0CSwitchCDStatus@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSwitchCDStatus',
    'this_size': 0xF18,
    'members': ('field_0', 'field_4', 'm_bActivateEngine'),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'vmos_ctor_orig': 0x7B0AA0,
        'vmos_ctor_ours': ('map', '??0CVidMosaic@@QAE@XZ'),
        'vfont_ctor_orig': 0x792CA0,
        'vfont_ctor_ours': ('map', '??0CVidFont@@QAE@XZ'),
        'initcs_orig': 0x8472D4,        # IAT slot, not code
        'new_ours': ('map', '??2@YAPAXI@Z'),
    },
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    for stub in (
        # the member ctors: same name both sides -> compared call events
        # (7x CVidMosaic incl. the 4 array elements, 2x CVidFont)
        {'name': 'CVidMosaic::ctor', 'kind': 'code',
         'addr': addrs['vmos_ctor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
        {'name': 'CVidFont::ctor', 'kind': 'code',
         'addr': addrs['vfont_ctor_' + side], 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'default': {'ret': 0}},
    ):
        m.add_stub(stub)
    if side == 'orig':
        # exe-only: CRITICAL_SECTION init is compat-shim territory; ours'
        # shim owns its own block on the heap.  inline_ok: excluded from
        # calls_eq (no ours-side counterpart call event).
        m.add_stub({'name': 'kernel32!InitializeCriticalSection',
                    'kind': 'iat', 'addr': addrs['initcs_orig'],
                    'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                    'default': {'ret': 1}, 'inline_ok': True})
    if side == 'ours':
        # ours-only: NULL block -> the compat shim's NULL arm converges on
        # [esi+0xefc] = 0, which is what the exe's CSyncObject base ctor
        # writes at +4.  inline_ok: no exe-side counterpart call event.
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    return m


SETS = {
    'ctor': dict(),
}
