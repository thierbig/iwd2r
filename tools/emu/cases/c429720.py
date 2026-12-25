"""0x429720 CBaldurMessage::~CBaldurMessage() (thiscall, void, plain dtor).

Evidence docs/evidence/429720.md (built here); survey task-224 rows
10-12 (CBaldurMessage trio, grouped).  Exe body 0x429720..0x4297b0
(this=esi, SEH frame, plain `ret` -- no delete, thiscall receiver-only):
~CString on +0xEA (0x7fcc1a @0x42974c, state 3), ~CString on +0xE6
(@0x42975c, state 2), then the inlined CCriticalSection teardown
(0x429761..0x42977e): edi = +0x9A, eax = +0xA2 (the inline
CRITICAL_SECTION), push eax, vtable reset [edi] = 0x848218,
DeleteCriticalSection through IAT ds:0x8472D0 @0x429777 (stdcall, 1
arg), then ~CCriticalSection 0x7e6c89 with ecx = edi and NO stack
args @0x42977e; finally ~CString on +0x74 (@0x42978b, state 0) and
the base subobject dtor `lea ecx,[esi+8]; call 0x442bb0` @0x429796
before the balanced epilogue.  The scalar deleting dtor ??_G at
0x4297c0 is a separate function and is NOT compared.

Ours (src/CMessage.cpp ~CBaldurMessage, // 0x429720): same member
order -- ~CString x3 (+0xEA, +0xE6, then +0x74 after the CCrit lane,
ILT 0x42067b -> map ??1CString@@QAE@XZ 0x90a120), inlined CCrit
teardown as [esi+0x9A] = 0xc566ec (vtable reset, own-image) followed
by sized `operator delete([esi+0x9E], 0x30)` through ILT 0x404bc4 ->
??3@YAXPAXI@Z (call site `add esp,0x8` @0x671570 -- caller pops,
cdecl 2 args), then the base dtor as a TAIL JMP: `lea ecx,[esi+8];
pop esi; jmp 0x40dcf1` @0x67157f (ILT -> map ??1CChatBuffer@@QAE@XZ
0x49c320) -- so the base dtor returns straight to the machine's
RET_MAGIC.  No SEH frame in ours' release build; the base dtor is
JUMPED, not CALLED.

Deliberate compat divergence (documented, COMPAT RULE): the exe
keeps the MFC CRITICAL_SECTION inline at +0xA2..+0xB9 and tears it
down with DeleteCriticalSection + ~CCriticalSection; ours' compat
CCriticalSection keeps a 0x30 impl pointer at +0x9E (planted in this
fixture) and teardown is just the vtable reset + the sized delete of
that block -- ours makes no DeleteCriticalSection call at all.  Both
sides' teardown callees are stubbed (orig-side iat/code, ours-side
map ??3...), so the compared lane is the final byte state of `this`
plus the untouched q block, not the teardown call stream.

Stub net (ALL absorbed inline_ok -- zero compared records): both-side
~CString (exe 0x7fcc1a / ours map ??1CString@@QAE@XZ) and both-side
CChatBuffer dtor (exe 0x442bb0 / ours map ??1CChatBuffer@@QAE@XZ);
exe-only iat DeleteCriticalSection (slot 0x8472D0, stdcall pop 4,
ret 1) + exe-only ~CCriticalSection 0x7e6c89 (thiscall nargs 0 pop 0
-- receiver only, verified in the disasm); ours-only sized operator
delete (map ??3@YAXPAXI@Z, cdecl nargs 2 pop 0, default ret 0 --
absorbed so the planted q block survives instead of going through
the real free path).  vptr_norm zaps both CCrit vtable stores (exe
0x848218 / ours 0xc566ec) so the +0x9A lane replays as 0 on both
sides.

Fixture: this = blk_alloc(0xF8) filled per-set (0 clean / 0xAA dirty)
BEFORE the run so every executed store must overwrite the lane;
plants on BOTH sides: [+0x74]/[+0xE6]/[+0xEA] := 0 (the vptr_norm-
normalized form -- same rationale as c4294f0: both sides' real
empty-rep pointers are own-image addresses that vptr_norm zeroes in
write records, and the absorbed ~CString stubs never re-store the
slots), [+0x9E] := q where q = blk_alloc(0x30) carries ours'
post-ctor impl bytes on both sides (exe never reads +0x9E -- its CS
state is inline at +0xA2; the plant keeps that lane equal-static).

Sets (2): clean (fill 0x00) and dirty (fill 0xAA -- a missed store
would keep 0xAA identically on both sides, every executed store
overwrites it).

Expected verdict EQUAL(state): write-seq asymmetry from the call-vs-
tail-jmp base dtor and the vtable-store granularity; final bytes
equal on every compared lane (the +0x9A vptr lane at 0 on both
sides, the CCrit region and CChatBuffer members keep their fill
because all teardown callees are stubbed no-ops).
"""
import struct

EXE_OFF = dict(tag=0x74, impl=0x9E, s1=0xE6, s2=0xEA)

CASE = {
    'name': 'CBaldurMessage::~CBaldurMessage',
    'short': 'CBaldurMessage dtor',
    'exe': 0x429720,
    'ours': ('map', '??1CBaldurMessage@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'chatdtor_orig': 0x442BB0,
        'chatdtor_ours': ('map', '??1CChatBuffer@@QAE@XZ'),
        'delcs_orig': 0x8472D0,
        'ccritdtor_orig': 0x7E6C89,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'returns': 'void',
    'vptr_norm': True,
}

def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    exe = side == 'orig'
    fill = inp.get('fill', 0)
    this = blk_alloc(CASE['this_size'])
    q = blk_alloc(0x30)

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'], [])

    # poison/clean the whole object, then plant entry-state values
    m.uc.mem_write(this, bytes([fill]) * CASE['this_size'])
    # CString rep slots: plant the vptr_norm-NORMALIZED form (0). Both
    # sides' real empty-rep pointers are own-image addresses, which
    # vptr_norm zeroes in write records; the absorbed ~CString stubs
    # never re-store the slots, so the plant must already be in the
    # normalized form on both sides (c4294f0 lesson).
    for off in (EXE_OFF['tag'], EXE_OFF['s1'], EXE_OFF['s2']):
        m.uc.mem_write(this + off, struct.pack('<I', 0))
    # CCrit impl pointer (+0x9E): read by ours' sized delete arg push;
    # exe never touches +0x9E (inline CS at +0xA2). q carries ours'
    # post-ctor impl bytes on BOTH sides so the lane stays equal.
    m.uc.mem_write(this + EXE_OFF['impl'], struct.pack('<I', q))
    m.uc.mem_write(q, struct.pack('<12I', 0x102,
                                  0, 0, 0, 0, 0, 0, 0, 0, 0,
                                  0xFFFFFFFF, 0))
    # final_state replays the write log onto the this_init snapshot taken
    # inside Machine.__init__ (which zeroes this first) -- plants must be
    # folded into the snapshot or the replay drops them (c40dba0 pattern).
    m.this_init = bytes(m.uc.mem_read(m.this_addr, m.this_size))

    def code(name, key, conv, nargs, pop, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': addrs[key],
                'conv': conv, 'nargs': nargs, 'pop': pop,
                'inline_ok': True, 'default': {'ret': 0}}
        spec.update(kw)
        m.add_stub(spec)

    code('CString::~CString', 'csdtor_' + side, 'thiscall', 0, 0)
    code('CChatBuffer::~CChatBuffer', 'chatdtor_' + side,
         'thiscall', 0, 0)
    if exe:
        m.add_stub({'name': 'DeleteCriticalSection',
                    'kind': 'iat', 'addr': addrs['delcs_orig'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 1}})
        code('CCriticalSection::~CCriticalSection', 'ccritdtor_orig',
             'thiscall', 0, 0)
    else:
        code('operator delete(void*, size_t)', 'opdel_ours',
             'cdecl', 2, 0)
    return m

SETS = {
    'clean': dict(fill=0x00),
    'dirty': dict(fill=0xAA),
}
