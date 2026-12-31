"""0x45D280 CGameAIBase::SetScript(SHORT level, CAIScript* script) -- the
seven-script-slot switch.  `movsx eax, word [esp+4]` (SIGN-extended level),
`cmp eax,6; ja 0x45D3B3` (the shared case-6 epilogue WITHOUT its store --
negative or >6 does nothing), then `jmp [eax*4 + 0x45D3B8]` over arms
[0x45D299/0x45D2C2/0x45D2EB/0x45D314/0x45D33D/0x45D366/0x45D38F] for slots
0..6 -> fields +0x3F6/+0x3FA/+0x3FE/+0x402/+0x406/+0x40A/+0x40E.  Every arm
is the same release-then-store: old = [this+off]; non-NULL ->
`mov ecx,old; call 0x40EFC0` (CAIScript::~CAIScript) then `push old; call
0x7FC984` (unsized operator delete, `add esp,4`); then store the second
stack arg ([esp+0x10] after the esi/edi pushes) and `ret 8`.  Slot 6 falls
into the shared tail at 0x45D3B3.

Ours ?SetScript@CGameAIBase@@UAEXFPAVCAIScript@@@Z (src/CGameAIBase.cpp:2805)
is the same shape: `movsx word [ebp+8]`, `cmp eax,6`, `ja` to the shared
tail without store, a jump table over seven arms with the SAME field offsets
0x3F6..0x40E (CGameAIBase.h:203-209); each arm loads the old pointer, skips
the release when it is NULL, and stores the script argument.  The release
is ONE call in ours: CAIScript::Discard(old) (src/CAIScript.cpp:119), which
runs REAL here: it loads g_nReading (image data, 0), so the thread's list of
scripts being read is not walked, and does `delete pScript` =
CAIScript::~CAIScript(old) then the sized operator delete(old, 0x28).  The
exe inlines the pair (dtor 0x40EFC0, unsized delete 0x7FC984).  The dtor
and operator delete are stubbed on both sides, so the compared sequence per
release is exactly: CAIScript::~CAIScript with the OLD pointer in ecx,
then delete with the OLD pointer as its first argument; the stored field is
compared in the state diff.  A slot that is not the target is never
released and never stored.

iwd2r difference kept, not reachable here: the g_nReading guard in
CAIScript::Discard (a script that is being read on this thread is marked as
discarded instead of freed; the exe has no such state).

Blind before (8 sets): the `level` argument was never pushed -- only the
script pointer was on the stack -- so the function read the low word of the
script pointer as the level and every set ran the no-op tail (icount 9/10,
calls 0/0): no arm, no release and no store was ever run, in any set.
Now level is a stack argument.  Every slot 0..6 has a replace set (old
released, new stored), a NULL-old set (no call) and -- for slots 0, 3 and 6
-- a NULL-new or same-pointer set; the gate has -1, 7, -32768, 32767 and
256 (all no-ops with a releaseable old planted in every slot).  `this` is
a byte pattern in every set but 's0-replace-clean', and the six slots
other than the target hold distinct non-NULL stale pointers (0x5A0100 +
4*i): a release or a store that picks a wrong slot shows as a call
argument or in the state.

delete's raw argument count differs (exe unsized: 1 argument and caller
stack above it; ours sized: old, 0x28).  Both sides record two arguments
with the second masked to 0 -- the size tag is a CRT artifact, not engine
semantics.

No ours-side address literals; ours' callees resolve via map symbols,
field offsets asserted against the build PDB; exe image constants are
exe-side literals (allowed).

Expected verdict: EQUAL per set.  Ours unmodified: 22 sets, 0 DIFF.
Scratch (not committed): one-sided changes of ours' code each show -- the
gate (zero-extend instead of sign-extend: 2 DIFF; six slots become five:
3; above-or-equal instead of above: 3) and each arm's load offset and
store offset (2 to 4 DIFF per arm: every set of that slot).  Removing an
arm's own NULL check alone changes nothing in ours (22 EQUAL):
CAIScript::Discard guards NULL itself; removing both guards DIFFs the
NULL-old set (1 of 22).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::SetScript', 'short': 'CGameAIBase::SetScript',
    'exe': 0x45D280,
    'ours': ('map', '?SetScript@CGameAIBase@@UAEXFPAVCAIScript@@@Z'),
    'convention': 'thiscall', 'this_class': 'CGameAIBase', 'this_size': 0x600,
    'members': ('m_overrideScript', 'm_special1Script', 'm_teamScript',
                'm_special2Script', 'm_combatScript', 'm_special3Script',
                'm_movementScript'),
    'field_mapped': False,
    'extra': {
        'dtor_orig': 0x40EFC0,   # CAIScript::~CAIScript (exe real body)
        'dtor_ours': ('map', '??1CAIScript@@QAE@XZ'),
        'del_orig': 0x7FC984,    # unsized operator delete wrapper
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
}

OFF = (0x3F6, 0x3FA, 0x3FE, 0x402, 0x406, 0x40A, 0x40E)   # slots 0..6
PRE = bytes((0x3C + i * 11) & 0xFF for i in range(0x412))  # non-zero `this`
STALE = 0x005A0100                                        # + 4*i: other slots
CLEAN = dict(pre=bytes(0x412), stale=False)

SETS = {
    # slot 0: replace (release the old, store the new), NULL old, NULL new
    's0-replace': dict(level=0, old='A', new='B'),
    's0-null': dict(level=0, old=0, new='A'),
    's0-null-new': dict(level=0, old='A', new=0),
    's0-replace-clean': dict(CLEAN, level=0, old='A', new='B'),
    # slot 1 (0x3FA)
    's1-replace': dict(level=1, old='A', new='B'),
    's1-null': dict(level=1, old=0, new='A'),
    # slot 2 (0x3FE)
    's2-replace': dict(level=2, old='A', new='B'),
    's2-null': dict(level=2, old=0, new='B'),
    # slot 3 (0x402): delete argument == stored value (release A, store A)
    's3-replace-same': dict(level=3, old='A', new='A'),
    's3-null': dict(level=3, old=0, new='B'),
    # slot 4 (0x406)
    's4-replace': dict(level=4, old='A', new='B'),
    's4-null': dict(level=4, old=0, new='A'),
    # slot 5 (0x40A)
    's5-replace': dict(level=5, old='A', new='B'),
    's5-null': dict(level=5, old=0, new='B'),
    # slot 6 (0x40E) -- the shared-tail arm
    's6-replace': dict(level=6, old='A', new='B'),
    's6-null': dict(level=6, old=0, new='A'),
    's6-null-new': dict(level=6, old='A', new=0),
    # the gate: sign-extended, then unsigned against 6 -> no-op tail, no
    # call, no store, with 'A' planted in EVERY slot
    'invalid-neg': dict(level=-1),
    'invalid-high': dict(level=7),
    'invalid-min': dict(level=-32768),
    'invalid-max': dict(level=32767),
    'invalid-256': dict(level=256),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    level = inp['level']
    valid = 0 <= level <= 6
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)      # CGameAIBase blob
    scrA = blk_alloc(0x28)      # CAIScript blob A (never dereferenced)
    scrB = blk_alloc(0x28)      # CAIScript blob B
    lvl = blk_alloc(4)
    scr = blk_alloc(4)
    ptr = {'A': scrA, 'B': scrB, 0: 0}
    old = ptr[inp.get('old', 'A')]
    new = ptr[inp.get('new', 'B')]

    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CGameAIBase')
        for nm, off in zip(CASE['members'], OFF):
            # exe offsets, listing-verified (jump table 0x45D3B8 arms)
            assert di[nm][0] == off, (nm, hex(di[nm][0]))

    # `this`: a byte pattern, then every slot.  The target slot gets the
    # old pointer (or 0); the others hold distinct stale pointers, so a
    # release or a store that picks a wrong slot shows.
    buf = bytearray(inp.get('pre', PRE).ljust(size, b'\0'))
    stale = inp.get('stale', True)
    for i, off in enumerate(OFF):
        v = (old if valid else scrA) if i == level else (
            STALE + 4 * i if stale else 0)
        pack_into('<I', buf, off, v)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('level', lvl, 4, 'val'), ('script', scr, 4, 'val')])
    m.uc.mem_write(this, bytes(buf))
    m.this_init = bytes(buf)
    m.uc.mem_write(lvl, pack('<i', level))     # SHORT in a 4-byte slot
    m.uc.mem_write(scr, pack('<I', new))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # release pair, COMPARED on both sides: dtor ecx = old ptr, delete
    # arg 0 = old ptr -- both unmasked.  delete's second raw slot is the
    # CRT size tag on ours (0x28) and caller-frame garbage on the exe:
    # masked to 0 both sides.
    stub('CAIScript::~CAIScript', a('dtor'), 'thiscall', 0, 0, rets=[0])
    stub('delete', a('del'), 'cdecl', 2, 0, rets=[0],
         arg_masks=[None, 0])
    return m
