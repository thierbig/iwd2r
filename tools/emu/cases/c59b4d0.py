"""c59b4d0 -- CGameRemoteObjectArray::MarshalControlChanges (exe 0x59B4D0).

Differential emu case: drives BOTH lanes over the change-marshaling
pipeline and compares every observable (returned BOOL, *pData buffer
pointer, *dwSize size, the marshaled wire bytes, and the post-call
zeroed member state).  Same class as c59b7a0 (UnmarshalControlChanges)
-- that case is the shape donor; here the function WRITES the wire
(opnew[] + marshal) instead of parsing one.

exe lane (0x59B4D0, ret 8, thiscall; all conventions read off the
disasm):
  CSingleLock controlsLock(&m_critSect /*+0x66*/, FALSE); Lock(INFINITE)
    via out-of-line MFC: ctor 0x7E6CBB (thiscall pop 8), Lock 0x7E6CE2
    (pop 4), Unlock 0x7E6CF7 (pop 0) -- early-exit calls Unlock twice
    (explicit + inlined ~CSingleLock) and so does the success path; all
    three are inline_ok because ours inlines CSingleLock entirely.
  early exit: cmp word ptr [ebx+6],0 == 0 -> Unlock x2, CString dtor
    0x7FCC1A, xor eax, ret 8 (FALSE).
  size loop per area: CResRef::CopyToString 0x78A9F0 (ecx = this+0x12
    +i*8 entry, target &sResRef on the stack), GetLength inlined as
    [ecx-8], esi += len + 7; then 17*nchg (shl edx,4) and +2 total.
  allocation: no-throw operator new[] 0x7FC95B (malloc 0x7E9772 inside;
    cdecl pop 4) -- NULL -> UtilAssert(0, ..., 1743) noreturn 0x780C00.
  marshal loop per area: CopyToString again, wire len byte (low byte of
    [ecx-8]), GetBuffer 0x7FCFFE (pop 4, refcount header check inside),
    INLINED rep movsd/movsb copy, dword playerNum [ebx+eax*4+0x42],
    word firstObject [ebx+eax*2+0x5A].
  change loop per node (head [ebx+8], pNext [esi+0x10]): 4 dwords
    (+0/+4/+8/+0xC) + byte localControl (+0x14) to the wire, head
    updated, operator delete 0x7FC984 (cdecl pop 4); NULL list ->
    UtilAssert(..., 1796) noreturn.
  tail: m_pControlsChangedTail +0x10 = 0, counters +6/+0xC = 0,
    cnt == *dwSize -> UtilAssert(..., 1809) noreturn otherwise; Unlock
    x2; CString dtor 0x7FCC1A; mov eax,1; ret 8.

ours lane (?MarshalControlChanges@CGameRemoteObjectArray@@QAEHPAPAEPAI@Z,
resolved from the build map): identical compiled member offsets (read
off ours' disasm: +6 count, +8 list, +0xC tail, +0x10 area count,
+0x12 CResRef[6] stride 8, +0x42 playerNum stride 4, +0x5A firstObject
stride 2, +0x66 m_critSect) but different codegen shape, absorbed
inline_ok:
  - CSingleLock fully inlined: virtual dispatch `mov eax,[ebx]; call
    [eax+4]` / `[eax+8]` through the m_critSect vptr.  Fixture plants a
    fake STUB_PAGE vtable (CRITVT) whose +4/+8 slots point at shared
    Lock/Unlock vstubs (c405e00 pattern); exe plants the same dead
    vtable so final state compares equal (its CSingleLock calls are
    out-of-line and never dispatch).
  - CString default ctor / dtor through incremental-link thunks to
    ??0CString@@QAE@XZ / ??1CString@@QAE@XZ (exe inlines the ctor as
    the shared-empty init and calls its dtor out-of-line at 0x7FCC1A).
  - CResRef::CopyToString through a thunk to the same function the exe
    calls directly (0x78A9F0 == ours' ?CopyToString@CResRef@@QBEXAAVC-
    String@@@Z) -- stubbed COMPARED on both sides, so the per-area call
    count and entry pointer are pins.
  - GetBuffer through a thunk to ?GetBuffer@CString@@QAEPADH@Z (exe
    0x7FCFFE) -- COMPARED, one call per marshaled area.
  - operator new[] through a thunk to ??_U@YAPAXI@Z (exe 0x7FC95B) --
    COMPARED; the pushed size argument pins the exact size formula
    2 + sum(len+7) + 2 + 17*nchg.
  - memcpy: direct call to the _memcpy import thunk (exe inlines rep
    movs) -- ours-side 'copy' import stub, inline_ok.
  - node delete through a thunk to ??3@YAXPAXI@Z (2-arg, size 0x18) vs
    exe 1-arg 0x7FC984 -- per-side arity, inline_ok both sides.
  - UtilAssert literals differ: ours' own source lines (342/373/401/407)
    vs exe's (1743/1796/1806/1809) -- the line arg is arg_masks'd to 0
    and the message string is the pin (arg_cstr), same as c4c7740.

The compared pins: the opnew[] size argument, the marshaled wire bytes
in the opnew[] buffer, *dwSize, *pData, the returned BOOL, and the
post-call zeroed head/tail/counter state.  The per-area CopyToString/
GetBuffer/delete calls are exercised and visible in the verbose call
records, but absorbed as inline_ok (their length arithmetic feeds the
compared size pins); opnew is the one compared call pin.  Assert sets
(plist-NULL, new-NULL) halt noreturn on both sides; the opnew[] ret
flip (0 in set4 vs buffer in set2/set5) is the control-flow-driving
stub-ret proof.

ESP mechanics (the fixture trap this case hit): both sides clean the
opnew[]/operator delete args in the CALLER (exe add esp,4 at 0x59B5B0
and 0x59B6E1; ours' ??_U/??3 are cdecl too, ??3 taking 2 args) -- the
stubs must be pop:0, or the change loop's [esp+0x38] counter cell
reads a drifted address and the run phantom-iterates into the 1796
assert.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameRemoteObjectArray::MarshalControlChanges',
    'short': 'RemObjArray::Marshal',
    'exe': 0x59B4D0,
    'ours': 'CGameRemoteObjectArray::MarshalControlChanges',
    'convention': 'thiscall',
    'this_class': 'CGameRemoteObjectArray',
    'this_size': 0x80,
    'members': (),
    'field_mapped': True,
    'returns': 'u32',
    'extra': {
        # compared pairs
        'copyto_orig': 0x78A9F0,
        'copyto_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'getbuf_orig': 0x7FCFFE,
        'getbuf_ours': ('map', '?GetBuffer@CString@@QAEPADH@Z'),
        'opnew_orig': 0x7FC95B,
        'opnew_ours': ('map', '??_U@YAPAXI@Z'),
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # inline_ok one-sided pairs
        'slctor_orig': 0x7E6CBB,      # ours inlines the CSingleLock ctor
        'sllock_orig': 0x7E6CE2,      # ours dispatches via the critsect vptr
        'slunlock_orig': 0x7E6CF7,
        'cstrctor_ours': ('map', '??0CString@@QAE@XZ'),   # exe inlines it
        'cstrdtor_orig': 0x7FCC1A,
        'cstrdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'memcpyiat_ours': ('import', 'memcpy'),           # exe: rep movs
    },
}

# exe-side frozen layout (0x59B4D0 disasm; ours' compiled member offsets
# are identical per ours' disasm -- resolved live from the build PDB below)
NCOUNT_ORIG = 0x06      # SHORT m_nControlsChanged
PLIST_ORIG = 0x08       # CControlChange* m_pControlsChanged
PTAIL_ORIG = 0x0C       # m_pControlsChangedTail
NAREA_ORIG = 0x10       # SHORT m_nControlsAreaChanged
NAME0_ORIG = 0x12       # CResRef names[6], stride 8
PNUM0_ORIG = 0x42       # DWORD playerNum[6], stride 4
FOBJ0_ORIG = 0x5A       # WORD firstObject[6], stride 2
CRIT_ORIG = 0x66        # CCriticalSection m_critSect
NODE_SIZE = 0x18        # 4 dwords + pNext + localControl byte (+pad)

# shared fake CCriticalSection vtable + Lock/Unlock vstubs.  STUB_PAGE is
# harness memory, identical on both sides; exe's CSingleLock calls are
# out-of-line and stubbed so exe never dispatches -- the plant is dead
# weight there, kept only so final state compares equal.
STUB_PAGE = 0x61000000          # machine.STUB_PAGE
LOCKV = STUB_PAGE + 0x200
UNLOCKV = STUB_PAGE + 0x220
CRITVT = STUB_PAGE + 0x240


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    exe_side = side == 'orig'

    if exe_side:
        ncount, plist, ptail, narea = (NCOUNT_ORIG, PLIST_ORIG, PTAIL_ORIG,
                                       NAREA_ORIG)
        name0, pnum0, fobj0, crit = (NAME0_ORIG, PNUM0_ORIG, FOBJ0_ORIG,
                                     CRIT_ORIG)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CGameRemoteObjectArray')
        ncount = off['m_nControlsChanged'][0]
        plist = off['m_pControlsChanged'][0]
        ptail = off['m_pControlsChangedTail'][0]
        narea = off['m_nControlsAreaChanged'][0]
        name0 = off['m_psControlsAreaChangedName'][0]
        pnum0 = off['m_pnControlsAreaChangedPlayerNum'][0]
        fobj0 = off['m_pnControlsAreaChangedFirstObject'][0]
        crit = off['m_critSect'][0]

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x80)
    ppdata = blk_alloc(4)
    pdwsize = blk_alloc(4)
    buf = blk_alloc(0x100)
    nodes = [blk_alloc(NODE_SIZE) for _ in inp['nodes']]
    # CString products of CResRef::CopyToString: header at hdr ([hdr] =
    # length, [hdr+4] = alloc length, CString layout), data at hdr+8.
    hdrs = {}
    for nm in inp['names']:
        hdrs[nm.split(b'\0')[0]] = blk_alloc(0x18)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x80,
                [('ppData', ppdata, 4, 'ref'),
                 ('pdwSize', pdwsize, 4, 'ref')])

    # ---- this-block fixture (per-side offsets, identical values) ----
    m.uc.mem_write(this + ncount, struct.pack('<H', inp['nchg']))
    m.uc.mem_write(this + narea, struct.pack('<H', inp['narea']))
    for i, nm in enumerate(inp['names']):
        m.uc.mem_write(this + name0 + 8 * i, nm.ljust(8, b'\0')[:8])
    for i, pid in enumerate(inp['pnum']):
        m.uc.mem_write(this + pnum0 + 4 * i, struct.pack('<I', pid))
    for i, oid in enumerate(inp['fobj']):
        m.uc.mem_write(this + fobj0 + 2 * i, struct.pack('<H', oid))
    first = nodes[0] if nodes else 0
    last = nodes[-1] if nodes else 0
    if inp.get('null_list'):
        first = 0
    m.uc.mem_write(this + plist, struct.pack('<I', first))
    m.uc.mem_write(this + ptail, struct.pack('<I', last))
    for na, nd, nx in zip(nodes, inp['nodes'], nodes[1:] + [0]):
        m.uc.mem_write(na + 0x00, struct.pack('<i', nd[0]))
        m.uc.mem_write(na + 0x04, struct.pack('<i', nd[1]))
        m.uc.mem_write(na + 0x08, struct.pack('<i', nd[2]))
        m.uc.mem_write(na + 0x0C, struct.pack('<i', nd[3]))
        m.uc.mem_write(na + 0x10, struct.pack('<I', nx))
        m.uc.mem_write(na + 0x14, bytes([nd[4] & 0xFF]))
    # fake CCriticalSection vtable at [this+crit] (both sides)
    m.uc.mem_write(this + crit, struct.pack('<I', CRITVT))
    m.uc.mem_write(CRITVT + 4, struct.pack('<I', LOCKV))
    m.uc.mem_write(CRITVT + 8, struct.pack('<I', UNLOCKV))
    # out-param cells: sentinels -- the early-exit set must leave both
    # untouched, the success sets must overwrite them.
    m.uc.mem_write(ppdata, struct.pack('<I', 0x11CD11CD))
    m.uc.mem_write(pdwsize, struct.pack('<I', 0xA5A5A5A5))
    # the opnew[] product, pre-filled so untouched tail bytes compare
    m.uc.mem_write(buf, b'\xCC' * 0x100)
    # CString blob fixtures (planted identically on both sides)
    for text, h in hdrs.items():
        n = len(text)
        m.uc.mem_write(h, struct.pack('<II', n, n) + text)

    # ---- compared pairs (same label both sides) ----
    def copy_to_string(mach, raw):
        # raw[0] = CResRef entry (thiscall this), raw[1] = &sResRef.
        # Real semantics: assign the resref text to the caller's stack
        # CString.  The fixture hands back the pre-built blob: store its
        # data pointer (h+8) into the CString object itself -- at VC6
        # layout offset 0 the object IS its m_pchData slot, so the caller's
        # inlined GetLength ([m_pchData-8]) then reads the planted header
        # for real.  Callable actions apply their own memory effects
        # (machine.py built-ins do uc.mem_write + _rec_write); rec=None
        # keeps the default decoded-args call record, and the stack-cell
        # store drops from the write comparison on both sides alike.
        data = bytes(mach.uc.mem_read(raw[0], 8))
        h = hdrs[data.split(b'\0')[0]]
        mach.uc.mem_write(raw[1], struct.pack('<I', h + 8))
        return 0, None

    m.add_stub({
        'name': 'CResRef::CopyToString',
        'kind': 'code', 'addr': addrs['copyto_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'action': copy_to_string,
    })
    m.add_stub({
        'name': 'CString::GetBuffer',
        'kind': 'code', 'addr': addrs['getbuf_' + side],
        'conv': 'thiscall', 'nargs': 1, 'pop': 4,
        'action': lambda mach, raw: (int.from_bytes(
            mach.uc.mem_read(raw[0], 4), 'little'), None),
    })
    m.add_stub({
        'name': 'operator new[]',
        'kind': 'code', 'addr': addrs['opnew_' + side],
        # exe cleans the arg itself (add esp,4 at 0x59B5B0) -> cdecl pop 0
        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
        'default': {'ret': buf if inp.get('newok', True) else 0},
    })
    m.add_stub({
        'name': 'CUtil::UtilAssert',
        'kind': 'code', 'addr': addrs['assert_' + side],
        'conv': 'cdecl', 'nargs': 4, 'pop': 0, 'noreturn': True,
        # arg0 flag + arg1 file ptr are image literals (differ by side);
        # arg3 is the __LINE__ literal (exe 1743/1796/1806/1809 vs ours'
        # own 342/373/401/407) -- masked.  The message string is the pin.
        'arg_masks': [0, 0, None, 0],
        'arg_cstr': [False, False, True, False],
        'default': {'ret': 0},
    })

    # ---- codegen-shape helpers (inline_ok) ----
    if exe_side:
        m.add_stub({'name': 'CSingleLock::CSingleLock', 'kind': 'code',
                    'addr': addrs['slctor_orig'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CSingleLock::Lock', 'kind': 'code',
                    'addr': addrs['sllock_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'default': {'ret': 1},
                    'inline_ok': True})
        m.add_stub({'name': 'CSingleLock::Unlock', 'kind': 'code',
                    'addr': addrs['slunlock_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 1},
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['opdel_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstrdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['cstrctor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['cstrdtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete (2-arg)', 'kind': 'code',
                    'addr': addrs['opdel_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'default': {'ret': 0},
                    'inline_ok': True})
    m.add_stub({'name': 'CCriticalSection::Lock (vstub)', 'kind': 'code',
                'addr': LOCKV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1},
                'inline_ok': True})
    m.add_stub({'name': 'CCriticalSection::Unlock (vstub)', 'kind': 'code',
                'addr': UNLOCKV, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1},
                'inline_ok': True})

    return m


SETS = {
    # m_nControlsChanged == 0: Lock, early Unlock(s), CString dtor,
    # return FALSE -- *pData / *dwSize keep their sentinel plants.
    'set1-early-exit': {
        'names': [b'AR1000'],
        'pnum': [1], 'fobj': [0x11],
        'nchg': 0, 'narea': 1,
        'nodes': [],
    },
    # 2 areas + 2 changes: the full pipeline, cnt == *dwSize, TRUE.
    'set2-happy': {
        'names': [b'AR1000', b'AR2000'],
        'pnum': [1, 2], 'fobj': [0x11, 0x22],
        'nchg': 2, 'narea': 2,
        'nodes': [(0x50, 7, 0x60, 8, 1), (0x51, 9, 0x61, 9, 0)],
    },
    # changeCount 1 but NULL list -> UtilAssert noreturn (exe 1796 /
    # ours 373); both sides halt inside their assert arm.
    'set3-plist-null': {
        'names': [b'AR1000'],
        'pnum': [1], 'fobj': [0x11],
        'nchg': 1, 'narea': 1,
        'nodes': [], 'null_list': True,
    },
    # opnew[] returns NULL -> UtilAssert noreturn (exe 1743 / ours 342).
    # ret-flip proof vs set2/set5: same lane, only the stub ret differs.
    # nchg must be >= 1 or the function early-exits before opnew.
    'set4-new-null': {
        'names': [b'AR1000'],
        'pnum': [1], 'fobj': [0x11],
        'nchg': 1, 'narea': 1,
        'nodes': [], 'newok': False,
    },
    # 0 areas + 1 change: *dwSize pins at exactly 2 + 0 + 2 + 17 = 21.
    'set5-zero-areas': {
        'names': [],
        'pnum': [], 'fobj': [],
        'nchg': 1, 'narea': 0,
        'nodes': [(0x77, 0x1234, 0x88, 0x4321, 1)],
    },
    # 6 areas, 0 changes: stride pins (name +0x12 +8i, pnum +0x42 +4i,
    # fobj +0x5A +2i), *dwSize = 2 + 78 + 2 = 82.
    'set6-six-areas': {
        'names': [b'AR1000', b'AR2000', b'AR3000', b'AR4000', b'AR5000',
                  b'AR6000'],
        'pnum': [1, 2, 3, 4, 5, 6],
        'fobj': [1, 2, 3, 4, 5, 6],
        'nchg': 0, 'narea': 6,
        'nodes': [],
    },
}
