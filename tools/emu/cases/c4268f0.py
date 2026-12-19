"""0x4268F0 CBaldurChitin::AddPlayedMovie(const CResRef& cResMovie) -> void.

Marks a movie as played in the ini (survey row; ours
src/CBaldurChitin.cpp:2359).  Listing 0x4268f0..0x42696d (exe, SEH
prologue verified) vs ours:

    sRes (default ctor)                          exe: INLINED tombstone --
                                                `mov eax,[0x8c1758]` shared
                                                empty-CString global stored
                                                to the stack slot (stack ->
                                                dropped); ours REAL
                                                ??0CString@@QAE@XZ --
                                                ours-only inline_ok
                                                (c43d590 ctordef rule)
    cResMovie.CopyToString(sRes)                 both sides REAL-callable
                                                0x78a9f0 /
                                                ?CopyToString@CResRef@@QBEX
                                                AAVCString@@@Z (the
                                                CString& overload): this =
                                                &cResMovie (param slot),
                                                arg0 = &sRes (stack) --
                                                stubbed with rets_writes
                                                [(0, [movie_ptr])]: the
                                                write materializes
                                                sRes.m_pchData = movie_ptr
                                                (lands on the stack ->
                                                dropped from the stream)
                                                so the WPPS key lane reads
                                                real bytes below
    GetIniFileName()                             vcall [vt+0xA0] both sides
                                                -- planted fake vtable,
                                                shared STUB_PAGE vstub
                                                (c425680 idiom; slot parity
                                                enforced by firing)
    WritePrivateProfileStringA(                  exe: IAT [0x847308] stdcall
    "Movies", sRes, "1", GetIniFileName())       ret 4; ours: compat cdecl
                                                -- 4 lanes by CONTENT via
                                                arg_cstr; the key lane
                                                derefs through sRes's
                                                m_pchData written by the
                                                CopyToString stub
    ~CString()                                   exe 0x7fcc1a / ours
                                                ??1CString@@QAE@XZ

Comparison surface = stub stream: ctor(ours-only)/CopyToString/dtor
pairing + the WPPS 4-lane call.  The movie-name value flows only via
the planted pointer (per-set movie blk), so alt-movie exercises real
flow-through of the arg into the key lane.  No non-stack stores in the
body; the SEH scope slot and the sRes temp live in the dropped stack
region.

Plants: [exe 0x8c1758] = 0 (tombstone read), fake vtable at this+0
(slot 0xA0), ini-path blk ("baldur.ini"), per-set movie-name blk,
cResMovie 'ref' block (arg never deref'd by the body).

Expected verdicts: all sets EQUAL -- same stub stream per side.
"""

import struct
from pathlib import Path

# exe side: frozen.  ours side: vtable slot 0xA0 parity enforced by firing.
EXE_TOMBSTONE = 0x8C1758  # shared empty-CString global (inlined default ctor)
EXE_VTBL_SLOT = 0xA0      # CBaldurChitin::GetIniFileName vtable slot
EXE_WPPS_IAT = 0x847308   # WritePrivateProfileStringA IAT slot
EXE_CTS = 0x78A9F0        # CResRef::CopyToString(CString&)
EXE_CTOR = 0x7FCC1A       # ~CString

CASE = {
    'name': 'CBaldurChitin::AddPlayedMovie',
    'short': 'CBaldurChitin-AddPlayedMovie',
    'exe': 0x4268F0,
    'ours': ('map', '?AddPlayedMovie@CBaldurChitin@@QAEXABVCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurChitin',
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'tombstone': EXE_TOMBSTONE,
        'cts': EXE_CTS,
        'cts_ours': ('map', '?CopyToString@CResRef@@QBEXAAVCString@@@Z'),
        'ctordef_ours': ('map', '??0CString@@QAE@XZ'),
        'dtor': EXE_CTOR,
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'wpps': EXE_WPPS_IAT,
        'wpps_ours': ('map', '?WritePrivateProfileStringA@@YAHPBD000@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vt = blk_alloc(0x104)
    ini = blk_alloc(0x20)
    movie = blk_alloc(0x10)
    crr = blk_alloc(0x10)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('cResMovie', crr, 4, 'ref')])

    # -- plants ------------------------------------------------------------
    m.uc.mem_write(ini, b'baldur.ini\0')
    m.uc.mem_write(movie, inp['movie'].encode('latin-1') + b'\0')
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + EXE_VTBL_SLOT, struct.pack('<I', STUB_PAGE + 0x100))
    if side == 'orig':
        # the inlined default ctor's source: shared empty-CString dword
        m.uc.mem_write(a('tombstone'), struct.pack('<I', 0))

    # -- stubs -------------------------------------------------------------
    m.add_stub({'name': 'CBaldurChitin::GetIniFileName (vcall)',
                'kind': 'code', 'addr': STUB_PAGE + 0x100,
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'rets': [ini]})
    if side == 'ours':
        # exe inlines the default ctor; ours calls it (inline_ok)
        m.add_stub({'name': 'CString::CString()', 'kind': 'code',
                    'addr': a('ctordef'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0], 'default': {'ret': 0},
                    'inline_ok': True})
    # materialize sRes.m_pchData = movie blk so the WPPS key lane reads
    # the same bytes both sides (the write itself lands on the stack)
    m.add_stub({'name': 'CResRef::CopyToString(CString&)', 'kind': 'code',
                'addr': a('cts'), 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, 0], 'default': {'ret': 0},
                'rets_writes': [[(0, [movie])]]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a('dtor'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0]})
    m.add_stub({'name': 'WritePrivateProfileStringA',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('wpps'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 4, 'pop': 16 if side == 'orig' else 0,
                'arg_cstr': [True, True, True, True],
                'default': {'ret': 1}})
    return m


W = dict(movie='MOVIE01')

SETS = {
    # full path: ctor + CopyToString + vcall + WPPS("Movies", name, "1", ini)
    'full': dict(W),
    # different movie name: value flows into the key lane both sides
    'alt-movie': dict(W, movie='DRAG005'),
}
