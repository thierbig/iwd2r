"""0x534600 CProjectileMAGMISS::CProjectileMAGMISS(this, SHORT count,
USHORT unused) -- Magic Missile barrage ctor (vtable 0x84E838; evidence
docs/evidence/534600.md; ctor family fixture c5319a0/c52cce0).

Exe (0x534600..0x534769, ret 8): builds the ANYONE CAIObjectType temp
(inline default stamp + Set 0x40B6E0 with &ANYONE); calls the
CProjectileFollowUp base ctor 0x533CB0 with (0x16, CResRef("MAGMISS"),
count, 300, TRUE, ANYONE) -- stubbed both sides (nargs 21 / pop 0x54; all
21 dwords compared: the resref + scalars, and the 15 by-value ANYONE
dwords through the planted static and the copy stand-in below); mirrors
the missile fields (+0x1CA=10, +0x1CE=7, +0x1BE=0, +0x1C2=0, +0x1C6=1,
WORD +0x1D2=0x80, +0x1D4=0, WORD +0x1D8=1), CResRef op=("") on
m_fireSoundRef (real both sides), INVALID_INDEX stores to
m_callBackProjectile/field_182, CString operator=("") on m_sVisualEffect
(assign_ecx, inline_ok), the CAIObjectType 11-arg default ctor 0x40AE80
into a local temp, its m_nEnemyAlly = EA_NOTGOOD (byte 0x1F) store,
m_targetType.Set(temp) 0x40B6E0, m_checkLOS = TRUE (+0x2F4), and the
temp's CString destructor (0x7FCC1A).

Unified call stream: exe's two 0x40B6E0 Set calls (ANYONE temp then
m_targetType.Set) share one stub name; ours' CAIObjectType copy-ctor
(??0CAIObjectType@@QAE@ABV0@@Z, for the by-value ANYONE argument) and
its Set call use the same stub name/spec, so the sequences line up.
The EA_NOTGOOD byte store is a stack-local write the call record cannot
see; a call-site probe at the second Set (the m_targetType.Set call)
reads temp+4 and records it into this+PROBE_OFF through _rec_write, so
the byte (31) is machine-compared in final state.

Second read (Task 259), whole listing 0x534600-0x534769 against the
source again: same, no src change.  Three case defects closed:
- the 15 by-value ANYONE dwords were masked out of the base ctor call
  (arg_masks 0): CAIObjectType::ANYONE is now planted with the game's
  bytes on both sides and the copy into the temp is a stand-in AT THE
  CALL SITE of the first Set (exe: the inlined copy ctor; ours: the
  out-of-line copy ctor), so all 21 dwords compare (mutation check: the
  stand-in off on ours reads 15 zero dwords against the planted ones).
- field_182's INVALID_INDEX store was never compared: the string lane's
  default reaches (16 bytes behind the exe entry, 24 behind a std::string
  one) swallowed it; the entry now carries 4-byte spans.
- every set started from a zeroed `this`, where a skipped `= FALSE` or
  `= 0` is invisible: the garbage sets fill the block first and take the
  initial snapshot again.
Not tested here: the real CString::operator=(const char*) for
m_sVisualEffect (a stand-in stores the literal pointer on both sides),
CAIObjectType::Set and the default ctor (stand-ins), the base ctor body
(its own case c533cb0).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileMAGMISS::CProjectileMAGMISS',
    'short': 'CProjectileMAGMISS::ctor',
    'exe': 0x534600,
    'ours': 'CProjectileMAGMISS::CProjectileMAGMISS',
    'convention': 'thiscall',
    'this_class': 'CProjectileFollowUp',
    'this_size': 0x400,
    'members': ('field_1CA', 'field_1CE', 'field_1BE', 'field_1C2',
                'field_1C6', 'field_1D2', 'field_1D4', 'field_1D8',
                'm_fireSoundRef', 'm_callBackProjectile', 'm_sVisualEffect',
                'field_182', 'm_targetType', 'm_checkLOS'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: m_sVisualEffect is a 4-byte CString on both sides (exe
    # +0x17E, ours the same since the task-107 relayout; build() pins the
    # PDB offset).  The spans name exactly that pointer cell: the default
    # reaches (16 bytes behind the exe entry, 24 behind a std::string one)
    # also swallowed field_182 (+0x182), so its INVALID_INDEX store was
    # never compared before the second read.
    'strings': [{'orig': 0x17E, 'ours': 0x17E, 'ours_shape': 'tstring',
                 'orig_span': (0x17E, 0x182),
                 'ours_span': (0x17E, 0x182)}],
    'extra': {
        'base_orig': 0x533CB0,
        'base_ours': ('map', '??0CProjectileFollowUp@@QAE@GVCResRef@@FFHVC'
                             'AIObjectType@@@Z'),
        'set_orig': 0x40B6E0,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'copy_ours': ('map', '??0CAIObjectType@@QAE@ABV0@@Z'),
        'ctor11_orig': 0x40AE80,
        'ctor11_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'cstr_assign_orig': 0x7FCD57,
        'cstr_assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'anyone_orig': 0x8C7748,
        'anyone_ours': ('map', '?ANYONE@CAIObjectType@@2V1@B'),
        'cdt_orig': 0x7FCC1A,
        'cdt_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'ptr',
}

PROBE_OFF = 0x380

# CAIObjectType::ANYONE as the game has it after its static initializer
# CAIObjectType(0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0): every field 0 but the
# instance (-1 at +0x0A); the CString pointer (+0) is a run-time address and
# stays 0 here (no callee of this case dereferences it: Set and the base ctor
# are stand-ins).
ANYONE_BYTES = bytearray(0x3C)
ANYONE_BYTES[0x0A:0x0E] = b'\xff\xff\xff\xff'


def _call_sites(m, entry, target, retimm):
    """E8 call instructions in the function at `entry` targeting `target`
    (following one incremental-link E9 thunk), stopping at the `ret imm16`."""
    code = bytes(m.uc.mem_read(entry, 0x400))
    sites = []
    for i in range(len(code) - 5):
        if code[i] == 0xC2 and code[i + 1:i + 3] == retimm:
            break
        if code[i] != 0xE8:
            continue
        a = entry + i
        t = (a + 5 + struct.unpack_from('<i', code, i + 1)[0]) & 0xFFFFFFFF
        try:
            if bytes(m.uc.mem_read(t, 1)) == b'\xe9':
                t = (t + 5 + struct.unpack('<i', m.uc.mem_read(t + 1, 4))[0]) \
                    & 0xFFFFFFFF
        except Exception:
            continue
        if t == target:
            sites.append(a)
    return sites


def build(side, inp, pe, addrs, ctx):
    from unicorn import UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_ESP
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    count = blk_alloc(4)
    unused = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('count', count, 4, 'val'), ('unused', unused, 4, 'val')])
    m.set_arg('count', 0, struct.pack('<I', inp['count'] & 0xFFFFFFFF))
    m.set_arg('unused', 0, struct.pack('<I', inp['unused'] & 0xFFFFFFFF))

    off = ctx['off'][side]
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        CASE['strings'][0]['ours'] = layout.our_offsets(
            pdb, CASE['this_class'])['m_sVisualEffect'][0]
        # the ours_span above is written for exactly this offset
        assert CASE['strings'][0]['ours'] == 0x17E, CASE['strings'][0]

    off0 = ctx['off'][side]
    if inp.get('garbage'):
        # fresh `new` memory: nothing zero, so a store of 0 is a visible
        # write too (into a zeroed block a skipped `= FALSE` cannot be seen)
        m.uc.mem_write(this, bytes([inp['garbage']]) * size)
        # The compare model replays the write log onto the initial snapshot
        # (Machine.__init__ takes it while the block is still zero), so the
        # snapshot is taken again after the fill: now a skipped `= FALSE`
        # leaves the garbage visible (mutation check: dropping ours' store
        # to field_1BE from the log reads 0xa5a5a5a5 against 0 -> DIFF).

    # the by-value ANYONE copy the base ctor receives (15 dwords, built in
    # the argument area by the inlined copy ctor): its source is planted
    # with the game's bytes and the copy itself is a stand-in AT THE CALL
    # SITE of the first Set (exe: sites[0]; ours: the out-of-line copy
    # ctor) -- a 0x3C-byte copy, the real Set being row 0x40B6E0.  So the
    # 15 dwords are compared as they are, not masked.
    m.uc.mem_write(addrs['anyone_' + side], bytes(ANYONE_BYTES))

    # base CProjectileFollowUp ctor: 21 stack dwords, all compared
    m.add_stub({'name': 'CProjectileFollowUp::CProjectileFollowUp',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 21, 'pop': 0x54,
                'ret': 'ecx'})
    # ANYONE build + m_targetType.Set share one stream name on both sides
    set_spec = {'name': 'CAIObjectType::Set', 'kind': 'code',
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'action': 'assign_ecx', 'arg_masks': [0, 0], 'rets': [0]}
    m.add_stub(dict(set_spec, addr=addrs['set_' + side]))
    if side == 'ours':
        m.add_stub(dict(set_spec, addr=addrs['copy_' + side]))
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['ctor11_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                'arg_masks': [0]})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    from unicorn.x86_const import UC_X86_REG_ECX
    copy_target = addrs['copy_' + side] if side == 'ours' else \
        addrs['set_' + side]
    copy_sites = _call_sites(m, addrs[side], copy_target, b'\x08\x00')
    assert copy_sites, 'no ANYONE copy call site found'
    if side == 'orig':
        assert len(copy_sites) == 2, [hex(a) for a in copy_sites]
    else:
        assert len(copy_sites) == 1, [hex(a) for a in copy_sites]

    def copy_anyone(uc, addr, sz, _ud):
        esp = uc.reg_read(UC_X86_REG_ESP)
        src = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        dst = uc.reg_read(UC_X86_REG_ECX)
        uc.mem_write(dst, bytes(uc.mem_read(src, 0x3C)))
    m.uc.hook_add(UC_HOOK_CODE, copy_anyone, begin=copy_sites[0],
                  end=copy_sites[0])

    # EA_NOTGOOD probe at the m_targetType.Set call site: exe has two Set
    # sites (ANYONE temp then targetType) -> pick the last; ours the one.
    sites = _call_sites(m, addrs[side], addrs['set_' + side], b'\x08\x00')
    assert sites, 'no Set call site found'
    if side == 'orig':
        assert len(sites) == 2, [hex(a) for a in sites]
    site = sites[-1]

    def probe(uc, addr, sz, _ud):
        esp = uc.reg_read(UC_X86_REG_ESP)
        temp = struct.unpack('<I', uc.mem_read(esp, 4))[0]
        byte = bytes(uc.mem_read(temp + 4, 1))[0]
        m._rec_write(this + PROBE_OFF, 1, byte)
    m.uc.hook_add(UC_HOOK_CODE, probe, begin=site, end=site)
    return m


SETS = {
    's01-count1': dict(count=1, unused=12),
    's02-count5': dict(count=5, unused=12),
    's03-count11': dict(count=11, unused=0),
    's04-count0': dict(count=0, unused=0x12),
    's05-count-neg': dict(count=0xFFFF, unused=0xFFFF),
    's06-count-min': dict(count=0x8000, unused=0x8000),
    # ---- second read (Task 259): fresh `new` memory, nothing zero
    's07-garbage-a5': dict(count=1, unused=12, garbage=0xA5),
    's08-garbage-ff': dict(count=3, unused=0xFFFF, garbage=0xFF),
    's09-garbage-count-min': dict(count=0x8000, unused=0x8000, garbage=0x5A),
}
