"""0x57A970 CProjectile850DDC::sub_88(this) -- the wave-of-puffs spawner
(evidence docs/evidence/57A970.md is read-only; this case upgrades).

Exe 0x57A970 (thiscall, plain ret, SEH frame): guard 1 -- m_sPuff length
== 0 -> return (exe: word [esi+0x2E6]; ours: std::string size at
m_sPuff+0x10, read at 0x6e5374).  Guard 2 -- m_puffPoints empty
(begin == end) -> return.  Per point (8-byte CPoint, begin @ member+0 /
end @ member+4 both sides): operator new(0x2AE) -> CString(c_str()) ->
CResRef(const CString&) (returns eax = out-resref; caller pushes
[eax+4],[eax] BY VALUE) -> CProjectileSingleTarget ctor (thiscall,
2 resref dwords) -> CString dtor.  All four callees are OUT-OF-LINE on
both sides (exe calls 0x7fcc88/0x78a970/0x578110/0x7fcc1a; ours goes
through ILT thunks to ??0CString/??0CResRef/??0CProjectile850D54/
??1CString), so call counts match without normalisation.  Then
m_visualEffect (12-byte copy), m_bHasHeight = 1 on the puff, and if
m_bRandomPuffFrame == 1: GetSequenceLength(0, FALSE); nLength != 0 ->
FrameSet(rand() % nLength) else FrameSet(0).  Tail: field_2A0 byte,
field_2EE word -> puff field_1D8, and puff speed = (m_nPuffSpeed +
(m_nPuffSpeedRandom ? rand() % it : 0)) * m_speed / 100 (0x51eb851f
magic both sides).  Fire(AREA, sourceId, INVALID, x, y, height, type)
dispatched through puff vfptr slot 0x6C -- the exe stores vptr 0x850D54
itself at 0x57aa22; ours' stubbed ctor skips its store, so the case
seeds each side's own ??_7CProjectile850D54@@6B@ at puff+0 and hooks
the slot-0x6C thunk read from each side's image.  Ours
(src/CProjectileSingleTarget.cpp:1128) is the same body; the prior WSO
guarded the random-frame block with the inverse condition -- ours
matches the exe (+== 1 -> randomize).

Fixture seams: the string seed is PER SIDE (interiors genuinely
differ -- exe TString {ptr @+4, len @+8} per c579b40; ours is MSVC
std::string {SSO buf @+0, size @+0x10, capacity @+0x14} per the
0x6e5374/0x6e53ad reads -- len <= 15 keeps the inline c_str path, so
no heap pointer is needed).  The vector seed uses each side's live
m_puffPoints base (interior begin @+0 / end @+4 identical both sides).
INVALID_INDEX is not seeded: exe pushes ds:0x851878 and ours pushes
?INVALID_INDEX@CGameObjectArray@@2HB (0xc58b00), both statically
0xffffffff in their images.  new/ctor/Fire land in bump blocks (not
members, invisible); allocation order is identical per side so the
shared blob VAs (cstr/resref/points/area/puff) compare equal in the
call records.  Control flips: set D (puff len 0) and set E (empty
vector) kill every call input-driven; set B vs F flip the FrameSet arm
through the GetSequenceLength stub rets (10 -> FrameSet(7), 0 ->
FrameSet(0)), the FrameSet arg recorded in the call list proves each
side did the same math.

Second read (Task 259): the whole listing 0x57A970..0x57AB3E (the ret at
0x57AB3D; what follows in the row's byte span is other functions) against
src/CProjectileSingleTarget.cpp:1128, the same everywhere: the two guards
(len word [esi+0x2E6] test at 0x57A9A4, begin == end at 0x57A9D5), the
per-point operator new(0x2AE) / CString(c_str()) / CResRef(const CString&)
by value / puff ctor / ~CString chain (0x57A9AE..0x57AA25), m_bRandomPuffFrame
read BEFORE the ctor (mov bl,[esi+0x316] at 0x57A9D9) and tested with cmp
bl,1 (0x57AA1F), the 12-byte m_visualEffect copy, m_bHasHeight = 1 at
puff+0x16A, and eax,0xff of GetSequenceLength (0x57AA5B), the two FrameSet
arms, field_2A0 byte and the field_2EE WORD -> puff+0x1D8, the signed
rand() % m_nPuffSpeedRandom (test ebx,ebx), (m_nPuffSpeed + nRandom) *
movsx(m_speed) / 100 (0x51EB851F, sar 5, sign fix) stored as a WORD at
puff+0x70, and the seven Fire pushes in reverse order (pArea [esi+0xEA],
m_sourceId, INVALID_INDEX, x, y, m_nHeight dword, m_nType zero-extended
WORD).

CASE GAPS found here and closed: (1) the receivers of GetSequenceLength /
FrameSet were masked and the puff block was all zero, so WHICH member of
the puff was used as the cell was never compared -- m_animation is now
planted with a tag and decoys at each side's own offset and the receivers
are compared; (2) the two resref dwords handed to the puff ctor (and the
puff ctor receiver) were masked -- compared now: both sides copy them from
the CResRef ctor's returned pointer, so the stub's blob is what is read
(mutation proof: the cell tag moved to a decoy slot on ours only -> B, F,
K, L DIFF, the other 10 EQUAL).

8 new sets, written by hand: G m_nType 0x8007 (zero-extended WORD vs the
SHORT cast), H m_bRandomPuffFrame 2, I negative m_nPuffSpeedRandom, J
negative m_nPuffSpeed and m_speed, K GetSequenceLength 0x100 (BYTE 0), L
three points with distinct rand scripts per round, M LONG members beyond
16 bits (speed truncated to a WORD), N negative m_nHeight and field_2EE
with garbage above the WORD.

NOT TESTED: the failed-new arm (je 0x57AA8B -> writes through a NULL puff:
UB in the exe, ours throws); CString ctor/dtor and CResRef ctor receivers
(stack temporaries of each side); the callee bodies (operator new, the
puff ctor, CVidCell::GetSequenceLength / FrameSet, Fire -- own cases); an
overflowing (m_nPuffSpeed + nRandom) * m_speed (int overflow: UB in both).
"""

import struct

EXE_OFF = {'vt_puff': 0x850D54,   # ??_7CProjectile850D54@@6B@ (exe stores it at 0x57aa22)
           'fire_slot': 0x6C,     # call [edx+0x6C] at 0x57ab01
           'new': 0x7FC95B,       # operator new, cdecl (caller add esp,4 @0x57a9ba)
           'cstr_ctor': 0x7FCC88, 'cstr_dtor': 0x7FCC1A,
           'resref_ctor': 0x78A970, 'puff_ctor': 0x578110,
           'rand': 0x7E8160,
           'gsl': 0x7ADAE0,       # CVidCell::GetSequenceLength
           'fs': 0x7ADFF0}        # CVidCell::FrameSet

CASE = {
    'name': 'CProjectile850DDC::sub_88',
    'short': 'Projectile850DDC::sub88',
    'exe': 0x57A970,
    'ours': ('map', '?sub_88@CProjectile850DDC@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x360,
    'members': ('m_visualEffect', 'field_2A0', 'field_2EE',
                'm_puffPoints', 'm_nPuffSpeed', 'm_nPuffSpeedRandom',
                'm_bRandomPuffFrame', 'm_speed', 'm_sourceId',
                'm_pArea', 'm_nHeight', 'm_nType', 'm_animation'),
    'field_mapped': True,
    'extra': {
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'cstr_ctor_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'cstr_dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'resref_ctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'puff_ctor_ours': ('map', '??0CProjectile850D54@@QAE@VCResRef@@@Z'),
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),  # compat shim of CRT rand
        'gsl_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
        'fs_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'vt854_ours': ('map', '??_7CProjectile850D54@@6B@'),
    },
    'returns': 'void',
}


def _vtable_slot(pe, vt_addr, slot_off):
    """raw slot value (the ILT thunk the image itself stores) -- hooking
    that VA intercepts the dispatch before the thunk executes."""
    fo = pe.foff(vt_addr - pe.image_base)
    return struct.unpack_from('<I', pe.data, fo + slot_off)[0]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    p = struct.pack
    # per-side callee VAs: exe literals vs resolved extra keys
    if side == 'orig':
        a = {'new': EXE_OFF['new'], 'cstr_ctor': EXE_OFF['cstr_ctor'],
             'cstr_dtor': EXE_OFF['cstr_dtor'],
             'resref_ctor': EXE_OFF['resref_ctor'],
             'puff_ctor': EXE_OFF['puff_ctor'], 'rand': EXE_OFF['rand'],
             'gsl': EXE_OFF['gsl'], 'fs': EXE_OFF['fs']}
    else:
        a = {'new': addrs['new_ours'], 'cstr_ctor': addrs['cstr_ctor_ours'],
             'cstr_dtor': addrs['cstr_dtor_ours'],
             'resref_ctor': addrs['resref_ctor_ours'],
             'puff_ctor': addrs['puff_ctor_ours'],
             'rand': addrs['rand_ours'], 'gsl': addrs['gsl_ours'],
             'fs': addrs['fs_ours']}
    # each side's own puff vtable image VA
    vt = EXE_OFF['vt_puff'] if side == 'orig' else addrs['vt854_ours']
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    cstr = blk_alloc(0x10)       # exe-side c_str target; ours seeds SSO instead
    resref = blk_alloc(8)        # what the CResRef stub hands back (by value)
    points = blk_alloc(8 * max(2, len(inp['pts'])))   # 8-byte CPoint entries
    area = blk_alloc(0x10)
    puff = blk_alloc(0x2AE)      # operator new's fixed block (reused per loop)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    # Seed the puff's vfptr slot: both stubbed ctors skip the real vptr
    # store, and ours' Fire dispatch (`mov edx,[ecx]; call [edx+0x6C]`)
    # needs [puff+0] to be the built ??_7CProjectile850D54@@6B@.  The exe
    # stores 0x850D54 itself at 0x57aa22, so its seed is redundant and
    # harmless -- kept symmetric so the setup lanes match.  (rets_writes
    # cannot do this: its slots index STACK args only, and the receiver
    # travels in ECX.)
    m.uc.mem_write(puff, p('<I', vt))

    # m_sPuff: interiors differ per side, bases are live (ctx off).
    o = ctx['off'][side]
    # The puff's m_animation (CVidCell* at +0x192 in the exe, read at
    # 0x57aa4e / 0x57aa7c / 0x57aa83): the stubbed ctor never builds it, so
    # a tag is planted at each side's own offset with decoys around it --
    # GetSequenceLength / FrameSet receivers are compared unmasked.
    ao = o['m_animation']
    m.uc.mem_write(puff + ao, p('<I', 0x33330000))
    for d in (-8, -4, 4, 8):
        m.uc.mem_write(puff + ao + d, p('<I', 0x44440000 + d & 0xFFFF))
    name = inp['puff']
    if side == 'orig':           # TString: ptr @+4, len @+8 (c579b40)
        m.uc.mem_write(this + o['m_sPuff'] + 4, p('<I', cstr))
        m.uc.mem_write(this + o['m_sPuff'] + 8, p('<I', len(name)))
        m.uc.mem_write(cstr, name + b'\0')
    else:                        # MSVC std::string: SSO buf @+0 (len <= 15
        base = this + o['m_sPuff']   # keeps the inline c_str path at the
        m.uc.mem_write(base, name + b'\0')   # cap check, 0x6e53ad), size
        m.uc.mem_write(base + 0x10, p('<I', len(name)))  # @+0x10 (0x6e5374),
        m.uc.mem_write(base + 0x14, p('<I', 0xF))        # cap @+0x14.
    # m_puffPoints: begin @ member+0, end @ member+4 (same interior both).
    m.set_this(o['m_puffPoints'],
               p('<II', points, points + 8 * len(inp['pts'])))
    for i, (x, y) in enumerate(inp['pts']):
        m.uc.mem_write(points + 8 * i, p('<II', x, y))
    # scalar seeds (same names/layouts both sides)
    m.set_this(o['m_visualEffect'], p('<3i', *inp['vis']))
    m.set_this(o['field_2A0'], p('<I', inp['f2a0']))
    m.set_this(o['field_2EE'], p('<i', inp['f2ee']))
    m.set_this(o['m_nPuffSpeed'], p('<i', inp['pspeed']))
    m.set_this(o['m_nPuffSpeedRandom'], p('<i', inp['prandspeed']))
    m.set_this(o['m_bRandomPuffFrame'], p('<B', inp['randframe']))
    m.set_this(o['m_speed'], p('<h', inp['speed']))
    m.set_this(o['m_sourceId'], p('<I', inp['src']))
    m.set_this(o['m_pArea'], p('<I', area))
    m.set_this(o['m_nHeight'], p('<i', inp['height']))
    m.set_this(o['m_nType'], p('<H', inp['type'] & 0xFFFF))

    # Fire hook: each side's own vtable image, slot 0x6C.
    m.add_stub({'name': 'CProjectile850D54::Fire', 'kind': 'code',
                'addr': _vtable_slot(pe, vt, EXE_OFF['fire_slot']),
                'conv': 'thiscall', 'nargs': 7, 'pop': 28,
                'arg_masks': [0, None, None, None, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': a['new'], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': puff}})
    # puff ctor: ret = ecx (ours saves eax as the puff ptr at 0x6e53ed;
    # the exe ignores eax and uses edi).  Same spec both sides so the ret
    # tokens compare.
    m.add_stub({'name': 'CProjectile850D54::ctor', 'kind': 'code',
                'addr': a['puff_ctor'], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                'ret': 'ecx'})
    m.uc.mem_write(resref, p('<2I', *struct.unpack('<2I', name.ljust(8, b'\0')[:8])))
    # the ctor's return (this = the caller's temporary in real life) is
    # what BOTH sides copy the by-value argument from: the exe reads
    # [eax+4],[eax] at 0x57a9f3, ours the same way through eax (a different
    # byte written into ours' own temporary changes nothing on either side)
    m.add_stub({'name': 'CResRef::CResRef(CString const&)', 'kind': 'code',
                'addr': a['resref_ctor'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': resref}})
    m.add_stub({'name': 'CString::CString(char const*)', 'kind': 'code',
                'addr': a['cstr_ctor'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': a['cstr_dtor'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': a['rand'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'rets': inp['rand_rets']})
    m.add_stub({'name': 'CVidCell::GetSequenceLength', 'kind': 'code',
                'addr': a['gsl'], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
                'rets': inp['gsl_rets']})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': a['fs'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(puff=b'PUFFSND1', pts=[(100, 200), (300, 400)],
                vis=(1, 2, 3), f2a0=3, f2ee=0x1234, pspeed=120,
                prandspeed=0, randframe=0, speed=300, src=0xBEEF,
                height=5, type=7, gsl_rets=[], rand_rets=[])
    base.update(kw)
    return base


SETS = {
    'A-base-two-points': _s(),
    'B-random-frame': _s(randframe=1, prandspeed=50, gsl_rets=[10, 10],
                         rand_rets=[47, 133, 47, 133]),
    'C-one-point': _s(pts=[(7, 9)]),
    'D-empty-puff-name': _s(puff=b''),
    'E-empty-point-vector': _s(pts=[]),
    'F-random-frame-zero-seq': _s(randframe=1, prandspeed=50,
                                  gsl_rets=[0, 0], rand_rets=[133, 133]),
    # ---- second read (Task 259) ----
    # m_nType with the sign bit set: the exe zero-extends the WORD into the
    # dword it pushes (xor eax,eax; mov ax,[esi+0x32c] at 0x57aaf1), ours
    # casts to SHORT -- the Fire nType lane is compared at full width
    'G-ntype-negative': _s(type=0x8007),
    # m_bRandomPuffFrame 2: cmp bl,1 (0x57aa1f) is an equality test, not a
    # boolean one -- no GetSequenceLength, no FrameSet
    'H-randframe-2': _s(randframe=2, prandspeed=50, rand_rets=[133, 133],
                        gsl_rets=[10, 10]),
    # m_nPuffSpeedRandom negative: test ebx,ebx (0x57aaa6) is nonzero ->
    # signed idiv; 133 % -50 = 33 (sign of the dividend) on both sides
    'I-neg-prandspeed': _s(prandspeed=-50, rand_rets=[133, 133]),
    # negative m_nPuffSpeed and m_speed (movsx at 0x57aac8): (-120) * (-300)
    # / 100 = 360 through the signed magic division (sar/shr/add)
    'J-neg-speeds': _s(pspeed=-120, speed=-300),
    # GetSequenceLength returns 0x100: and eax,0xff (0x57aa5b) takes the
    # BYTE 0 -> FrameSet(0) arm, no frame rand
    'K-gsl-0x100': _s(randframe=1, prandspeed=50, gsl_rets=[0x100, 0x100],
                      rand_rets=[47, 133, 47, 133]),
    # three points: a distinct GetSequenceLength / rand return every round
    # (10 -> FrameSet(7); 0x105 -> BYTE 5 -> FrameSet(100 % 5 = 0); 0 ->
    # FrameSet(0)) and a distinct speed rand -- the scripts must be eaten
    # in the same order on both sides
    'L-three-points-rand-order': _s(pts=[(1, 2), (300, 400), (500, 600)],
                                    randframe=1, prandspeed=50,
                                    gsl_rets=[10, 0x105, 0],
                                    rand_rets=[7, 100, 100, 33, 9, 60]),
    # LONG members beyond 16 bits (m_nPuffSpeed, m_nPuffSpeedRandom are
    # dwords: [esi+0x306]/[esi+0x30a]): (100000 + 32767) * 3000 / 100 =
    # 3983010 -> stored as the WORD 0xC7D2 at puff+0x70
    'M-wide-longs': _s(pspeed=100000, prandspeed=100000, speed=3000,
                       rand_rets=[32767, 32767]),
    # negative m_nHeight (a raw dword [esi+0x328]) and field_2EE with
    # garbage above the WORD (only [esi+0x2ee] as a WORD -> puff+0x1D8)
    'N-neg-height-f2ee-high': _s(height=-5, f2ee=0xFFFF1234 - (1 << 32)),
}
