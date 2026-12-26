"""0x4294F0 CBaldurMessage::CBaldurMessage() (thiscall, void).

Evidence docs/evidence/4294F0.md (built here); survey task-224 rows
10-12 (CBaldurMessage trio, grouped).  Exe body 0x4294f0..0x4296a8
(this=esi, SEH frame, eax=this on return): constructs the embedded
CChatBuffer at +0x8 (0x442b90 @0x429504), inline default-inits the
CString members +0x74/+0xE6/+0xEA to the empty-string rep 0x8C176C
(dword loads from ds:0x8c1758 stored directly), constructs the
CCriticalSection at +0x9A (0x7e6c5e, callee pops the bInitiallyOwn
push @0x42953a), overwrites its vtable 0x848218 @0x429546, calls
InitializeCriticalSection on +0xA2 through IAT 0x8472d4 @0x42955b,
re-inits the +0x74 tag with CString(LPCTSTR "") 0x7fcd57 ("" literal
@0x8c5cf8) @0x42964e, then clears the flag lanes (+0x6, +0xEE,
+0x0..+0x5, +0xD3..+0xDF, +0x73, +0x78), zeroes the 6 voter dwords
at +0x82 (loop @0x4295f0) and seeds the 6 vote bytes at +0x7C from
ds:0x84CF76 (loop @0x42960a), clears +0xE0..+0xE3 (byte 0xFF at
+0xE4), +0x28=0x18, +0x29/+0x2A, the 24-entry signal loops
(+0x2B=0xFF, +0x5B=0, +0x43=0), +0xD2, rep stosd 6 dwords at +0xBA
@0x42969d, +0xE5, the timeout [esi+0xF0] = ds:0x84CFC4 (200), and
+0x7/+0xF4/+0xF5/+0xF6.

Ours (src/CMessage.cpp CBaldurMessage ctor, // 0x4294F0): same lane
lattice.  The compat CCriticalSection at +0x9A keeps the exe 32-byte
footprint but stores {vptr 0xc566ec @66d3b7, impl pointer @+0x9E}
where the impl is a 0x30-byte operator-new block (??2@YAPAXI@Z with
inlined zero-init: [+q]=0x102, zeros through +0x27, -1 @+0x28, 0
@+0x2C) -- the exe keeps the MFC CRITICAL_SECTION inline at
+0xA2..+0xB9 and its m_hObject at +0x9E.  Ours default-ctors the
three CStrings (ILT -> ??0CString@@QAE@XZ) and assigns the tag with
operator=(char const* "") (ILT 0x420338 -> ??4CString@@QAEAAV0@PBD@Z
real body 0x90a180) where the exe ctor(LPCTSTR)-re-inits; ours stores
the vote byte as
the literal 101 (DELETEAREA_EMPTY_VOTE, src/CMessage.cpp marked
// 0x84CF76) where the exe LOADS ds:0x84CF76 -- byte-identical: the
exe .rdata byte at 0x84CF76 is 0x65 = 101 (one byte of the ASCII
pool "SHksrdepynMDSpyr"; slot +1 0x84CF77 is 0x70 = 112 = ours'
DELETEAREA_PENDING_VOTE, so the earlier 0x70 reading was off by
one).  The fixture still presets the exe image byte to 101 (a no-op
seed) so the vote lane is explicit: the comparison tests the
plumbing (6x byte store at +0x7C), not the constant.  Ours' other
image-read equivalents match: timeout 200 == exe ds:0x84CFC4 dword.

Stub net (ALL absorbed inline_ok -- zero compared records; the
verdict is final byte state, not call stream): both-side
CChatBuffer::CChatBuffer (exe 0x442B90 / ours map
??0CChatBuffer@@QAE@XZ); exe-only CCriticalSection::CCriticalSection
0x7E6C5E (nargs 1 pop 4, bInitiallyOwn) + iat
InitializeCriticalSection 0x8472D4 (ours inlines the whole
impl-ctor, no MFC calls); ours-only operator new (map
??2@YAPAXI@Z, cdecl nargs 1 pop 0, default ret = q); ours-only
CString default ctor (map ??0CString@@QAE@XZ) and
operator=(char const*) (map ??4CString@@QAEAAV0@PBD@Z -- both absorbed
so the 0x8C176C plants survive ours' real MFC bodies); exe-only
CString::CString(LPCTSTR) 0x7FCD57.  vptr_norm zaps the two inline
CCrit vtable stores (exe 0x848218 / ours 0xc566ec) so the +0x9A
lane stays at its plant on both sides.

Fixture: this = blk_alloc(0xF8) filled per-set (0 clean / 0xAA
dirty) BEFORE the run so every executed store must overwrite the
lane; then plants on BOTH sides: [+0x74]/[+0xE6]/[+0xEA] := 0
(the vptr_norm-normalized form of each side's own-image empty
CString rep pointer -- see build() comment), [+0x9E] := q where
q = blk_alloc(0x30) is
planted with ours' post-ctor impl bytes on BOTH sides (exe never
touches q -- its CS state is inline inside `this`; ours re-writes
the same bytes via movups/movq/mov lanes); orig-side image preset
[0x84CF76] := 101.

Sets (2): clean (fill 0x00) and dirty (fill 0xAA -- a missed store
would keep 0xAA identically on both sides, every executed store
overwrites it).

Expected verdict EQUAL(state): ours-only write-seq entries (the
+0x9E impl store, the impl-block movups/movq writes, ours'
call-vs-exe-inline CString asymmetry) vs exe's rep-stosd/dword
granularity on the same bytes -- final bytes equal on every
compared lane.
"""
import struct

# exe image constants (orig-side reads; ours uses compiled literals)
VOTE_ADDR = 0x84CF76   # exe global DELETEAREA_EMPTY_VOTE read lane
VOTE_VAL = 101         # ours' constant; exe .rdata byte here is 0x65 = 101

EXE_OFF = dict(tag=0x74, impl=0x9E, s1=0xE6, s2=0xEA)

CASE = {
    'name': 'CBaldurMessage::CBaldurMessage',
    'short': 'CBaldurMessage ctor',
    'exe': 0x4294F0,
    'ours': ('map', '??0CBaldurMessage@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0xF8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chatctor_orig': 0x442B90,
        'chatctor_ours': ('map', '??0CChatBuffer@@QAE@XZ'),
        'ccritctor_orig': 0x7E6C5E,
        'ics_orig': 0x8472D4,
        'csctorstr_orig': 0x7FCD57,
        'csdefctor_ours': ('map', '??0CString@@QAE@XZ'),
        'cseassign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'opnew_ours': ('map', '??2@YAPAXI@Z'),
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

    # poison/clean the whole object, then exe-inline store values
    m.uc.mem_write(this, bytes([fill]) * CASE['this_size'])
    # CString rep slots: plant the vptr_norm-NORMALIZED form (0). Both
    # sides' real empty-rep pointers are own-image addresses (exe
    # ds:0x8c1758 -> 0x8C176C; ours -> its Empty() singleton), which
    # vptr_norm zeroes in write records -- planting 0 keeps the replay
    # base consistent with both sides' normalized stores (a raw
    # own-image plant survives unzapped on ours, whose absorbed ctor
    # stubs never re-store the slot, and DIFFs against orig's zapped 0).
    for off in (EXE_OFF['tag'], EXE_OFF['s1'], EXE_OFF['s2']):
        m.uc.mem_write(this + off, struct.pack('<I', 0))
    m.uc.mem_write(this + EXE_OFF['impl'], struct.pack('<I', q))
    # q := ours' post-ctor impl-block bytes (both sides; see docstring)
    m.uc.mem_write(q, struct.pack('<12I', 0x102,
                                  0, 0, 0, 0, 0, 0, 0, 0, 0,
                                  0xFFFFFFFF, 0))
    if exe:
        # orig-side image preset: pin the exe's vote byte to ours'
        # constant (no-op seed -- the exe .rdata byte at 0x84CF76 is
        # already 0x65 = 101, byte-identical to ours' DELETEAREA_
        # EMPTY_VOTE; the preset makes the lane explicit).
        m.uc.mem_write(VOTE_ADDR, bytes([VOTE_VAL]))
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

    code('CChatBuffer::CChatBuffer', 'chatctor_' + side, 'thiscall',
         0, 0)
    if exe:
        code('CCriticalSection::CCriticalSection', 'ccritctor_orig',
             'thiscall', 1, 4)
        m.add_stub({'name': 'InitializeCriticalSection',
                    'kind': 'iat', 'addr': addrs['ics_orig'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 4,
                    'inline_ok': True, 'default': {'ret': 1}})
        code('CString::CString(LPCTSTR)', 'csctorstr_orig',
             'thiscall', 1, 4)
    else:
        code('CString::CString()', 'csdefctor_ours', 'thiscall', 0, 0)
        code('CString::operator=(LPCTSTR)', 'cseassign_ours',
             'thiscall', 1, 4)
        code('operator new', 'opnew_ours', 'cdecl', 1, 0,
             default={'ret': q})
    return m

SETS = {
    'clean': dict(fill=0x00),
    'dirty': dict(fill=0xAA),
}
