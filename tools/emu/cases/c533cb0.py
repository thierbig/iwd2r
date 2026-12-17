"""0x533CB0 CProjectileFollowUp::CProjectileFollowUp(this, childType,
CResRef resRef, SHORT remaining, SHORT interval, BOOL keepSource,
CAIObjectType type) -- the follow-up projectile base ctor (vtable
0x84E7B0; evidence docs/evidence/533CB0.md; ctor family fixture
c5319a0/c52cce0).

Exe (0x533CB0..0x533DDB, ret 0x54): SEH frame; pushes the two resref
dwords to the base CProjectileBAM ctor 0x52AD60 (stubbed both sides,
NOT inline_ok -- the two forwarded resref dwords are compared);
eleven default pushes to the CAIObjectType default ctor 0x40AE80 on
m_targetType (this+0x2B2; ECX masked -- the member offset drifts);
installs vtable 0x84E7B0 (normalized by vptr_norm); zeroes
m_launchHeight/m_launchKind/m_checkLOS/m_delay; SequenceSet(0) on
m_animation (this+0x192, seeded sentinel vidcell); stores the five
scalar args (m_childType/m_remainingShots/m_interval/m_keepSource/
m_ready); m_targetType.Set(type) 0x40B6E0 (assign_ecx primitive,
ECX masked, source &type on the caller stack); DecodeProjectile(
m_childType + 1, NULL, 0) 0x51EAF0 (cdecl, stub returns a fixed fake
projectile pointer); INVALID_INDEX stores to m_callBackProjectile
(+0x7A) and field_182 (+0x182); CString::operator= on m_sVisualEffect
(assign_ecx, deref=False, inline_ok); the by-value type argument's
destructor at exit (exe calls CString::~CString 0x7FCC1A on the stack
slot; ours' real ~CAIObjectType tail reaches the same stubbed CString
dtor).

Ours: src/CProjectileBAM.cpp CProjectileFollowUp ctor.  CAIObjectType
is #pragma pack(push,2) in src/CAIObjectType.h so the by-value 0x3C
argument matches the exe's 21-dword stack frame.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectileFollowUp::CProjectileFollowUp',
    'short': 'CProjectileFollowUp::ctor',
    'exe': 0x533CB0,
    'ours': 'CProjectileFollowUp::CProjectileFollowUp',
    'convention': 'thiscall',
    'this_class': 'CProjectileFollowUp',
    'this_size': 0x380,
    'members': ('m_animation', 'm_launchHeight', 'm_launchKind',
                'm_checkLOS', 'm_delay', 'm_childType', 'm_remainingShots',
                'm_interval', 'm_keepSource', 'm_ready', 'm_targetType',
                'm_nextProjectile', 'm_callBackProjectile',
                'm_sVisualEffect', 'field_182'),
    'field_mapped': True,
    'vptr_norm': True,
    # string lane: exe VC6 CString m_sVisualEffect (+0x17E) vs ours compat
    # CString; ours offset resolved live from the build PDB in build()
    'strings': [{'orig': 0x17E, 'ours': 0x194}],
    'extra': {
        'base_orig': 0x52AD60,
        'base_ours': ('map', '??0CProjectileBAM@@QAE@VCResRef@@@Z'),
        'objctor_orig': 0x40AE80,
        'objctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'set_orig': 0x40B6E0,
        'set_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'dec_orig': 0x51EAF0,
        'dec_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAV'
                            'CGameAIBase@@E@Z'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'cstr_assign_orig': 0x7FCD57,
        'cstr_assign_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'cdt_orig': 0x7FCC1A,
        'cdt_ours': ('map', '??1CString@@QAE@XZ'),
    },
    'returns': 'ptr',
}

# 21 dword stack slots: childType, resref(2), remaining, interval,
# keepSource, type(15 * 4 bytes = 0x3C).
_ARG_NAMES = ['childType', 'ref0', 'ref1', 'remaining', 'interval',
              'keepSource'] + ['type%d' % i for i in range(15)]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nextp = blk_alloc(4)
    blocks = {n: blk_alloc(4) for n in _ARG_NAMES}
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(n, blocks[n], 4, 'val') for n in _ARG_NAMES])
    m.set_arg('childType', 0, struct.pack('<I', inp['childType'] & 0xFFFF))
    rb = inp['ref'].encode().ljust(8, b'\x00')[:8]
    m.set_arg('ref0', 0, rb[:4])
    m.set_arg('ref1', 0, rb[4:8])
    m.set_arg('remaining', 0, struct.pack('<I', inp['remaining'] & 0xFFFF))
    m.set_arg('interval', 0, struct.pack('<I', inp['interval'] & 0xFFFF))
    m.set_arg('keepSource', 0, struct.pack('<I', inp['keepSource'] & 0xFFFFFFFF))
    for i in range(15):
        v = inp.get('type0', 0) if i == 0 else (0x11110000 + i)
        m.set_arg('type%d' % i, 0, struct.pack('<I', v & 0xFFFFFFFF))

    off = ctx['off'][side]
    m.set_this(off['m_animation'],
               struct.pack('<I', ctx['sent']['vidcell']))
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        CASE['strings'][0]['ours'] = layout.our_offsets(
            pdb, CASE['this_class'])['m_sVisualEffect'][0]

    m.add_stub({'name': 'CProjectileBAM::CProjectileBAM', 'kind': 'code',
                'addr': addrs['base_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'CAIObjectType::CAIObjectType', 'kind': 'code',
                'addr': addrs['objctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0},
                'arg_masks': [0]})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 1}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['set_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'arg_masks': [0, None], 'rets': [0]})
    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [0xFFFF, None, 0xFF],
                'default': {'ret': nextp}})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['cstr_assign_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cdt_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # canonical MAGMISS-style follow-up arguments
    's01-basic': dict(childType=0x16, ref='MAGMISS', remaining=5,
                      interval=300, keepSource=1, type0=0),
    # zeroes / false keepSource, zero childType -> DecodeProjectile(1)
    's02-zeroes': dict(childType=0, ref='', remaining=0, interval=0,
                       keepSource=0, type0=0),
    # signed/edge shorts, WORD wrap on childType+1 (0xFFFF -> 0)
    's03-wrap-edges': dict(childType=0xFFFF, ref='ABCDEFGH',
                           remaining=0x8000, interval=0xFFFF,
                           keepSource=0xFFFFFFFF, type0=0xDEADBEEF),
    # negative shorts and distinct type payload
    's04-neg-shorts': dict(childType=0x0100, ref='TESTRES',
                           remaining=-1 & 0xFFFF, interval=-32768 & 0xFFFF,
                           keepSource=0x80000000, type0=0x12345678),
    # high childType near 0x7FFF (no wrap), interval 1
    's05-high-child': dict(childType=0x7FFF, ref='ZZZZZZZZ', remaining=1,
                           interval=1, keepSource=2, type0=0xFFFFFFFF),
}
