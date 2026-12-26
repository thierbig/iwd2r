"""0x5348C0 CProjectileShaft::CProjectileShaft(sAnimation, sSound,
nColor, bTransparent, bRandomFrame, nDuration) -- the shaft projectile
ctor (evidence docs/evidence/5348C0.md).

Exe 0x5348C0 (thiscall, ret 0x18 @0x534ad1 -> 6 stack args): inlines the
whole CProjectile base-init into the entry body -- CGameObject ctor
0x4C7B30 (which itself runs the default CAIObjectType ctor 0x40AE80 +
Set 0x40B6E0 at this+0x20, callers 0x4C7B4B-5B / ours 0x5955AA-C7, 11
stack args (0,0,-1,0x8*0), callee pops -- stub both sides, the real
bodies walk zeroed chitin globals), FUN_005371A0 at this+0x7E (arg 10),
CSound ctor 0x7A8BB0 at this+0xEE, 3x CResRef default 0x78A960
(+0x152/+0x15E/+0x18A), the [0x8C1758]/[0x851878] constants feeding
this+0x17E/this+0x182, then the base vtable 0x84D7B8 + the zero/flag
stores and 2x CResRef::operator=(CString) 0x78AD40 from the static ""
global 0x8C5CF8 (zeroed here) into +0x152/+0x15E.  Then the final
vtable 0x84E8C0, CVidCell ctor 0x7ACD70 at this+0x192 (stub both sides
-- the real body requests the BAM), CVidPalette(WORD) ctor 0x7BEEA0 at
this+0x26C with the zero-extended word from ds:0x85E84A (stub write-
nothing BOTH sides: the real body's growable-holder path hits operator
new -> the unplanted HeapAlloc IAT -> wild eip, the 0x56EDD0 blocker),
CResRef(sAnimation) temp 0x78A970, animhelp 0x4428A0 (=&temp,1,1) into
this+0x236 and bahhelp 0x442990 into this+0x246 (exe-only stubs; ours
runs its real ?SetResRef@CVidCell stubbed inline_ok), the [edi+0xA8]
guard (skipped while the ctor is stubbed, so no CString assign), and
the nColor branch: al = arg2 byte @esp+0x3C, cmp 0xFF -> skipped arm
stores [edi+0xD6]=0; taken arm calls CVidPalette::SetRange(0,
(chitin&0xFFFF0000)|nColor, game+0x3672) 0x7BF7D0 -- the caller builds
arg1 as `mov edx,[chitin]; mov ecx,[edx+0x1C54]; xor dx,dx; mov dl,al;
add ecx,0x3672` leaving VC6 partial-register garbage in bits 16-31 of
arg1, dead because the callee consumes byte 0 only (`mov byte ptr
[eax+esi+0x1c],bl` @0x7BF80F, `and ebx,0xFFFF` @0x7BF82A), so the
fixture masks arg1 and ours passes plain nColor -- then CVidCell::
SetPalette 0x7AE300.  FrameSet(0) 0x7ADFF0 (ebx=0); tail: m_fireSoundRef
(+0x152) = sSound via CResRef::operator=(CString) 0x78ACC0 (native on
exe; ours' ??4 stub writes the same 8 uppercase bytes), arg3 -> +0x290,
arg4 -> +0x294, arg5 word -> +0x298; returns this.

Ours (src/CProjectileShaft.cpp) is the same body: m_palette(TYPE_RANGE)
init, m_animation.SetResRef(CResRef(sAnimation),FALSE,TRUE,TRUE), the
nColor != 0xFF guard with the identical SetRange/SetPalette pair,
m_animation.FrameSet(0), m_fireSoundRef = sSound, the three tail
members.  The master-bitmap chain is c52fc20's shape: exe inline `mov
ecx,[0x8CF6DC]; mov edx,[ecx+0x1C54]; add edx,0x3672`; ours runs the
real GetObjectGame/GetMasterBitmap pair, so the fixture seeds ours'
[chitin + m_pObjectGame] with a fake game chosen so the real
GetMasterBitmap's `lea eax,[ecx+m_rgbMasterBitmap]` returns the SAME
pointer the exe's inline pushes (fake = game + 0x3672 - ours
m_rgbMasterBitmap, both live from the PDB; c52fc20/c5319a0 precedent).
The nColor branch flip is input-driven (0xFF vs != 0xFF across sets C/D
-- no stub ret drives flow in this ctor), proven with --verbose: the
SetRange/SetPalette stubs fire only in C/D.
return 'void' (ctor).
"""

import struct
from pathlib import Path

EXE_G_GAME_MEMBER = 0x1C54   # CBaldurChitin::m_pObjectGame (exe inline)
EXE_MASTER = 0x3672          # CInfGame::m_rgbMasterBitmap (exe inline add)

CASE = {
    'name': 'CProjectileShaft::CProjectileShaft',
    'short': 'ProjectileShaft::ctor',
    'exe': 0x5348C0,
    'ours': ('map', '??0CProjectileShaft@@QAE@ABVCString@@0EHHG@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileShaft',
    'this_size': 0x400,
    'members': ('m_pArea', 'm_sound', 'm_fireSoundRef', 'm_animation',
                'm_palette', 'm_bHasHeight', 'm_bTransparent',
                'm_bRandomFrame', 'm_nDuration'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'vcell_orig': 0x7ACD70,
        'vcell_ours': ('map', '??0CVidCell@@QAE@XZ'),
        'vpal_orig': 0x7BEEA0,
        'vpal_ours': ('map', '??0CVidPalette@@QAE@G@Z'),
        'frmset_orig': 0x7ADFF0,
        'frmset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'setrange_orig': 0x7BF7D0,
        'setrange_ours': ('map',
                          '?SetRange@CVidPalette@@QAEXGGAAVCVidBitmap@@@Z'),
        'setpal_orig': 0x7AE300,
        'setpal_ours': ('map', '?SetPalette@CVidCell@@QAEXABVCVidPalette@@@Z'),
        'aioctor_orig': 0x40AE80,
        'aioctor_ours': ('map', '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        'aioset_orig': 0x40B6E0,
        'aioset_ours': ('map', '?Set@CAIObjectType@@QAEXABV1@@Z'),
        'crref_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'crrefope_ours': ('map', '??4CResRef@@QAE?AV0@ABVCString@@@Z'),
        'vsetres_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
        'animhelp_orig': 0x4428A0,
        'bahhelp_orig': 0x442990,
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    p = struct.pack
    this = blk_alloc(size)
    # CString objects (4-byte m_pchData cells) pointing at blob+8, with
    # the [ptr-8]=nAllocLength / [ptr-4]=nDataLength header under the
    # chars (symmetric allocation = same addresses on both sides)
    cs_ani = blk_alloc(4)
    cs_snd = blk_alloc(4)
    an_blob = blk_alloc(0x40)
    snd_blob = blk_alloc(0x40)
    game = blk_alloc(0x4000)   # covers the +0x3672 member either way
    chitin = blk_alloc(0x2000)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('sAnim', cs_ani, 4, 'ref'),
                 ('sSnd', cs_snd, 4, 'ref'),
                 ('nColor', blk_alloc(4), 4, 'val'),
                 ('bTrans', blk_alloc(4), 4, 'val'),
                 ('bRand', blk_alloc(4), 4, 'val'),
                 ('nDur', blk_alloc(4), 4, 'val')])
    for blob, name in ((an_blob, inp['anim']), (snd_blob, inp['snd'])):
        raw = name.encode()[:31]
        m.uc.mem_write(blob, p('<II', len(raw) + 1, len(raw)))
        m.uc.mem_write(blob + 8, raw + b'\0')
    m.set_arg('sAnim', 0, p('<I', an_blob + 8))
    m.set_arg('sSnd', 0, p('<I', snd_blob + 8))
    m.set_arg('nColor', 0, p('<I', inp['ncolor']))
    m.set_arg('bTrans', 0, p('<I', inp['btrans']))
    m.set_arg('bRand', 0, p('<I', inp['brand']))
    m.set_arg('nDur', 0, p('<I', inp['ndur']))

    # master-bitmap chain (c52fc20): seed g_pBaldurChitin -> chitin, and
    # chitin's game slot with game + (0x3672 - ours m_rgbMasterBitmap)
    # so both sides' chain result is game + 0x3672
    m.uc.mem_write(addrs['chitin_' + side], p('<I', chitin))
    if side == 'orig':
        m.uc.mem_write(chitin + EXE_G_GAME_MEMBER, p('<I', game))
        # the static "" CString the base-init assigns from (image-zeroed
        # headers read as empty; make the chars region explicitly empty)
        m.uc.mem_write(0x8C5CF8, bytes(8))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        master = layout.our_offsets(pdb, 'CInfGame')['m_rgbMasterBitmap'][0]
        m.uc.mem_write(chitin + gog,
                       p('<I', game + (EXE_MASTER - master)))

    # the CGameObject ctor (real on both sides) runs these at this+0x20;
    # the real bodies walk zeroed chitin globals (c535f20 precedent)
    m.add_stub({'name': 'CAIObjectType ctor', 'kind': 'code',
                'addr': addrs['aioctor_' + side], 'conv': 'thiscall',
                'nargs': 11, 'pop': 44, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIObjectType::Set', 'kind': 'code',
                'addr': addrs['aioset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    # CVidCell ctor: real body requests the BAM (template precedent)
    m.add_stub({'name': 'CVidCell ctor', 'kind': 'code',
                'addr': addrs['vcell_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # CVidPalette(WORD) ctor: write-nothing both sides -- the real body's
    # growable-holder path reaches operator new -> unplanted HeapAlloc
    # IAT -> wild eip (0x56EDD0 lesson); TYPE arg is a per-image constant
    m.add_stub({'name': 'CVidPalette ctor', 'kind': 'code',
                'addr': addrs['vpal_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})
    # args are &m_palette / master& at per-side offsets -> inline_ok
    # (c52fc20); the game planting above makes the master& match anyway.
    # arg1 mask NOT needed here: exe arg1 = (chitin&0xffff0000)|nColor vs
    # ours plain nColor differ only above byte 0, which the callee reads
    # exclusively (0x7BF80F / 0x7BF82A) -- but the stub sees the raw
    # pushed dword, so mask it; arg0 nRange=0 compares.
    m.add_stub({'name': 'CVidPalette::SetRange', 'kind': 'code',
                'addr': addrs['setrange_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, None, 0, 0],
                'inline_ok': True, 'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::SetPalette', 'kind': 'code',
                'addr': addrs['setpal_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frmset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # ours' CResRef(CString) / operator= reach the unplanted CString
        # CRT machinery -- record the name bytes into the receiver instead
        # (c535f20 precedent).  crref fires on the sAnimation temp
        # (stack, unobserved), crrefope on m_fireSoundRef (compared).
        _an = int.from_bytes(
            (inp['anim'] or '').upper().encode()[:8].ljust(8, b'\0'),
            'little')
        _sn = int.from_bytes(
            (inp['snd'] or '').upper().encode()[:8].ljust(8, b'\0'),
            'little')
        m.add_stub({'name': 'CResRef::CResRef(CString)', 'kind': 'code',
                    'addr': addrs['crref_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': 'store_this',
                    'stores': [(0, 4, _an & 0xFFFFFFFF),
                               (4, 4, (_an >> 32) & 0xFFFFFFFF)],
                    'ret': 'ecx'})
        m.add_stub({'name': 'CResRef::operator=(CString)', 'kind': 'code',
                    'addr': addrs['crrefope_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'action': 'store_this',
                    'stores': [(0, 4, _sn & 0xFFFFFFFF),
                               (4, 4, (_sn >> 32) & 0xFFFFFFFF)],
                    'ret': 'ecx'})
        m.add_stub({'name': 'CVidCell::SetResRef', 'kind': 'code',
                    'addr': addrs['vsetres_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 16,
                    'arg_masks': [None, 0, None, None],
                    'inline_ok': True, 'default': {'ret': 0}})
    else:
        # exe-only: the BAM-request helpers the ctor drives with
        # (&temp,1,1) / (edx,1,ebx) -- single-side, args never compared
        for nm in ('animhelp', 'bahhelp'):
            m.add_stub({'name': 'exe anim helper', 'kind': 'code',
                        'addr': addrs[nm + '_orig'], 'conv': 'thiscall',
                        'nargs': 3, 'pop': 12,
                        'arg_masks': [None, 0, None],
                        'inline_ok': True, 'default': {'ret': 0}})
    return m


def _s(**kw):
    base = dict(anim='', snd='', ncolor=0xFF, btrans=0, brand=0, ndur=0)
    base.update(kw)
    return base


SETS = {
    # empty names, nColor 0xFF -> color branch skipped on both sides
    'A-fresh-empty': _s(),
    # named resrefs, still 0xFF -> branch skipped; fire-sound assign live
    'B-named-nocolor': _s(anim='AX0001', snd='SND01', ndur=0x32),
    # nColor != 0xFF -> the flip: SetRange+SetPalette fire both sides
    # (input-driven branch flip; --verbose shows the stub hits)
    'C-color-setrange': _s(anim='AX0001', snd='SND01', ncolor=0x10),
    # extremes: color 0xFE, both flags, word-high duration
    'D-extremes-color': _s(anim='Z', snd='A', ncolor=0xFE, btrans=1,
                           brand=1, ndur=0xFFFF),
}
