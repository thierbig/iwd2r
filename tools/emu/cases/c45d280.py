"""0x45D280 CGameAIBase::SetScript(SHORT level, CAIScript* script) -- the
seven-script-slot switch.  `movsx eax, word [esp+4]` (SIGN-extended level),
`cmp eax,6; ja 0x45D3B3` (the shared case-6 epilogue WITHOUT its store --
negative or >6 does nothing), then `jmp [eax*4 + 0x45D3B8]` over arms
[0x45D299/0x45D2C2/0x45D2EB/0x45D314/0x45D33D/0x45D366/0x45D38F] for slots
0..6 -> fields +0x3F6/+0x3FA/+0x3FE/+0x402/+0x406/+0x40A/+0x40E.  Every arm
is the same release-then-store: old = [this+off]; non-NULL ->
`mov ecx,old; call 0x40EFC0` (CAIScript::~CAIScript real body -- SEH frame,
walks the [this+0x10] CTypedPtrList, per-node dtor 0x40E4B0 + delete
0x7FC984) then `push old; call 0x7FC984` (unsized operator delete, `add
esp,4`); then store the second stack arg ([esp+0x10] after the esi/edi
pushes) and `ret 8`.  Slot 6 falls into the shared tail at 0x45D3B3.

Ours ?SetScript@CGameAIBase@@UAEXFPAVCAIScript@@@Z 0x4D97F0
(src/CGameAIBase.cpp:2786) is the same shape: `movsx word [ebp+8]; cmp 6;
ja 0x4D9933` (case-6 tail minus store -- same no-op semantics), jump table
0x4D9938 -> arms 0x4D980B..0x4D990D, SAME field offsets 0x3F6..0x40E
(CGameAIBase.h:203-209), each arm `call ??1CAIScript@@QAE@XZ` (thunk
0x40E232 -> 0x4768A0, same list-walk body with [this+0x10] /
per-node 0x40A78B + sized deletes 0x3C/0xC) + `push 0x28; push old; call
??3@YAXPAXI@Z` (thunk 0x404B33 -> 0xB97DD3, MSVCRT sized operator delete --
ours' release CRT passes sizeof(CAIScript)=0x28; the exe's calls the
unsized form 0x7FC984).  No __security_check_cookie in either side's
SetScript epilogues.

Fixture: this = CGameAIBase blob; the new-script pointer arrives as a 'val'
arg block (the exe pushes it raw; ours reads [ebp+0xC]); old pointers are
planted into the target field per set.  Both script blobs are CAIScript-
sized (0x28) but never touched -- dtor and delete are stubbed at function
level.  All seven arms are the same shape, so sets pick representative
slots plus the gate edges.

Waivers (listing-verified):
1. CAIScript::~CAIScript and operator delete are stubbed at function level
   on BOTH sides -- the compared sequence per delete-set is exactly
   `CAIScript::~CAIScript` then `delete`, with the old pointer UNMASKED in
   the dtor's ecx and delete's first arg (proves the release targets the
   OLD value) and the stored field compared via the state diff (proves the
   NEW value lands in the SAME slot).  Null-old sets compare zero calls.
2. delete's raw arg count differs (exe unsized 1 arg vs ours sized
   0x28-tagged 2 args); both sides declare nargs=2 with arg 1 masked to 0
   so the recorded tuples compare -- the size tag is a CRT artifact, not
   engine semantics.  Same masks cover the exe's stack slot above its
   single arg (caller-frame garbage).
3. The exe's dtor body deletes list nodes with unsized operator delete
   while ours' uses size tags 0x3C/0xC -- internal to the stubbed dtor,
   never executed here (both dtor stubs ret 0 immediately).
4. Invalid-slot sets (level -1 / 7) rely on the identical `movsx` +
   `cmp 6; ja` gates: both sides sign-extend then treat the slot as
   unsigned, so negatives and >6 share the no-op tail (no delete, no
   store).  A stale old pointer is planted at slot 0 in those sets so a
   wrongly-armed side surfaces as a spurious dtor call.

No ours-side address literals; ours' callees resolve via map symbols,
field offsets asserted against the build PDB; exe image constants are
exe-side literals (allowed).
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

SETS = {
    # slot 0, replace: dtor+delete the old, store the new
    's0-replace': dict(level=0, old='A', new='B'),
    # slot 0, old NULL: zero calls, plain store
    's0-null': dict(level=0, old=0, new='A'),
    # slot 1 (0x3FA)
    's1-replace': dict(level=1, old='A', new='B'),
    # slot 3 (0x402): delete arg == stored value (release A, store A)
    's3-replace-same': dict(level=3, old='A', new='A'),
    # slot 5 (0x40A), old NULL
    's5-null': dict(level=5, old=0, new='B'),
    # slot 6 (0x40E) -- the shared-tail arm
    's6-replace': dict(level=6, old='A', new='B'),
    # level -1: sign-extended then unsigned-compared -> no-op tail
    'invalid-neg': dict(level=-1, old='A', new='B'),
    # level 7: above the table -> no-op tail
    'invalid-high': dict(level=7, old='A', new='B'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    scrA = blk_alloc(0x28)   # CAIScript blob A (never dereferenced)
    scrB = blk_alloc(0x28)   # CAIScript blob B
    ptr = {'A': scrA, 'B': scrB, 0: 0}
    old = ptr[inp.get('old', 'A')]
    new = ptr[inp.get('new', 'B')]
    level = inp['level']
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('script', scrB, 4, 'val')])
    m.uc.mem_write(scrB, pack('<I', new))

    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CGameAIBase')
        for nm, off in (('m_overrideScript', 0x3F6),
                        ('m_special1Script', 0x3FA),
                        ('m_teamScript', 0x3FE),
                        ('m_special2Script', 0x402),
                        ('m_combatScript', 0x406),
                        ('m_special3Script', 0x40A),
                        ('m_movementScript', 0x40E)):
            # exe offsets, listing-verified (jump table 0x45D3B8 arms)
            assert di[nm][0] == off, (nm, hex(di[nm][0]))
    off = 0x3F6 + 4 * level if 0 <= level <= 6 else 0x3F6
    pack_into('<I', bytearray(m.uc.mem_read(this, size)), off,
              old if 0 <= level <= 6 else scrA)
    m.uc.mem_write(this, bytes(m.uc.mem_read(this, size)))
    m.this_init = bytes(m.uc.mem_read(this, size))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # release pair, COMPARED on both sides: dtor ecx = old ptr, delete
    # arg 0 = old ptr -- both unmasked.  delete's second raw slot is the
    # CRT size tag on ours (0x28) and caller-frame garbage on the exe:
    # masked to 0 both sides (waiver 2).
    stub('CAIScript::~CAIScript', a('dtor'), 'thiscall', 0, 0, rets=[0])
    stub('delete', a('del'), 'cdecl', 2, 0, rets=[0],
         arg_masks=[None, 0])
    return m
