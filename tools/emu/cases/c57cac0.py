"""0x57CAC0 CProjectile850F9C::CProjectile850F9C(sAnimation, sSound, nLoops,
nDelay, visualEffect) -- the 850F9C projectile ctor. exe 0x57CAC0 (thiscall,
ret 0x14) vs ours ??0CProjectile850F9C@@QAE@ABVCString@@0EEABVIcewindCVisualEffect@@@Z
(src/CProjectile850F9C.cpp ctor; clone of the c535f20 84E9C0-ctor fixture).

Shape: exe INLINES the whole CProjectile base-init into the entry body
(CGameObject ctor 0x4c7b30 + CSound ctor 0x7a8bb0 + 3x CResRef default
0x78a960 all run REAL); ours calls its real ??0CProjectile (0x6b6990) which
does the same member init -- CSound's ctor lives inside ours' base ctor body,
unstubbed both sides. fill=False (fresh zeroed object) in every set so both
sides' pRes==0 guards skip the CancelRequest / loaded-res blocks
symmetrically (a fresh projectile genuinely has no res loaded).

CResRef CString ctor/operator= : exe INLINES these (8-byte zero +
memcpy-min(len,8) + uppercase, part of the inlined base-init); ours' real
bodies wild-jump through the static-CRT memcpy (call 0xbc94f5 at 0x6f0d87)
-- unmapped in the emu image -- so both are OURS-SIDE store_this stubs
(two 4-byte stores entries, ret 'ecx').  Ours has TWO DISTINCT temps here
(unlike 84E9C0's single reused [ebp-0x20]): temp1 [ebp-0x18] from the
UNCONDITIONAL anim fire (0x6d2ffc) and temp2 [ebp-0x20] from the
UNCONDITIONAL snd fire (0x6d3096).  The one-spec-per-address stub stores
the snd-derived name into BOTH temps; every VALUE read of temp1 is either
masked (CVidCell::SetResRef arg0, inline_ok) or overwritten by the callee
(miss-path oper=(char*)'s sret slot [ebp-0x18] and the found-path src --
both real bodies, see s02/s03), so the snd-derived store is correct for
every live fire; temp2's reads are exactly the snd reads (oper!= gate +
sret slot).  0x4428a0/0x442990 note: machine.py pops 4+pop per stub, and
row 1 proved a nargs-3/pop-12 spec on these helpers is ESP-safe in the
ebp-framed caller for this exact shape.

Stub pairs:
  STRICT (receiver offsets match: CVidCell +0x192, CVidBitmap +0x26c,
  IcewindCVisualEffect +0x32e-exe/+0x330-ours, CSound +0xee):
    CVidCell ctor 0x7acd70 / ??0CVidCell; CVidBitmap ctor 0x7b2a40 /
    ??0CVidBitmap; IcewindCVisualEffect ctor 0x586a40 /
    ??0IcewindCVisualEffect@@QAE@XZ (NEW vs row 1 -- 850F9C carries the
    12-byte m_visualEffect member; stubbed so no nested sub-vptr lands in
    the state compare, then the 12-byte arg blob copy overwrites it);
    SequenceSet 0x7ae290 / ?SequenceSet@CVidCell (arg 0/2); FrameSet
    0x7adff0 / ?FrameSet@CVidCell; CSound::Stop 0x7aa910 / ?Stop@CSound;
    SetFireForget 0x7a8f60 / ?SetFireForget@CSound (arg 1);
    SetChannel 0x7aa4b0 / ?SetChannel@CSound (args 4, m_pArea==0);
    CVidCell::GetSequenceLength 0x7adae0 /
    ?GetSequenceLength@CVidCell@@QAEEGE@Z (NEW: returns BYTE in AL, args
    (BYTE,BYTE) = (2, FALSE) at ours 0x6d31c8 / exe 0x57cdd2 -- stub ret
    sets EAX so the consumed AL is deterministic; drives the
    m_nLoops > GetSequenceLength(2,FALSE) arm: ret 0 sends nLoops==0 sets
    to the else-arm (SequenceSet(2), m_nLoops=0) and nLoops==0xFF to the
    if-arm (SequenceSet(0), m_nLoops -= AL); s05 flips ret to 5 with
    nLoops=6 so the sub lands m_nLoops==1 -- the pair is
    state-distinguishing, not just reached);
    CDimm::GetResObject 0x786df0 / ?GetResObject@CDimm: receiver is
    chitin+0x542 via mov ecx,[0x8cf6d8]+lea (exe 0x57cd36) /
    mov ecx,[0xecc280]+lea (ours 0x6d3120) -- zero image gives receiver
    0x542 BOTH sides, compared unmasked; arg0 &T1 masked (per-side stack
    temp), g/h args COMPARED (4,1).  CRes::Request 0x77e610 /
    ?Request@CRes: receiver = the gro stub ret (same planted fake res
    both sides) -- s03's lever.
  INLINE_OK one-sided granularity: exe CResHelper<CResCell/BAM>::SetResRef
    0x4428a0/0x442990 vs ours' single CVidCell::SetResRef
    ?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z (no palette helper here --
    0x57CAC0 never calls 0x47a5c0, and ours folds the animation lookup
    into one SetResRef; both sides' helpers masked at arg0).

Field compare (field_mapped): exe field_326 +0x326 / field_32A +0x32A /
field_32B +0x32B / m_nLoops +0x32C / m_nDelay +0x32D / m_visualEffect
+0x32E..+0x339 vs ours +0x328 / word +0x32C (covers +0x32C+0x32D) /
+0x32E / +0x32F / +0x330..+0x33B -- the +2 tail drift absorbed by name;
m_pArea +0xea, sound resref +0xfa / m_pRes +0xf6 / flag +0xf2,
m_nLooping +0x136, m_fireSoundRef +0x152, m_bHasHeight +0x16A --
identical offsets.  vptr_norm=True (exe stamps base 0x84d7b8 then final
0x850f9c, ours stamps 0xc67760 once).

Flips proven with --verbose: s01 fresh-empty (all strict pairs, no sound
request); s02 named anim+sound, res-miss (gro ret 0: both sides store
m_pRes=0 + miss-path resref, 1/1 gro -- watch-point: ours' miss-path runs
real oper=(char*) from its own empty literal while exe's runs real
0x78ad40 from its snd-derived stack temp, both must land the same +0xfa
bytes); s03 res-found (gro ret = planted fake res: Request called 1/1,
[this+0xf6]=res [this+0xf2]=1, found-path oper=(const CResRef&) copies
the snd-derived temp into +0xfa on both sides); s04 extremes (nLoops=0xFF
-> if-arm, nDelay=0xFF, blob 0xFFFFFFFF x3); s05 gsl flip (nLoops=6,
ret 5 -> sub lands m_nLoops==1).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile850F9C::CProjectile850F9C',
    'short': 'Proj850F9C::ctor',
    'exe': 0x57CAC0,
    'ours': '??0CProjectile850F9C@@QAE@ABVCString@@0EEABVIcewindCVisualEffect@@@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectile850F9C',
    'this_size': 0x400,
    'members': ('m_pArea', 'm_sound', 'm_fireSoundRef', 'm_glow',
                'm_bHasHeight', 'field_326', 'field_32A', 'field_32B',
                'm_nLoops', 'm_nDelay', 'm_visualEffect'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'vcell_orig': 0x7ACD70,
        'vcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'vbmp_orig': 0x7B2A40,
        'vbmp_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        'ivce_orig': 0x586A40,
        'ivce_ours': ('map', '??0IcewindCVisualEffect@@QAE@XZ'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frmset_orig': 0x7ADFF0,
        'frmset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'gsl_orig': 0x7ADAE0,
        'gsl_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'sff_orig': 0x7A8F60,
        'sff_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'setch_orig': 0x7AA4B0,
        'setch_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'gro_orig': 0x786DF0,
        'gro_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'request_orig': 0x77E610,
        'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'animhelp_orig': 0x4428A0,
        'bahhelp_orig': 0x442990,
        'vsetres_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'aioctor_orig': 0x40AE80,
        'aioctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'aioset_orig': 0x40B6E0,
        'aioset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'crref_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'crrefope_ours': ('map', '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x400)
    fake_res = blk_alloc(0x40)          # GetResObject s03 ret; never deref'd
    # MSVC CString = {m_pchData}; blob header [ptr-8]=nAllocLength,
    # [ptr-4]=nDataLength -- both sides inline GetLength as *(ptr-8)
    cs_ani = blk_alloc(4)
    cs_snd = blk_alloc(4)
    blob = blk_alloc(12)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x400,
                [('sAnim', cs_ani, 4, 'ref'), ('sSnd', cs_snd, 4, 'ref'),
                 ('nLoops', blk_alloc(4), 4, 'val'),
                 ('nDelay', blk_alloc(4), 4, 'val'),
                 ('blob', blob, 4, 'ref')])
    for cell, s in ((cs_ani, inp['anim']), (cs_snd, inp['snd'])):
        b = blk_alloc(8 + len(s) + 1)
        m.uc.mem_write(b, struct.pack('<II', len(s), len(s))
                       + s.encode('ascii') + b'\x00')
        m.uc.mem_write(cell, struct.pack('<I', b + 8))
    m.set_arg('nLoops', 0, struct.pack('<I', inp['nloops']))
    m.set_arg('nDelay', 0, struct.pack('<I', inp['ndelay']))
    m.uc.mem_write(blob, struct.pack('<III', *inp['blob']))

    # ---- strict pairs (levers) -- nargs = TRUE stack-arg count (machine.py
    # reads nargs words from [esp+4+4i] and prepends ECX: a receiver-inclusive
    # count over-reads one word of caller-frame garbage that differs per side)
    m.add_stub({'name': 'CVidCell::ctor', 'kind': 'code',
                'addr': addrs['vcell_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CVidBitmap::ctor', 'kind': 'code',
                'addr': addrs['vbmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    # receiver sits in the +2-drift tail (exe +0x32e / ours +0x330) --
    # raw[0] IS the receiver, mask it (the vcell/vbmp receivers above are
    # offset-identical both sides and stay compared)
    m.add_stub({'name': 'IcewindCVisualEffect::ctor', 'kind': 'code',
                'addr': addrs['ivce_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0]})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frmset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetSequenceLength', 'kind': 'code',
                'addr': addrs['gsl_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': inp['gsl']}})
    m.add_stub({'name': 'CSound::Stop', 'kind': 'code',
                'addr': addrs['stop_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetFireForget', 'kind': 'code',
                'addr': addrs['sff_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CSound::SetChannel', 'kind': 'code',
                'addr': addrs['setch_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    # receiver 0x542 both sides (zero g_chitin + lea), arg0 &T1 masked
    # (raw[0] is the receiver -- masks index the [receiver]+stack list)
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': addrs['gro_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0, None],
                'default': {'ret': fake_res if inp['resfound'] else 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['request_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    # ---- CGameObject ctor subobject (this+0x20): exe runs the default
    # CAIObjectType ctor + Set; both real bodies walk zeroed chitin globals
    # (vtable call into .rdata garbage at icount 123) -- stub both sides.
    # Shapes MATCH: thiscall, 11 stack args (EEEEEEEE H E H), callee pops.
    # Set pair: arg0 is a per-image global constant, masked; the
    # [0x851878]/[0xc58b00] constants feeding this+0x5c/this+0x66 are
    # 0xFFFFFFFF in BOTH images (checked, row 1), so those stores agree by
    # value and run real.
    m.add_stub({'name': 'CAIObjectType::ctor', 'kind': 'code',
                'addr': addrs['aioctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['aioset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    if side == 'ours':
        # Real CResRef-from-CString bodies (ctor 0x6f0c70, operator=
        # 0x6f0d60) wild-jump through ours' static-CRT memcpy (call
        # 0xbc94f5 at 0x6f0d87) -- unmapped in emu.  store_this writes the
        # 8-byte uppercase zero-padded name through ECX (two dword stores,
        # max 4 bytes per entry), 'ret':'ecx' hands the receiver back
        # (caller pushes EAX as the next call's arg).  One spec per
        # address stores the snd-derived name into BOTH fires' temps
        # (temp1 anim [ebp-0x18] / temp2 snd [ebp-0x20]): temp1's VALUE
        # reads are all masked or sret-overwritten (see header), temp2's
        # reads are exactly the snd reads.
        _nm = (inp['snd'] or '').upper().encode()[:8]
        _nm = _nm + b'\0' * (8 - len(_nm))
        _w1 = int.from_bytes(_nm[0:4], 'little')
        _w2 = int.from_bytes(_nm[4:8], 'little')
        m.add_stub({'name': 'CResRef::ctor(CString)', 'kind': 'code',
                    'addr': addrs['crref_ours'], 'conv': 'thiscall',
                    'action': 'store_this', 'stores': [(0, 4, _w1), (4, 4, _w2)],
                    'nargs': 1, 'pop': 4, 'ret': 'ecx', 'inline_ok': True})
        m.add_stub({'name': 'CResRef::operator=(CString)', 'kind': 'code',
                    'addr': addrs['crrefope_ours'], 'conv': 'thiscall',
                    'action': 'store_this', 'stores': [(0, 4, _w1), (4, 4, _w2)],
                    'nargs': 1, 'pop': 4, 'ret': 'ecx', 'inline_ok': True})
        # ours folds the animation res lookup into one CVidCell::SetResRef
        m.add_stub({'name': 'CVidCell::SetResRef', 'kind': 'code',
                    'addr': addrs['vsetres_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    'arg_masks': [None, 0, None, None], 'inline_ok': True})
    else:
        # exe's per-subobject CResHelper::SetResRef calls (no palette
        # helper in 0x57CAC0 -- it never calls 0x47a5c0)
        for nm, key in (('CResCell::SetResRef', 'animhelp_orig'),
                        ('CResBAH::SetResRef', 'bahhelp_orig')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                        'arg_masks': [None, 0, None], 'inline_ok': True})
    return m


_Z = dict(fill=False, anim='', snd='', nloops=0, ndelay=0,
          blob=(0x11111111, 0x22222222, 0x33333333), resfound=False, gsl=0)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. fresh object, empty strings: sound block skipped both sides
    #    (oper!= equal on zeroed +0xfa vs zero temp), nLoops=0 -> else-arm
    #    (SequenceSet(2), m_nLoops=0); base inits + strict pairs + tail
    #    stores
    's01-fresh-empty': _s(),
    # 2. named animation + sound, res miss (gro ret 0): sound request block
    #    runs both sides, m_pRes=0 + miss-path resref stored -- ours' real
    #    oper=(char*) from its empty literal vs exe's real 0x78ad40 from
    #    its snd-derived stack temp must agree at +0xfa
    's02-named-res-miss': _s(anim='AX0001', snd='SND01', ndelay=0x50),
    # 3. res found: gro ret = planted fake res -> CRes::Request called 1/1,
    #    [this+0xf6]=res / [this+0xf2]=1, found-path oper=(const CResRef&)
    #    copies the snd-derived temp into +0xfa on both sides
    's03-res-found': _s(anim='AX0001', snd='SND01', resfound=True),
    # 4. tail extremes: nLoops=0xFF -> if-arm (SequenceSet(0), m_nLoops
    #    -= 0), nDelay=0xFF, 12-byte visualEffect blob 0xFFFFFFFF x3
    's04-extremes': _s(anim='Z', snd='A', nloops=0xFF, ndelay=0xFF,
                       blob=(0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF)),
    # 5. GetSequenceLength flip: ret 5 with nLoops=6 -> if-arm with
    #    m_nLoops -= 5 == 1 (ret 0 would leave 6) -- the gsl pair is
    #    state-distinguishing
    's05-gsl-flip': _s(anim='Z', snd='A', nloops=6, gsl=5, ndelay=1),
}
