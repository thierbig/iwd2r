"""0x5701E0 CProjectileArea::CreateSecondary(this, LONG nTargetId) -- the
area projectile's secondary fire at one found target (evidence
docs/evidence/5701E0.md).

Exe 0x5701E0 (thiscall, ret 4): GetShare(nTargetId, THREAD, &pTarget, -1)
(0x599A50) miss -> return with no release. m_excludedTargets.find(
pTarget->GetId()) != end -> jump to epilogue (no release; source comment:
the original leaks this share). If (GetObjectType() & TYPE_AIBASE) ||
m_bCheckForNonSprites: if GetObjectType() != TYPE_SPRITE ->
pTarget->GetPos() (discarded); if GetObjectType() == TYPE_SPRITE ->
IcewindMisc::IsDead(pTarget) (0x5851D0) true -> return (no release); if
TYPE_SPRITE -> pTarget->m_posOld = pTarget->GetPos(); then
CProjectile::DecodeProjectile(m_nSecondaryType+1, 0, 0) (0x51EAF0,
cdecl 3 args, WORD member + 1 = inc ax); newproc->m_sourceRes =
m_sourceRes (0x78AC30 sret op=); newproc->m_nSpellLevel =
m_nSpellLevel; newproc->m_fireSoundRef = CResRef(""); walk
m_effectList head (+0x82): per effect pEffect->Copy() vtable slot+4 ->
newproc->AddEffect(copy) (0x51EA90); newproc->Fire(vtable slot 0x6C)
(m_pArea, m_id, nTargetId, pTarget->GetPos(), 50, 0);
ReleaseShare(m_callBackProjectile, THREAD, -1) (0x599E70) then
ReleaseShare(nTargetId, ...).

Ours (src/CProjectileArea.cpp:369) is the same body at the drift;
field_map bridges m_nSecondaryType/m_bCheckForNonSprites/
m_callBackProjectile/m_effectList/m_pArea/m_sourceRes/m_nSpellLevel/
m_fireSoundRef/m_id. Fixture: pTarget at STACK_LO+0x40000 (m_posOld
writes +0x5362/+0x4A00 classify stack and drop), fake pTarget vtable
(GetObjectType/GetPos), fake newproc at STACK_LO+0x2000 with fake Fire
slot 0x6C, fake effect vtable Copy; empty set sentinels at each side's
own m_excludedTargets tree (VC6 _Myhead +4 / global NIL 0x8E28C8; ours
ExeBoxed {m_p, m_size} = {_Myhead, _Mysize} overlay, m_p points AT the
self-linked isnil header, +0xD) so find takes the not-found arm; G2 seam
with exe inline chain and ours GetObjectGame/GetObjectArray inline_ok.
Stubs compare GetShare (writes pTarget), ReleaseShare, GetObjectType,
GetPos, IsDead, DecodeProjectile, Copy, AddEffect, Fire; CResRef
ctor/op= run real (writes into the stack newproc fixture).
returns 'void'. Sets A-J plant empty set sentinels at each side's own
m_excludedTargets (VC6 _Myhead +4 / NIL global 0x8D48B4; ours m_p =
header node, _Mysize 0) so find takes the not-found arm; set K (excl=1)
plants one node holding the target id so find hits (exe 0x570620
lower_bound: root=[header+4], key@node+0xC signed, NIL ptr-compare;
ours inlined at 0x7151c4: root=[m_p+4], key@node+0x10, isnil@node+0xD)
and both sides must return at 0x57024a/:388 with no release and zero
GetObjectType/GetPos/DecodeProjectile/Fire/ReleaseShare calls.
"""

import struct
from pathlib import Path

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54}
OURS_OFF = {}

CASE = {
    'name': 'CProjectileArea::CreateSecondary',
    'short': 'ProjectileArea::CreateSecondary',
    'exe': 0x5701E0,
    'ours': ('map', '?CreateSecondary@CProjectileArea@@UAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x700,
    'members': ('m_nSecondaryType', 'm_bCheckForNonSprites',
                'm_callBackProjectile', 'm_id', 'm_pArea', 'm_sourceRes',
                'm_nSpellLevel', 'm_fireSoundRef', 'm_effectList'),
    'field_mapped': True,
    'extra': {
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'dead_orig': 0x5851D0,
        'dead_ours': ('map', '?IsDead@IcewindMisc@@SAEPAVCGameSprite@@@Z'),
        'dec_orig': 0x51EAF0,
        'dec_ours': ('map', '?DecodeProjectile@CProjectile@@SAPAV1@GPAVCGameAIBase@@E@Z'),
        'ae_orig': 0x51EA90,
        'ae_ours': ('map', '?AddEffect@CProjectile@@QAEXPAVCGameEffect@@@Z'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, STUB_PAGE, Machine,
                         blk_alloc)
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x500)
    cpt = blk_alloc(8)
    vt = blk_alloc(0x40)
    nev = blk_alloc(0x40)
    copyret = blk_alloc(0x20)
    neff = inp.get('neff', 0)
    effblks = [blk_alloc(0x80) for _ in range(neff)]
    effnodes = [blk_alloc(0x10) for _ in range(neff)]
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nTargetId', blk_alloc(4), 4, 'val')])
    m.set_arg('nTargetId', 0, p('<i', inp['tid']))
    o = ctx['off'][side]
    def O(n):
        return o[n]
    m.set_this(O('m_pArea'), p('<I', area))
    m.set_this(O('m_id'), p('<I', inp.get('mid', 0x1000)))
    m.set_this(O('m_callBackProjectile'), p('<i', inp.get('callback', -1)))
    m.set_this(O('m_nSecondaryType'), p('<H', inp.get('secondary', 5)))
    m.set_this(O('m_bCheckForNonSprites'), p('<I', inp.get('check', 0)))
    m.set_this(O('m_sourceRes'), p('<8B', *([0x41] * 8)))
    m.set_this(O('m_nSpellLevel'), p('<I', 0x12345678))
    m.set_this(O('m_fireSoundRef'), p('<8B', *([0x42] * 8)))
    if neff:
        base = O('m_effectList')
        m.uc.mem_write(this + base + 4, p('<I', effnodes[0]))
        m.uc.mem_write(this + base + 8, p('<I', effnodes[neff - 1]))
        m.uc.mem_write(this + base + 0xC, p('<I', neff))
    m.uc.mem_write(cpt, p('<ii', inp.get('px', 123), inp.get('py', -456)))

    # fake vtables
    m.uc.mem_write(vt + 4, p('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(vt + 0x1C, p('<I', STUB_PAGE + 0x200))
    m.uc.mem_write(nev + 0x6C, p('<I', STUB_PAGE + 0x400))
    m.uc.mem_write(nev + 4, p('<I', STUB_PAGE + 0x300))
    # pTarget in deep stack; newproc in low stack (writes classify stack)
    ptarget = STACK_LO + 0x40000
    newproc = STACK_LO + 0x2000
    m.uc.mem_write(ptarget, p('<I', vt))
    m.uc.mem_write(ptarget + 0x5C, p('<I', inp.get('tid2', 0x2222)))
    m.uc.mem_write(newproc, p('<I', nev))
    # effects
    for i in range(neff):
        m.uc.mem_write(effblks[i], p('<I', nev))
        nxt = effnodes[i + 1] if i + 1 < neff else 0
        m.uc.mem_write(effnodes[i], p('<III', nxt, 0, effblks[i]))

    # set sentinels: empty by default; excl=1 plants one node holding the
    # target's id (key 0x2222) so find 0x570620 takes the hit arm and both
    # sides must return at 0x57024a/:388 with NO release and no type checks
    if inp.get('excl'):
        key = inp.get('tid2', 0x2222)
        setoff = O('m_excludedTargets')
        if side == 'orig':
            # VC6 _Tree: _Myhead +4, _Multi +8, _Size +0xC; header
            # {leftmost, root, rightmost}; node {left, right, key@0xC,
            # root byte@0x10}; NIL via global 0x8D48B4 (find 0x570620 only
            # ptr-compares it, root=[header+4], signed jge/jl)
            niln = blk_alloc(0x20)
            head = blk_alloc(0x20)
            node = blk_alloc(0x20)
            m.uc.mem_write(node, p('<IIIII', niln, head, niln, key, 1))
            m.uc.mem_write(head, p('<IIIII', node, node, node, 0, 0))
            m.uc.mem_write(this + setoff + 4, p('<III', head, 0, 1))
            m.uc.mem_write(0x8D48B4, p('<I', niln))
        else:
            # ExeBoxed {m_p +0, m_size +4} overlays MSVC's {_Myhead, _Mysize}
            # exactly: m_p points AT the header node (ours objdump 0x7151c4:
            # root=[m_p+4]=header->_Parent, isnil byte node+0xD, key
            # node+0x10; node {left, parent, right, _Color@0xC, _IsNil@0xD,
            # value@0x10}, header _IsNil=1)
            h = blk_alloc(0x20)
            n = blk_alloc(0x20)
            m.uc.mem_write(h, p('<III', n, n, n) + p('<BB', 1, 1))
            m.uc.mem_write(n, p('<III', h, h, h) + p('<BBHI', 0, 0, 0, key))
            m.uc.mem_write(this + setoff, p('<II', h, 1))
    elif side == 'orig':
        node = blk_alloc(0x20)
        m.uc.mem_write(node, p('<III', node, node, node))
        setoff = O('m_excludedTargets')
        m.uc.mem_write(this + setoff + 4, p('<I', node))
        m.uc.mem_write(0x8D48B4, p('<I', node))
    else:
        # empty ExeBoxed: m_p = self-linked header (_IsNil@0xD=1), m_size 0
        setoff = O('m_excludedTargets')
        node = blk_alloc(0x20)
        m.uc.mem_write(node, p('<III', node, node, node))
        m.uc.mem_write(node + 0xC, p('<H', 0x0101))
        m.uc.mem_write(this + setoff, p('<II', node, 0))

    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    m.uc.mem_write(off['gchitin'], p('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], p('<I', game))

    # stubs
    share_ok = inp.get('share_rc', 0) == 0
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'default': ({'writes': [(2, [ptarget])], 'ret': 0}
                            if share_ok else
                            {'ret': inp.get('share_rc', 2)})})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp.get('typ', 0x31)}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x200, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': cpt}})
    m.add_stub({'name': 'IcewindMisc::IsDead', 'kind': 'code',
                'addr': addrs['dead_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': inp.get('dead', 0)}})
    m.add_stub({'name': 'CProjectile::DecodeProjectile', 'kind': 'code',
                'addr': addrs['dec_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'default': {'ret': newproc}})
    m.add_stub({'name': 'CGameEffect::Copy', 'kind': 'code',
                'addr': STUB_PAGE + 0x300, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': copyret}})
    m.add_stub({'name': 'CProjectile::AddEffect', 'kind': 'code',
                'addr': addrs['ae_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::Fire', 'kind': 'code',
                'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
    return m


def _s(**kw):
    base = dict(tid=0x2222, mid=0x1000, callback=-1, secondary=5,
                check=0, typ=0x31, dead=0, share_rc=0, neff=0,
                px=123, py=-456, tid2=0x2222)
    base.update(kw)
    return base


SETS = {
    'A-notfound-type0': _s(typ=0),
    'B-nonsprite-type2': _s(typ=2),
    'C-sprite-type31': _s(typ=0x31),
    'D-sprite-dead': _s(typ=0x31, dead=1),
    'E-check-nonsprites': _s(typ=2, check=1),
    'F-share-miss': _s(share_rc=2),
    'G-one-effect': _s(typ=0x31, neff=1),
    'H-two-effects': _s(typ=0x31, neff=2),
    'I-callback': _s(typ=0x31, callback=0x9999),
    'J-secondary-zero': _s(typ=0x31, secondary=0),
    'K-excluded-hit': _s(excl=1),
}
