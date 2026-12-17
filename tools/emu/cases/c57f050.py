"""0x57F050 CProjectileSunray::Fire(pArea, source, target, targetPos,
nHeight, nType) -- the sunray spell-hit Fire (evidence docs/evidence/57F050.md).

Exe 0x57F050 (thiscall, ret 0x1c): stores m_sourceId=source, m_targetId=target,
m_pArea=pArea; calls DeliverEffects through vtable slot 0x78; bytes:
G2 chain g_pBaldurChitin[0x8CF6DC] -> +0x1C54 game -> +0x372C array ->
CGameObjectArray::Add(&m_id, this, INFINITE); SUCCESS -> continue, else
delete this through vtable slot 0 with arg 1 and return. target == -1 ->
ptStart = (targetPos.x, targetPos.y+13); else GetShare(target, THREAD,
&pTarget, INFINITE) miss -> return, hit -> pTarget->GetPos() x, y+13,
ReleaseShare(target,...). AddToArea(pArea, ptStart, 0, LIST_FRONT);
PlaySound(m_fireSoundRef, m_loopFireSound, FALSE); if
m_callBackProjectile != -1: GetDeny loop until rc not SHARED/DENIED; SUCCESS
-> pProjectile->CallBack() (vtable slot 0x7C) then ReleaseDeny, else return.

Ours (src/CProjectileSunray.cpp:205) is the same source body with the
projectile member drift (exe -> ours via field_map: m_pArea +0xEA/+0x100,
m_sourceId +0x72/+0x74, m_targetId +0x76/+0x78, m_callBackProjectile
+0x7A/+0x7C, m_fireSoundRef +0x152/+0x168, m_loopFireSound +0x15A/+0x170).
Fixture seams: fake this vtable (slot 0 deleting dtor, 0x78 DeliverEffects,
0x7C CallBack) and fake target/callback vtables at STUB_PAGE stubs; the
object-array accessors are stubbed on both sides (exe inlines the chain,
ours calls CBaldurChitin::GetObjectGame / CInfGame::GetObjectArray
inline_ok). GetPos is called once by the exe and twice by ours (compiler
CSE vs separate calls) -- marked inline_ok; its returned coords still
compare through AddToArea's point. All other calls (DeliverEffects, Add,
AddToArea, PlaySound, GetShare, ReleaseShare, GetDeny, ReleaseDeny,
CallBack, deleting dtor) are compared, with only the array this and stack
out-pointer masked. returns 'void'.
"""

import struct
from pathlib import Path

EXE_OFF = {'m_pArea': 0xEA, 'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54}
OURS_OFF = {'m_pArea': 0x100}

CASE = {
    'name': 'CProjectileSunray::Fire',
    'short': 'ProjSunray::fire',
    'exe': 0x57F050,
    'ours': 'CProjectileSunray::Fire',
    'convention': 'thiscall',
    'this_class': 'CProjectileSunray',
    'this_size': 0x2A0,
    'members': ('m_sourceId', 'm_targetId', 'm_callBackProjectile',
                'm_pArea', 'm_id', 'm_fireSoundRef', 'm_loopFireSound'),
    'field_mapped': True,
    'extra': {
        'add_orig': 0x59A0F0,
        'add_ours': ('map', '?Add@CGameObjectArray@@QAEEPAHPAVCGameObject@@I@Z'),
        'ata_orig': 0x4C7BE0,
        'ata_ours': ('map', '?AddToArea@CGameObject@@UAEXPAVCGameArea@@ABVCPoint@@HE@Z'),
        'ps_orig': 0x52A4E0,
        'ps_ours': ('map', '?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rs_orig': 0x599E70,
        'rs_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'gd_orig': 0x599C70,
        'gd_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rd_orig': 0x59A010,
        'rd_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    area = blk_alloc(0x40)
    vt = blk_alloc(0x100)
    tgt = blk_alloc(0x80)
    tgtvt = blk_alloc(0x40)
    cbobj = blk_alloc(0x80)
    cbvt = blk_alloc(0x40)
    cpt = blk_alloc(8)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x10)
    aarea = blk_alloc(4)
    asrc = blk_alloc(4)
    atgt = blk_alloc(4)
    ax = blk_alloc(4)
    ay = blk_alloc(4)
    ah = blk_alloc(4)
    at = blk_alloc(4)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pArea', aarea, 4, 'val'), ('source', asrc, 4, 'val'),
                 ('target', atgt, 4, 'val'), ('tx', ax, 4, 'val'),
                 ('ty', ay, 4, 'val'), ('nHeight', ah, 4, 'val'),
                 ('nType', at, 4, 'val')])
    m.set_arg('pArea', 0, p('<I', area))
    m.set_arg('source', 0, p('<i', inp['source']))
    m.set_arg('target', 0, p('<i', inp['target']))
    m.set_arg('tx', 0, p('<i', inp['tx']))
    m.set_arg('ty', 0, p('<i', inp['ty']))
    m.set_arg('nHeight', 0, p('<i', inp['nHeight']))
    m.set_arg('nType', 0, p('<i', inp['nType']))

    if side == 'orig':
        off = dict(EXE_OFF)
    else:
        import layout
        off = dict(OURS_OFF, gchitin=addrs['gchitin_ours'],
                   game_in_chitin=layout.our_offsets(
                       Path(pe.path).with_suffix('.pdb'),
                       'CBaldurChitin')['m_pObjectGame'][0])
    o = ctx['off'][side]
    m.set_this(o['m_callBackProjectile'], p('<i', inp['callback']))
    m.set_this(o['m_fireSoundRef'], p('<8s', bytes(inp.get('snd', b'TRA_06\0\0'))))
    m.set_this(o['m_loopFireSound'], p('<I', inp.get('loop', 0)))
    m.set_this(o['m_id'], p('<I', 0x11111111))
    m.set_this(o['m_pArea'], p('<I', 0xDEADBEEF))
    m.set_this(o['m_sourceId'], p('<I', 0xDEADBEEF))
    m.set_this(o['m_targetId'], p('<I', 0xDEADBEEF))

    # fake vtables + objects
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vt + s, p('<I', {0: STUB_PAGE + 0x400,
                                        0x78: STUB_PAGE + 0x200,
                                        0x7C: STUB_PAGE + 0x300}.get(s, 0xDEADBEEF)))
    m.set_this(0, p('<I', vt))
    m.uc.mem_write(tgtvt + 0x1C, p('<I', STUB_PAGE + 0x100))
    m.uc.mem_write(tgt, p('<I', tgtvt))
    m.uc.mem_write(cbvt + 0x7C, p('<I', STUB_PAGE + 0x300))
    m.uc.mem_write(cbobj, p('<I', cbvt))
    m.uc.mem_write(cpt, p('<ii', inp.get('gx', 700), inp.get('gy', 800)))
    # G2 seam
    m.uc.mem_write(off['gchitin'], p('<I', chitin))
    m.uc.mem_write(chitin + off['game_in_chitin'], p('<I', game))

    m.add_stub({'name': 'CProjectileSunray::DeliverEffects', 'kind': 'code',
                'addr': STUB_PAGE + 0x200, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectileSunray::~deleting', 'kind': 'code',
                'addr': STUB_PAGE + 0x400, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::CallBack', 'kind': 'code',
                'addr': STUB_PAGE + 0x300, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetPos', 'kind': 'code',
                'addr': STUB_PAGE + 0x100, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': cpt}})
    m.add_stub({'name': 'CGameObjectArray::Add', 'kind': 'code',
                'addr': addrs['add_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': inp.get('addrc', 0)}})
    m.add_stub({'name': 'CGameObject::AddToArea', 'kind': 'code',
                'addr': addrs['ata_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::PlaySound', 'kind': 'code',
                'addr': addrs['ps_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0}})
    share_ok = inp.get('share_rc', 0) == 0
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'default': ({'writes': [(2, [tgt])], 'ret': 0} if share_ok
                            else {'ret': inp.get('share_rc', 2)})})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rs_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    codes = list(inp.get('deny', [0]))
    rw = [[(2, [cbobj])] if c == 0 else [] for c in codes]
    m.add_stub({'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
                'addr': addrs['gd_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': codes, 'rets_writes': rw,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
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
    base = dict(source=0x1234, target=-1, tx=100, ty=200, nHeight=30,
                nType=1, callback=-1, loop=0, addrc=0, share_rc=0,
                gx=700, gy=800, deny=[0], snd=b'TRA_06\0\0')
    base.update(kw)
    return base


SETS = {
    'A-target-pos': _s(),
    'B-target-share': _s(target=0x5678, deny=[0]),
    'C-share-miss': _s(target=0x5678, share_rc=2),
    'D-add-fail': _s(addrc=1),
    'E-callback-ok': _s(callback=0x9999, deny=[0]),
    'F-callback-retry': _s(callback=0x9999, deny=[4, 5, 0]),
    'G-callback-miss': _s(callback=0x9999, deny=[2]),
    'H-edges': _s(source=0, target=0, tx=-32768, ty=32767, nHeight=0,
                  nType=-1, callback=0, loop=1, snd=b'ABCDEFGH'),
}
