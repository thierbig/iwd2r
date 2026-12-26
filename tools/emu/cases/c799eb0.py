"""0x799EB0 CVidMode::~CVidMode.

Differential checks for the video-mode destructor (virtual, `ret`, void):
  * the image-global side effect CVidMode::bInitialized = 0 (exe
    [0x8FB968] <- ebx=0 @0x799EE2; ours [its own-image static] <- 0
    @0x83905C), compared by image_watch
  * the disposable-texture list teardown at +0x6a: exe calls
    CObList_Destruct 0x7FB298 (real) -> CObList::RemoveAll 0x7FB278
    (real; zero-seeded list => its free-helper 0x7FB7C8 returns on
    `test ecx,ecx` @0x7FB7C8), ours calls its CList<void*,void*> dtor
    0x46b380 (real; null-head walk skipped, three zero stores)
  * both CCriticalSection members torn down in reverse declaration
    order (+0x4a then +0x28; MSVC destroys members backwards in both
    compilers)

Deviations, all documented ours-side adaptations rather than behaviour:
  * the exe tears a CS member down INLINE: vtable store 0x848218
    (@0x799EFD / @0x799F1B), `call ebx` through the IAT DeleteCriticalSection
    slot 0x8472D0 (@0x799F04 / @0x799F22) on cs+8, then CSyncObject::
    ~CSyncObject 0x7E6C89 (vtable store 0x85FC44; closes [cs+4] only when
    non-null -- the ctor-fresh seed keeps that CloseHandle branch dead).
    ours' CS dtor is an inline COM stack: vtable store 0xC4B6B4
    (@0x839070 / @0x839081) + `operator delete(m_pvMutex, 0x30)`
    (@0x839077 / @0x839088 -> thunk -> MSVCRT delete_scalar_size 0xB9BDA3
    -> free 0xB9CC75 -> jmp [IAT 0x1036BC8]) -- a software recursive_mutex,
    no OS call.  So: DeleteCriticalSection + CloseHandle are stubbed
    orig-side only (inline_ok, disclosed); ours stubs the CRT free
    import (inline_ok, no-op) because the kernel32 heap back end is not
    mapped.  Neither stub is same-name on both sides, so the compared
    streams carry none of them -- the CS teardown is state-pinned
    (vtable stores zapped by vptr_norm on both sides; m_pvMutex/HANDLE
    dwords stay 0 on both sides).
  * the list teardown runs REAL both sides on a ctor-fresh (empty)
    list: final state = links/count zeroed, m_nBlockSize kept (exe
    RemoveAll never writes +0x82; ours' RemoveAll never writes
    m_nBlockSize), which the seeds pin per side (exe +0x82 literal;
    ours' nested offset).

The seeds vary the list block size (0xa ctor default / 0x14 / 1) to
show it survives the teardown untouched, and preset bInitialized = 1
in one set so the dtor's zero store is observable (1 -> 0) through the
image lane; without the preset both sides run 0 -> 0 and the lane
would only catch a WRONG-value store, not a missing one.

vptr_norm zeroes each side's own-image vtable stores (exe writes five:
this @0x799ECF, both CS members, CSyncObject twice; ours writes three:
this @0x839053, both CS members, plus the two the CList dtor writes
into the list base 0xC498A8/0xC49894).  The dtor returns void on both
sides (exe epilogue is `add esp,0x10; ret` @0x799F39..3C with no eax
epilogue; ours is `pop esi; ret` @0x839090 -- eax holds unrelated
scratch on both sides), so 'returns': 'void' skips the eax compare.
"""

import struct
from pathlib import Path

pack = struct.pack

CASE = {
    'name': 'CVidMode::~CVidMode',
    'short': 'dtor: bInitialized=0, empty-list teardown, CS members '
             '+0x4a/+0x28, void return',
    'exe': 0x799EB0,
    'ours': 'CVidMode::~CVidMode',
    'convention': 'thiscall',
    'this_class': 'CVidMode',
    'this_size': 0xF4,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'image': [
        {'name': 'bInitialized', 'orig': 0x8FB968,
         'ours': ('map', '?bInitialized@CVidMode@@2HA'), 'size': 4},
    ],
    'extra': {
        'delcs_orig': 0x8472D0,   # exe IAT DeleteCriticalSection (ebx @0x799EF4)
        'closeh_orig': 0x847320,  # exe IAT CloseHandle (dead: m_hObject seeds 0)
        'csobjdtor_orig': 0x7E6C89,  # exe CSyncObject::~CSyncObject (runs real)
        'obldtor_orig': 0x7FB298,    # exe CObList_Destruct (runs real)
        'binit_orig': 0x8FB968,
        'binit_ours': ('map', '?bInitialized@CVidMode@@2HA'),
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

# fixture keys: bs (list m_nBlockSize; kept by the teardown on both sides),
# binit (optional pre-run bInitialized value).
SETS = {
    's1_base':         dict(bs=0xa, binit=0),
    's2_binit_preset': dict(bs=0xa, binit=1),
    's3_bs_variant':   dict(bs=0x14, binit=0),
}

_OFFS = {}

_EXE_OFFS = {
    'bs': 0x82,  # CPtrList m_nBlockSize (CObList ctor 0x7FBD0D: +0x18 from base)
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'bs': layout.nested_offset(
                pdb, 'CVidMode',
                ('m_lDisposableTextureIds', 'm_nBlockSize')),
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    # fresh zeroed this block (sizeof(CVidMode) = 0xF4 on both sides;
    # our_end guards against ours' layout growing past the exe's).
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    vm = blk_alloc(size)

    m = Machine(side, pe, addrs[side], 'thiscall', vm, CASE['this_size'], [])

    # ctor-fresh list: links/count zero (the zeroed block), block size set;
    # the teardown keeps it on both sides.
    m.uc.mem_write(vm + off['bs'], pack('<I', inp['bs']))

    # bInitialized preset => the dtor's zero store is observable 1 -> 0
    # through the image lane.
    if inp['binit']:
        m.uc.mem_write(addrs['binit_' + side], pack('<I', inp['binit']))

    if side == 'orig':
        # The exe loads the IAT slot into ebx (@0x799EF4) and calls it
        # inline BEFORE the CSyncObject dtor calls -> required stub;
        # kernel32 exports are stdcall (callee pops its one arg).
        m.add_stub({'name': 'DeleteCriticalSection', 'kind': 'iat',
                    'addr': addrs['delcs_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
        # CSyncObject::~CSyncObject closes [cs+4] only when non-null
        # (@0x7E6C95 je); the zero seed keeps the branch dead, stub kept
        # inline_ok anyway in case a relink changes the seed shape.
        m.add_stub({'name': 'CloseHandle', 'kind': 'iat',
                    'addr': addrs['closeh_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 4, 'ret': 1, 'inline_ok': True})
    else:
        # ours' CS teardown frees the software mutex through the CRT
        # import (cdecl: caller cleans its own push -- `pop ecx`
        # @0xB9BDAE).
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m
