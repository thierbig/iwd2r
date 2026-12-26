# Emulator case: CProjectileReboundingBolt::CProjectileReboundingBolt (exe
# 0x57D390) -- the rebounding-bolt projectile ctor (CProjectileReboundingBolt,
# sizeof 0x2EC, vtable 0x85101C).
#
# Shape (docs/evidence/57D390.md): zero-arg thiscall ctor; calls the
# CProjectileSingleTarget base (0x578110, CResRef temp "LightnT"), constructs
# the embedded IcewindCProjectileTargetMap at this+0x2B6 (ctor 0x55ACC0),
# m_nBounces(+0x2B2) = -1, m_animation(+0x192)->SequenceSet(0) (0x7AE290),
# field_E6 |= 0x8, clears field_1BE/field_1C2/field_1D4, WORD field_1D8 = 0x10,
# CResRef::operator= "TRA_09b" onto m_fireSoundRef(+0x152), doubles the
# base-stamped speed (shl WORD [esi+0x70], 1), m_nDuration(+0x2AE) = 60,
# reads ds:0x851878 (INVALID_INDEX = 0xffffffff) into m_callBackProjectile
# (+0x7A) and field_182(+0x182), assigns m_sVisualEffect(+0x17E) = "",
# and arms the strike tracker through the embedded map: owner = this,
# strike interval 33, service period 2, range 50; finally sub_586A90(1) on
# the embedded IcewindCVisualEffect at +0x2A2.
#
# Stub policy:
#   - base ctor stubbed BOTH sides (ret ecx) -- the exe passes a "LightnT"
#     CResRef temp by value; its inner stores are the callee's, not ours.
#   - IcewindCProjectileTargetMap ctor stubbed BOTH sides (NOT inline_ok,
#     arg_masks [0]) -- a real callee on both sides, so the stdlib map
#     representation hides inside the stub and the ctor's own tracker-arming
#     stores (through the nested offsets) stay in the compared lane
#     (c5806c0 pattern).  Unlike c57aeb0 there is no inlined std::set
#     copy-construct in the body, so no G9-STL residue.
#   - CVidCell::SequenceSet stubbed BOTH sides, strict (no inline_ok) --
#     the call is part of the observable (c57aeb0 FrameSet precedent).
#   - CString::operator=(const char*) stubbed both sides (assign_ecx,
#     inline_ok) with the orig-only lstrlenA IAT stub (c57aeb0 precedent);
#     the narrow string lane compares the member CONTENT (live ours offset,
#     see _live_ours_strings -- never pinned).
#   - CResRef temp ctor 0x78A9D0 and operator= 0x78AD40 run REAL on the exe
#     side (pure 8-byte copy, c57aeb0 policy: do not stub); ours folds both
#     inline.  m_fireSoundRef is preseeded with distinctive bytes so the
#     write compares either way.
#   - sub_586A90 runs REAL on both sides (0xC-byte POD 3-store method;
#     c574140 policy -- stubbing it would hide the observable).
#
# ours' m_sVisualEffect offset is resolved LIVE from the build PDB via
# layout.our_offsets (run prompt: no ours-side offset literals), and the
# this block is sized max(exe 0x2EC, ctx['our_end']) (c509730 pattern).

import struct

CASE = {
    'name': 'CProjectileReboundingBolt::CProjectileReboundingBolt',
    'short': 'ReboundingBolt::ctor',
    'exe': 0x57D390,
    'ours': ('map', '??0CProjectileReboundingBolt@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileReboundingBolt',
    'this_size': 0x2EC,
    'members': ('m_speed', 'm_fireSoundRef', 'm_sVisualEffect',
                'm_callBackProjectile', 'field_182', 'field_E6',
                'm_animation', 'field_1BE', 'field_1C2', 'field_1D4',
                'field_1D8', 'm_nDuration', 'm_nBounces', 'm_targetMap',
                'm_visualEffect'),
    'field_mapped': True,
    'vptr_norm': True,
    # ours offset/span are PLACEHOLDERS (never used as offsets): run_case
    # validates before the first build() call, and build() patches them live
    # from the build PDB via layout.our_offsets (machine.py's sanctioned
    # build()-patches-live pattern).
    'strings': [{'orig': 0x17E, 'ours': 0,
                 'orig_span': (0x17E, 0x182), 'ours_span': (0, 4)}],
    'extra': {
        'base_orig': 0x578110,
        'base_ours': ('map', '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        'mapctor_orig': 0x55ACC0,
        'mapctor_ours': ('map', '??0IcewindCProjectileTargetMap@@QAE@XZ'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'opass_orig': 0x7FCD57,
        'opass_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'ls_orig': 0x84713C,
    },
    'returns': 'ptr',
}

_LIVE_STRINGS = False


def _live_ours_strings(ctx):
    """Fill ours' m_sVisualEffect offset/span from the build PDB (live)."""
    global _LIVE_STRINGS
    if not _LIVE_STRINGS:
        import layout
        o = layout.our_offsets(ctx['pdb'], 'CProjectile')['m_sVisualEffect'][0]
        CASE['strings'][0]['ours'] = o
        CASE['strings'][0]['ours_span'] = (o, o + 4)
        _LIVE_STRINGS = True


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    _live_ours_strings(ctx)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vidcell = blk_alloc(0x40)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]

    def O(n):
        return off[n]

    m.set_this(O('m_animation'), p('<I', vidcell))
    # the exe base ctor stamps m_speed = 20 before the body doubles it
    # (shl WORD [esi+0x70], 1) -- the base is stubbed, so preseed the stamp
    m.set_this(O('m_speed'), p('<H', inp['speed0']))
    m.set_this(O('m_fireSoundRef'), p('<8B', *([inp['res0']] * 8)))

    m.add_stub({'name': 'CProjectileSingleTarget::CProjectileSingleTarget',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8, 'ret': 'ecx'})
    m.add_stub({'name': 'IcewindCProjectileTargetMap::'
                'IcewindCProjectileTargetMap',
                'kind': 'code', 'addr': addrs['mapctor_' + side],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'default': {'ret': 0},
                'arg_masks': [0]})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CString::operator=(const char*)', 'kind': 'code',
                'addr': addrs['opass_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'assign_ecx',
                'deref': False, 'inline_ok': True})
    if side == 'orig':
        m.add_stub({'name': 'lstrlenA', 'kind': 'iat',
                    'addr': addrs['ls_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    'set1-speed-20': dict(speed0=0x14, res0=0xEE),
    'set2-speed-max': dict(speed0=0x7FFF, res0=0x11),
    'set3-speed-zero': dict(speed0=0, res0=0xA5),
}
