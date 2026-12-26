"""0x535F20 CProjectile84E9C0::CProjectile84E9C0(sAnimation, sSound, sPalette,
dwFlags, nTransValue) -- the 84E9C0 projectile ctor. exe 0x535F20 (thiscall,
ret 0x14) vs ours ??0CProjectile84E9C0@@QAE@ABVCString@@00IE@Z
(src/CProjectile84E9C0.cpp ctor).

Shape: exe INLINES the whole CProjectile base-init into the entry body
(CGameObject ctor 0x4c7b30 + FUN_005371a0 0x5371a0 + CSound ctor 0x7a8bb0 +
3x CResRef default 0x78a960 all run REAL -- scanned clean: no abs derefs /
indirect calls); ours calls its real ??0CProjectile (0x6b6990, also clean)
which does the same member init. fill=False (fresh zeroed object) in every
set so both sides' pRes==0 guards skip the CancelRequest / loaded-res blocks
symmetrically (a fresh projectile genuinely has no res loaded).

CResRef CString ctor/operator= : the exe INLINES these (its 8-byte
zero + memcpy-min(len,8) + uppercase sequence is part of the inlined
base-init), but ours' real bodies wild-jump through the static-CRT
memcpy (call 0xbc94f5 at 0x6f0d87) -- unmapped in the emu image -- so
both are OURS-SIDE store_this stubs: action store_this writes the
8-byte uppercase name as TWO 4-byte stores entries (max 4 bytes per
entry) into the receiver, ret 'ecx' resolved AFTER the action chain.
Receivers: the ctor fires on the REUSED temp [ebp-0x20] (sound block
crref fire#2) and the exe's earlier anim fire; operator='s receiver is
m_fireSoundRef (lea ecx,[ebx+0x152] at 0x6d28c8 -- EAX dead, mov
eax,ebx at 0x6d28d6). These planted bytes are the levers for the
UNCONDITIONAL sound block (0x6d27d7-0x6d2898): gate
operator!=(m_sound.resref@+0xfa, temp) needs a non-zero temp to reach
CDimm::GetResObject(chitin+0x542, temp, 4, 1) 1/1 and the final state
carries the name at +0xfa (miss path 'PBD' literal) / +0x152. The
sAnim crref fire#1 feeds the vcell SetResRef which is inline_ok-masked,
so snd-derived stores are correct for all live fires; the SECOND anim
crref fire (+0x314 anim-lookup block) sits behind the sPal gate at
0x6d26cd (cmp [eax-8],0 = sPal.GetLength(), [ebp-0x14] = arg3 via the
prologue mov eax,[ebp+0x10]; mov [ebp-0x14],eax) -- dead in every set
because sPalette stays ''. inline GetLength as *(ptr-8) (IDENTICAL
shape both sides), ours' @__security_check_cookie + SEH frame.

Stub pairs:
  STRICT (receiver offsets match: CVidCell +0x192, CVidBitmap +0x26c, CSound
  +0xee -- unmasked, these are the levers):
    CVidCell ctor 0x7acd70 / ??0CVidCell; CVidBitmap ctor 0x7b2a40 /
    ??0CVidBitmap (stubbed so no nested sub-vptr lands in the state compare);
    SequenceSet 0x7ae290 / ?SequenceSet@CVidCell (arg 0); FrameSet 0x7adff0 /
    ?FrameSet@CVidCell; CSound::Stop 0x7aa910 / ?Stop@CSound;
    SetFireForget 0x7a8f60 / ?SetFireForget@CSound (arg 1);
    SetChannel 0x7aa4b0 / ?SetChannel@CSound (args 14, m_pArea==0).
    CDimm::GetResObject 0x786df0 / ?GetResObject@CDimm: receiver is
    chitin+0x542 via mov ecx,[0x8cf6d8]+lea ecx,[ecx+0x542] (exe 0x5361ae)
    / mov ecx,[0xecc280]+lea ecx,[ecx+0x542] (ours 0x6d273f) -- zero image
    gives receiver 0x542 BOTH sides, no deref, compared unmasked; arg0 &T1
    masked (per-side stack temp), g/h args COMPARED (sound block = (4,1) --
    the palette-gro asymmetry below is why the palette string stays empty in
    every set). CRes::Request 0x77e610 / ?Request@CRes: receiver = the
    GetResObject stub ret (same planted fake res both sides) -- s03's lever.
  INLINE_OK one-sided granularity:
    exe CResHelper<CResCell/BAM/Bitmap>::SetResRef 0x4428a0/0x442990/0x47a5c0
    (3 helper calls) vs ours' single CVidCell::SetResRef
    ?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z covering animation+palette:
    ours' palette branch would add a 2nd ours-side GetResObject call the
    exe only makes inside the (stubbed) bitmap helper -- so every set keeps
    sPalette empty: the GetLength==0 gate (both sides inline *(ptr-8)) skips
    the whole block symmetrically and m_bPalette==0 is still field-compared.

Field compare (field_mapped): exe m_dwFlags +0x326 / m_nTransValue +0x32B /
m_bPalette +0x32A vs ours +0x328/+0x32D/+0x32C (+2 drift absorbed by name);
m_pArea +0xea, m_nLooping +0x136, m_fireSoundRef +0x152, sound resref
+0xfa / m_pRes +0xf6 / flag +0xf2, m_bHasHeight +0x16A, m_bDoubleSize
+0x322 -- identical offsets. vptr_norm=True (exe stamps base 0x84d7b8 then
final 0x84e9c0, ours stamps final 0xc675d0 once).

Flips proven with --verbose: s01 fresh-empty (7 strict pairs, no sound
request); s02 named anim+sound, res-miss (gro ret 0: both sides store
m_pRes=0 + empty-normalized resref, 1/1 gro); s03 res-found (gro ret =
planted fake res: Request called 1/1, [this+0xf6]=res [this+0xf2]=1 both
sides); s04 dwFlags=0xFFFFFFFF / nTransValue=0xFF tail extremes.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CProjectile84E9C0::CProjectile84E9C0',
    'short': 'Proj84E9C0::ctor',
    'exe': 0x535F20,
    'ours': '??0CProjectile84E9C0@@QAE@ABVCString@@00IE@Z',
    'convention': 'thiscall',
    'this_class': 'CProjectile84E9C0',
    'this_size': 0x400,
    'members': ('m_pArea', 'm_sound', 'm_fireSoundRef', 'm_animation',
                'm_palette', 'm_bHasHeight', 'm_bPalette', 'm_dwFlags',
                'm_nTransValue'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'vcell_orig': 0x7ACD70,
        'vcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'vbmp_orig': 0x7B2A40,
        'vbmp_ours': ('map', '??0CVidBitmap@@QAE@XZ'),
        'seqset_orig': 0x7AE290,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frmset_orig': 0x7ADFF0,
        'frmset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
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
        'palhelp_orig': 0x47A5C0,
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
    cs_pal = blk_alloc(4)
    dwf = blk_alloc(4)
    ntv = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x400,
                [('sAnim', cs_ani, 4, 'ref'), ('sSnd', cs_snd, 4, 'ref'),
                 ('sPal', cs_pal, 4, 'ref'), ('dwFlags', dwf, 4, 'val'),
                 ('nTrans', ntv, 4, 'val')])
    for cell, s in ((cs_ani, inp['anim']), (cs_snd, inp['snd']),
                    (cs_pal, inp['pal'])):
        b = blk_alloc(8 + len(s) + 1)
        m.uc.mem_write(b, struct.pack('<II', len(s), len(s))
                       + s.encode('ascii') + b'\x00')
        m.uc.mem_write(cell, struct.pack('<I', b + 8))
    m.set_arg('dwFlags', 0, struct.pack('<I', inp['dwflags']))
    m.set_arg('nTrans', 0, struct.pack('<I', inp['ntrans']))

    # ---- strict pairs (levers) -- nargs = TRUE stack-arg count (machine.py
    # reads nargs words from [esp+4+4i] and prepends ECX: a receiver-inclusive
    # count over-reads one word of caller-frame garbage that differs per side)
    m.add_stub({'name': 'CVidCell::ctor', 'kind': 'code',
                'addr': addrs['vcell_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CVidBitmap::ctor', 'kind': 'code',
                'addr': addrs['vbmp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CVidCell::SequenceSet', 'kind': 'code',
                'addr': addrs['seqset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frmset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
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
    # Shapes MATCH: thiscall, 11 stack args (EEEEEEEE H E H), callee pops
    # (exe ret 0x2c @0x40afb1; callers push 11 -- exe 0x4c7b4b-5b, ours
    # 0x5955aa-0x5955c7, both (0,0,-1,0x8*0)) -- strict comparable pair.
    # Set pair: arg0 is a per-image global constant (exe 0x8c76c8 / ours
    # its own), masked; the [0x851878]/[0xc58b00] constants feeding
    # this+0x5c/this+0x66 are 0xFFFFFFFF in BOTH images (checked), so those
    # stores agree by value and run real.
    m.add_stub({'name': 'CAIObjectType::ctor', 'kind': 'code',
                'addr': addrs['aioctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['aioset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    if side == 'ours':
        # The real CResRef-from-CString bodies (ctor 0x6f0c70, operator=
        # 0x6f0d60) both zero 8 receiver bytes, memcpy min(len,8), uppercase
        # in place -- and the memcpy is ours' static CRT (call 0xbc94f5 at
        # 0x6f0d87) which wild-jumps in emu (r6 EMU_DEBUG_CALLS trail: eip
        # 0xc3af05 unwind-funclet region).  Stub both, but the stub MUST
        # still write the 8-byte name or the driven control flow dies:
        # ours' sound block is gated on oper!=(m_sound.resref this+0xfa,
        # temp) -- a zero temp makes that equal and ours skips the
        # GetResObject(4,1) the exe's inline body fires (r7 call diff [7]),
        # and operator='s receiver is m_fireSoundRef (lea ecx,[ebx+0x152]
        # at 0x6d28c8) whose bytes are compared final state (r7: 0x152-156
        # 'SND01' vs 00).  store_this writes the name through ECX (max 4
        # bytes per stores entry -> two dwords, zero-padded, uppercase --
        # every planted snd is already uppercase, fold kept for parity).
        # Caller uses EAX (push eax as SetResRef/oper!= arg0), so 'ret':
        # 'ecx' hands back the receiver.  Both fires of the ctor feed the
        # SAME reused [ebp-0x20] temp: fire #1 (sAnim, 0x6d26bc) only feeds
        # the masked SetResRef arg, fire #2 (sSnd, 0x6d27dd, unconditional)
        # overwrites before any real read -- the sAnim fire is pal-gated
        # dead in every set (gate 0x6d26cd reads arg3 sPal at [ebp-0x14],
        # pal='' everywhere), so snd-derived stores are correct for all
        # live fires.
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
        # ours folds animation+palette res lookup into one CVidCell::SetResRef
        m.add_stub({'name': 'CVidCell::SetResRef', 'kind': 'code',
                    'addr': addrs['vsetres_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    'arg_masks': [None, 0, None, None], 'inline_ok': True})
    else:
        # exe's per-subobject CResHelper::SetResRef calls (bitmap helper's
        # internal GetResObject is why sPalette stays empty in every set)
        for nm, key in (('CResCell::SetResRef', 'animhelp_orig'),
                        ('CResBAH::SetResRef', 'bahhelp_orig'),
                        ('CResBitmap::SetResRef', 'palhelp_orig')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[key],
                        'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                        'arg_masks': [None, 0, None], 'inline_ok': True})
    return m


_Z = dict(fill=False, anim='', snd='', pal='', dwflags=0, ntrans=0,
          resfound=False)


def _s(**kw):
    d = dict(_Z)
    d.update(kw)
    return d


SETS = {
    # 1. fresh object, empty strings: palette block skipped both sides
    #    (inline GetLength gate), sound T1==zeroed resref skips the request
    #    block; base inits + the 7 strict pairs + tail stores
    's01-fresh-empty': _s(),
    # 2. named animation + sound, res miss (gro ret 0): sound request block
    #    runs both sides, m_pRes=0 + empty-normalized m_sound resref stored
    's02-named-res-miss': _s(anim='AX0001', snd='SND01', dwflags=0x82,
                             ntrans=0x50),
    # 3. res found: gro ret = planted fake res -> CRes::Request called 1/1,
    #    [this+0xf6]=res / [this+0xf2]=1 both sides
    's03-res-found': _s(anim='AX0001', snd='SND01', resfound=True),
    # 4. tail extremes: dwFlags dword 0xFFFFFFFF, nTransValue byte 0xFF
    's04-extremes': _s(anim='Z', snd='A', dwflags=0xFFFFFFFF, ntrans=0xFF),
}
