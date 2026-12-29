"""Shared fixture for the #337 batch-13 Equip-family differential cases.

The Equip family (Character EquipHelmet/Shield/Weapon/Equip1HWeapon/
EquipOffHWeapon, CharacterOld EquipArmor/Helmet/Shield/Weapon, MonsterLayered
and MonsterLayeredSpell EquipWeapon, MonsterIcewindNew EquipWeapon) all share
the same shape: a virtual ClearColorEffects call through vtable slot 0x94,
CString/CResRef temporaries feeding CVidCell::SetResRef, CRes::CancelRequest
on the embedded cells, CVidPalette::SetRange over the master bitmap, and
CVidCell::SequenceSet/FrameSet on the current cell.

Per-side helper stub roster (all addresses resolved from the case's extra
table; ours-side names are map symbols, exe-side are the vanilla VAs):
  - ClearColorEffects is virtual: the object gets a synthetic vtable whose
    slot 0x94 holds one STUB_PAGE pocket on both sides, recorded under the
    common name 'CGameAnimationType::ClearColorEffects' (thiscall 1 arg).
  - exe inlines CVidCell::SetResRef into EquipWeapon as two out-of-line
    CResHelper<CResCell>/<CResCellHeader>::SetResRef calls (0x4428A0/
    0x442990, 3 args) plus a NATIVE tail per call site (pRes!=NULL guard,
    pRes->m_bCacheHeader = m_header.cResRef == "" via 0x78ABB0,
    m_bDoubleSize = bDoubleSize); ours calls CVidCell::SetResRef (4 args).
    The two helper calls are effect-free inline_ok stubs on the exe side;
    ours' one stub is a callable action (_cv_setresref_ours) that
    reproduces the native tail's two writes so the armed-cell states
    compare.
  - CString/CResRef temporaries: exe 0x7FA83C/0x7FCE63/0x7FCDFD (stdcall-pop
    0xC), 0x7FCC1A dtor, 0x7FCD07 operator=; ours CString::operator+ /
    operator= / dtor, CResRef ctors.  All inline_ok; operator= copies the
    4-byte CString m_pchData pointer with action='copy_ecx' so member
    assignments change this->member identically on both sides.
  - CString comparisons: exe strcmp 0x7E7A54, ours CStringCompare 0x901130,
    both inline_ok action='strcmp' over the planted fixture buffers (exe
    inlines `resRef != ""` as a length read, ours calls CStringCompare; the
    branch outcome agrees).
  - CVidCell::SequenceSet/FrameSet, CRes::CancelRequest, CVidPalette::SetRange
    and CUtil::UtilAssert are ordinary compared stubs.
  - GetCurrentFrameId (ours real body reads the fake cell +0xC4), GetObjectGame
    and GetMasterBitmap (ours real accessors / exe inline) are NOT stubbed:
    they run their real code over the planted chitin->game->master-bitmap
    blocks and make no recorded calls.

Derived-class layout shift: CGameAnimationTypeCharacter's packed layout
matches the exe exactly (shift 0); CharacterOld cells sit at exe+4, the
MonsterLayered/LayeredSpell/IcewindNew cells at exe+2 (some CString arrays
at +4).  As in c55cd70, ours' `this` is placed `shift = exe - ours` bytes
off the shared base so every embedded cell/palette/g1/g2 sub-object has the
same absolute address on both sides; field_map bridges the member offsets
for the state diff.  Cases assert the uniform shift for every pointer-valued
member they plant.

All fixture memory (strings, chitin/game blocks, fake cells) uses
Machine.preseed_heap in the same order on both sides so addresses are
identical across the two emulators.  Seeds happen after Machine's init
snapshots, so they are inputs, not compared state.
"""

import struct
from pathlib import Path

CLEAR_V = 0x61000200          # machine.STUB_PAGE + 0x200 (synthetic vtable)


def common_extra():
    return {
        'mirror_orig': 0x8F8E14,
        'mirror_ours': ('map', '?MIRROR_BAM@CGameAnimationType@@2HA'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        'setres_a_orig': 0x4428A0,
        'setres_b_orig': 0x442990,
        'setres_ours': ('map',
                        '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'resrefstr_orig': 0x78A970,
        'resrefchar_orig': 0x78A990,
        'resrefstr_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'resrefchar_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'csplus1_orig': 0x7FA83C,
        'csplus2_orig': 0x7FCE63,
        'csplus3_orig': 0x7FCDFD,
        'csdtor_orig': 0x7FCC1A,
        'csequ_orig': 0x7FCD07,
        'strcmp_orig': 0x7E7A54,
        'csplus1_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'csplus2_ours': ('map', '??H@YA?AVCString@@ABV0@D@Z'),
        'csplus3_ours': ('map', '??H@YA?AVCString@@ABV0@PBD@Z'),
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'csequ_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'strcmp_ours': ('map', '?CStringCompare@@YAHPBD0@Z'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'setrange_orig': 0x7BF7D0,
        'setrange_ours': ('map',
                          '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
    }


def new_this(side, ctx, key, exe_size):
    """Reserve the shared this span; return (this_addr, A, shift, span).

    A is the exe-side base address (shared absolute origin); ours' this is
    A + shift so that this + off_ours == A + off_exe for the members whose
    drift equals shift.
    """
    import machine
    off_o = ctx['off']['orig']
    off_u = ctx['off']['ours']
    shift = off_o[key] - off_u[key]
    a = (machine.BLK_PTR[0] + 0xF) & ~0xF
    if shift < 0:
        a += (-shift)
    span = max(exe_size, shift + (ctx.get('our_end') or 0)) + 0x20
    machine.BLK_PTR[0] = a + span
    this = a + (shift if side == 'ours' else 0)
    return this, a, shift, span


def embed_abs(a, ctx, member):
    return a + ctx['off']['orig'][member]


def aux(m, size):
    return m.preseed_heap(size, b'', 0)


def cstr_data(m, text):
    buf = aux(m, 64)
    data = buf + 12
    m.uc.mem_write(buf, struct.pack('<iii', -1, len(text), 63))
    m.uc.mem_write(data, text + b'\0')
    return data


def cstr_obj(m, text):
    data = cstr_data(m, text)
    obj = aux(m, 4)
    m.uc.mem_write(obj, struct.pack('<I', data))
    return obj, data


def set_member_cstr(m, off, data_ptr):
    m.uc.mem_write(m.this_addr + off, struct.pack('<I', data_ptr))


def _cv_setresref_ours(m, raw):
    """Callable stand-in for ours' CVidCell::SetResRef (src/CVidCell.cpp:4493).

    The exe INLINES CVidCell::SetResRef into EquipWeapon: two out-of-line
    helper-level SetResRef calls (0x4428A0 cell helper / 0x442990 header
    helper -- stubbed effect-free on the exe side above) followed by a
    NATIVE tail at every call site, e.g. 0x6D886E..0x6D887F:

        cmp DWORD PTR [ecx+0xA8],ebx   ; pRes != NULL guard
        je skip
        push 0x8C5CF8                  ; ""
        lea ecx,[ecx+0xBC]             ; &m_header.cResRef
        call 0x78ABB0                  ; CResRef::operator==(char const*)
        mov ecx,DWORD PTR [ecx+0xA8]
        mov DWORD PTR [ecx+0x7E],eax   ; pRes->m_bCacheHeader = result
        skip:
        mov DWORD PTR [ecx+0xD6],ebx   ; m_bDoubleSize = bDoubleSize

    ours' real body runs the same tail after its two helper SetResRefs
    (src/CVidCell.cpp:4496-4500), but the whole function is stubbed here,
    so this action reproduces the tail's observable writes or the states
    diverge by pRes+0x7E on every armed cell.  The helper-level effects
    (pRes/cResRef/bLoading updates inside 0x4428A0/0x442990) stay absent
    on BOTH sides, mirroring the exe-side stubs.  When the case registers
    the arg-pair probe (arm_probe), _cv_setresref_ours_probe additionally
    records the (bSetAutoRequest, bWarningIfMissing) pair this stub
    receives into per-cell probe cells -- those are the compared probe
    writes, not helper-level effects.  pRes layout per
    src/CRes.h pack(2) CResHelper: bLoading +0, pRes +4, cResRef +8, so
    on a CVidCell this: pRes = this+0xA8, header cResRef = this+0xBC,
    m_bDoubleSize = this+0xD6.
    """
    uc = m.uc
    this, bdouble = raw[0], raw[2]
    pres = struct.unpack('<I', uc.mem_read(this + 0xA8, 4))[0]
    if pres:
        # CResRef::operator==(char const*) 0x78ABB0: 8-byte case-insensitive
        # compare; against "" every non-zero ref byte mismatches the
        # literal's NUL, all-zero matches.
        eq = 1
        for i in range(8):
            c = uc.mem_read(this + 0xBC + i, 1)[0]
            if 0x41 <= c <= 0x5A:
                c += 0x20
            if c != 0:
                eq = 0
                break
        uc.mem_write(pres + 0x7E, struct.pack('<I', eq))
        m._rec_write(pres + 0x7E, 4, eq)
    uc.mem_write(this + 0xD6, struct.pack('<I', bdouble & 0xFFFFFFFF))
    m._rec_write(this + 0xD6, 4, bdouble & 0xFFFFFFFF)
    return 0, None


def _probe_cell(m, raw):
    """exe cell-helper (0x4428A0) probe: record its (bSetAutoRequest,
    bWarningIfMissing) argument pair into the receiver cell's probe slot.
    raw[0] = cellbase+0xA4 (ecx), raw[2]/raw[3] = the two BOOL stack args
    (pushed right-to-left: first push = warn, second = auto).  Writes go
    through mem_write+_rec_write so they land in the compared write
    stream; with no registered probe this is inert."""
    slots = getattr(m, '_probe_cell_slots', None)
    if slots:
        slot = slots.get(raw[0] - 0xA4)
        if slot is not None:
            v = (raw[2] & 1) | ((raw[3] & 1) << 8)
            m.uc.mem_write(slot, struct.pack('<I', v))
            m._rec_write(slot, 4, v)
    return 0, None


def _probe_hdr(m, raw):
    """exe header-helper (0x442990) probe: same pair, receiver
    cellbase+0xB4."""
    slots = getattr(m, '_probe_hdr_slots', None)
    if slots:
        slot = slots.get(raw[0] - 0xB4)
        if slot is not None:
            v = (raw[2] & 1) | ((raw[3] & 1) << 8)
            m.uc.mem_write(slot, struct.pack('<I', v))
            m._rec_write(slot, 4, v)
    return 0, None


def _cv_setresref_ours_probe(m, raw):
    """ours-side SetResRef action: the arg-pair probe wrapped around the
    native-tail stand-in.  ours reaches CVidCell::SetResRef out-of-line
    with raw[3]=bSetAutoRequest, raw[4]=bWarningIfMissing and its body
    forwards (bSetAutoRequest, FALSE) to the header helper
    (src/CVidCell.cpp:4494), so the hdr slot records (raw[3]&1) -- the
    warn bit is structurally 0 in ours.  The exe's tail G1 site runs the
    helper machinery FULLY INLINED (no 0x4428A0 call, but a real
    0x442990 header call at 0x6ca70b with receiver edi+0xB4,
    edi=lea [esi+0x88e] m_g1VidCellWeaponBase), so that cellbase is
    cell-skip-listed by the case while its hdr slot still records on
    both sides."""
    if getattr(m, '_probe_cell_slots', None) is not None:
        base = raw[0]
        slot = m._probe_cell_slots.get(base)
        if slot is not None and base not in m._probe_cell_skip:
            v = (raw[3] & 1) | ((raw[4] & 1) << 8)
            m.uc.mem_write(slot, struct.pack('<I', v))
            m._rec_write(slot, 4, v)
        hslot = m._probe_hdr_slots.get(base)
        if hslot is not None:
            v = raw[3] & 1
            m.uc.mem_write(hslot, struct.pack('<I', v))
            m._rec_write(hslot, 4, v)
    return _cv_setresref_ours(m, raw)


def _probe_concat(m, raw):
    """CString::operator+ probe: when the LEFT operand (stack [esp+8],
    first param after the sret slot) is a registered planted member
    CString, record its first-4-data-bytes into the shared concat probe
    cell.  Each member-left concat becomes one compared write, so an
    operand-identity divergence (m_heightCode vs m_heightCodeHelmet)
    surfaces even though the concat result itself is phantom on both
    sides (inline_ok stubs materialize nothing).  Inert without a
    registered probe."""
    slots = getattr(m, '_probe_cstrs', None)
    if slots:
        from unicorn.x86_const import UC_X86_REG_ESP
        esp = m.uc.reg_read(UC_X86_REG_ESP)
        left = struct.unpack('<I', m.uc.mem_read(esp + 8, 4))[0]
        v = slots.get(left)
        if v is not None:
            cell = m._probe_concat_cell
            m.uc.mem_write(cell, struct.pack('<I', v))
            m._rec_write(cell, 4, v)
    return 0, None


def arm_probe(m, side, ctx, a, cell_members, cstr_members, inp,
              cell_skip=()):
    """Register the opt-in observability probes (inp['probe']).

    Allocates one 4-byte cell slot and one hdr slot per member cellbase
    plus the shared concat probe cell -- deterministic aux order on both
    sides gives identical addresses.  Registration must happen AFTER
    plant_cells so the CString data pointers are planted when read.
    CAVEAT: any probe set whose run concatenates an UNPLANTED member
    CString records 0x00000000 on the side that reads it -- plant every
    member the exe concatenates in probe sets (e.g. m_heightCodeHelmet)
    or the lane is a fixture artifact, not a real diff."""
    if not inp.get('probe'):
        return
    m._probe_cell_skip = frozenset(
        embed_abs(a, ctx, name) for name in cell_skip)
    m._probe_cell_slots = {}
    m._probe_hdr_slots = {}
    for name in cell_members:
        base = embed_abs(a, ctx, name)
        m._probe_cell_slots[base] = aux(m, 4)
        m._probe_hdr_slots[base] = aux(m, 4)
    m._probe_concat_cell = aux(m, 4)
    off = ctx['off'][side]
    m._probe_cstrs = {}
    for name in cstr_members:
        cobj = m.this_addr + off[name]
        dptr = struct.unpack('<I', m.uc.mem_read(cobj, 4))[0]
        val = struct.unpack('<I', m.uc.mem_read(dptr, 4))[0] if dptr else 0
        m._probe_cstrs[cobj] = val


def add_common_stubs(m, side, addrs, inp, assert_noreturn=True):
    """Install every helper stub on one side."""
    # virtual ClearColorEffects
    m.add_stub({'name': 'CGameAnimationType::ClearColorEffects', 'kind': 'code',
                'addr': CLEAR_V, 'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    # SetResRef chains (inline_ok)
    if side == 'orig':
        m.add_stub({'name': 'CVidCell::SetResRef#cell', 'kind': 'code',
                    'addr': addrs['setres_a_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'action': _probe_cell})
        m.add_stub({'name': 'CVidCell::SetResRef#hdr', 'kind': 'code',
                    'addr': addrs['setres_b_orig'], 'conv': 'thiscall',
                    'nargs': 3, 'pop': 12, 'inline_ok': True,
                    'action': _probe_hdr})
        m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                    'addr': addrs['resrefstr_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                    'addr': addrs['resrefchar_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'ret': 'ecx', 'inline_ok': True})
        for key in ('csplus1_orig', 'csplus2_orig', 'csplus3_orig'):
            m.add_stub({'name': 'CString::operator+', 'kind': 'code',
                        'addr': addrs[key], 'conv': 'cdecl', 'nargs': 0,
                        'pop': 12, 'inline_ok': True,
                        'action': _probe_concat})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['csdtor_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                    'addr': addrs['csequ_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'copy_ecx', 'n': 4,
                    'inline_ok': True})
        m.add_stub({'name': 'strcmp', 'kind': 'code',
                    'addr': addrs['strcmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'strcmp',
                    'inline_ok': True})
    else:
        m.add_stub({'name': 'CVidCell::SetResRef', 'kind': 'code',
                    'addr': addrs['setres_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16, 'inline_ok': True,
                    'action': _cv_setresref_ours_probe})
        m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                    'addr': addrs['resrefstr_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                    'addr': addrs['resrefchar_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'ret': 'ecx', 'inline_ok': True})
        for key in ('csplus1_ours', 'csplus2_ours', 'csplus3_ours'):
            m.add_stub({'name': 'CString::operator+', 'kind': 'code',
                        'addr': addrs[key], 'conv': 'cdecl', 'nargs': 0,
                        'pop': 0, 'inline_ok': True,
                        'action': _probe_concat})
        m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                    'addr': addrs['csdtor_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True})
        m.add_stub({'name': 'CString::operator=', 'kind': 'code',
                    'addr': addrs['csequ_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'copy_ecx', 'n': 4,
                    'inline_ok': True})
        m.add_stub({'name': 'strcmp', 'kind': 'code',
                    'addr': addrs['strcmp_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'action': 'strcmp',
                    'inline_ok': True})
    # semantic stubs compared across sides
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 1}})
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['setrange_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, 0xFFFF, 0xFFFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': assert_noreturn,
                'arg_masks': [0, 0, 0, 0], 'default': {'ret': 0}})


def plant_env(m, side, addrs, ctx, inp):
    """Plant MIRROR_BAM, g_pBaldurChitin -> CInfGame, and the fake vtable."""
    m.uc.mem_write(addrs['mirror_' + side],
                   struct.pack('<I', inp.get('mirror', 0)))
    chitin = aux(m, 0x2000)
    game = aux(m, 0x3900)
    if side == 'orig':
        game_off = 0x1C54
    else:
        import layout
        game_off = layout.our_offsets(
            Path(ctx['pdb']), 'CBaldurChitin')['m_pObjectGame'][0]
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_off, struct.pack('<I', game))
    vtbl = aux(m, 0x100)
    m.uc.mem_write(vtbl + 0x94, struct.pack('<I', CLEAR_V))
    m.set_this(0, struct.pack('<I', vtbl))
    return {'chitin': chitin, 'game': game, 'vtbl': vtbl}


def plant_cells(m, side, ctx, inp, a, fake_cell, cell_members,
                cancel_member=None, cancel_obj=0):
    """Plant optional per-CString values, base pointer, fake current cell,
    and optional CRes::pRes on the cancel cell members."""
    off = ctx['off'][side]
    # SetResRef clears a cell's m_bDoubleSize (+0xD6): set in the state the
    # writes are replayed on (at ours' offsets, as the field map gives them),
    # it shows WHICH cell each BAM goes to. The stubs' call list does not:
    # CharacterOld::EquipArmor gave the "E" BAMs to the Base cells and was
    # EQUAL.
    init = bytearray(m.this_init)
    for name, at in ctx['off']['ours'].items():
        if 'VidCell' in name and not name.startswith('m_currentVidCell'):
            struct.pack_into('<I', init, at + 0xD6, 7)
    m.this_init = bytes(init)
    if 'cstrings' in inp:
        for name, text in inp['cstrings'].items():
            data = cstr_data(m, text)
            set_member_cstr(m, off[name], data)
    if inp.get('frame_cell', True):
        # fake m_currentVidCell so GetCurrentFrameId / inline +0xC4 read works
        m.uc.mem_write(fake_cell + 0xC4,
                       struct.pack('<H', inp.get('frame', 0) & 0xFFFF))
        m.set_this(off['m_currentVidCell'], struct.pack('<I', fake_cell))
    for name, target in (inp.get('ptrs') or {}).items():
        if target == 0:
            val = 0
        elif isinstance(target, str):
            val = embed_abs(a, ctx, target)
        else:
            val = target
        m.set_this(off[name], struct.pack('<I', val))
    for name, val in (inp.get('u32s') or {}).items():
        m.set_this(off[name], struct.pack('<I', val & 0xFFFFFFFF))
    for name, val in (inp.get('u16s') or {}).items():
        m.set_this(off[name], struct.pack('<H', val & 0xFFFF))
    for name, val in (inp.get('u8s') or {}).items():
        m.set_this(off[name], struct.pack('<B', val & 0xFF))
    if inp.get('cancel_live'):
        for name in cell_members:
            m.set_this(off[name] + 0xA8, struct.pack('<I', cancel_obj))


def check_shift(ctx, shift, members):
    off_o = ctx['off']['orig']
    off_u = ctx['off']['ours']
    for name in members:
        d = off_o[name] - off_u[name]
        assert d == shift, (name, hex(off_o[name]), hex(off_u[name]), d, shift)


def make_args_blocks(specs):
    """specs: list of (name, size, mode); allocate deterministic blk blocks."""
    from machine import blk_alloc
    return [(n, blk_alloc(sz), sz, mode) for n, sz, mode in specs]
