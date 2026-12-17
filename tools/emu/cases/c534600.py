"""0x534600 CProjectileMAGMISS::CProjectileMAGMISS(this, SHORT count,
USHORT unused) -- Magic Missile barrage ctor (vtable 0x84E838; evidence
docs/evidence/534600.md; ctor family fixture c5319a0/c52cce0).

Exe (0x534600..0x534769, ret 8): builds the ANYONE CAIObjectType temp
(inline default stamp + Set 0x40B6E0 with &ANYONE); calls the
CProjectileFollowUp base ctor 0x533CB0 with (0x16, CResRef("MAGMISS"),
count, 300, TRUE, ANYONE) -- stubbed both sides (nargs 21 / pop 0x54,
the resref + scalars compared, the 15 type dwords masked: the
CAIObjectType source value is an own-image static pointer and the
ANYONE temp is built by a stub); mirrors the missile fields (+0x1CA=10,
+0x1CE=7, +0x1BE=0, +0x1C2=0, +0x1C6=1, WORD +0x1D2=0x80, +0x1D4=0,
WORD +0x1D8=1), CResRef op=("") on m_fireSoundRef (real both sides),
INVALID_INDEX stores to m_callBackProjectile/field_182, CString
operator=("") on m_sVisualEffect (assign_ecx, inline_ok), the
CAIObjectType 11-arg default ctor 0x40AE80 into a local temp, its
m_nEnemyAlly = EA_NOTGOOD (byte 0x1F) store, m_targetType.Set(temp)
0x40B6E0, m_checkLOS = TRUE (+0x2F4), and the temp's CString
destructor (0x7FCC1A).

Unified call stream: exe's two 0x40B6E0 Set calls (ANYONE temp then
m_targetType.Set) share one stub name; ours' CAIObjectType copy-ctor
(??0CAIObjectType@@QAE@ABV0@@Z, for the by-value ANYONE argument) and
its Set call use the same stub name/spec, so the sequences line up.
The EA_NOTGOOD byte store is a stack-local write the call record cannot
see; a call-site probe at the second Set (the m_targetType.Set call)
reads temp+4 and records it into this+PROBE_OFF through _rec_write, so
the byte (31) is machine-compared in final state.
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
    'strings': [{'orig': 0x17E, 'ours': 0x194}],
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
        'cdt_orig': 0x7FCC1A,
        'cdt_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'ptr',
}

PROBE_OFF = 0x380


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

    # base CProjectileFollowUp ctor: 21 stack dwords (type bytes masked 0)
    m.add_stub({'name': 'CProjectileFollowUp::CProjectileFollowUp',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 21, 'pop': 0x54,
                'ret': 'ecx',
                'arg_masks': [None] * 7 + [0] * 15})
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
}
