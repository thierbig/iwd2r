"""0x52A4E0 CProjectile::PlaySound(CResRef, BOOL, BOOL)

exe: Stop 0x7AA910; entry operator!= 0x78AB40 vs "" (0x8C5CF8); the inlined
CResHelper<CResWave,4>::SetResRef uses an inline 2-dword compare (cResRef !=
resRef), operator!= 0x78AB40 (cResRef != ""), CancelRequest 0x77E370,
operator== 0x78ABB0 (cNewResRef == ""), CDimm::GetResObject 0x786DF0 via
[g_pChitin 0x8CF6D8]+0x542, operator= 0x78AD40, bLoading store +0xF2, Request
0x77E610; then SetLoopingFlag 0x7AA690 / SetFireForget 0x7A8F60 /
SetChannel(15, m_pArea) 0x7AA4B0 / Play(m_pos.x +6, m_pos.y +0xA, 0, 0)
0x7A9DB0; ret 0x10.
ours: m_sound.Stop() + real CResHelper<CResWave,4>::SetResRef COMDAT (real
CResRef operator!=/operator== code both sides -- left UNstubbed so the branch
decisions come from the actual seeded bytes, not scripted rets).

Stubbed (symmetric, compared): the five CSound methods (DirectSound would
derefs), CRes::CancelRequest/Request (fake CResWave block), CDimm::GetResObject
(scripted result; this = gch+0x542 both sides per the CChitin.h static_assert).
exe offsets: m_pos +6/+0xA, m_pArea +0xEA, m_sound +0xEE (bLoading +0xF2,
pRes +0xF6, cResRef +0xFA).  ours offsets read live from the build PDB.
"""
from pathlib import Path

CASE = {
    'name': 'CProjectile::PlaySound',
    'short': 'CProjectile::PlaySound',
    'exe': 0x52A4E0,
    # mmsystem.h renames the token PlaySound -> PlaySoundA, so ours' symbol is
    # ?PlaySoundA@CProjectile@@QAEXVCResRef@@HH@Z @0x6ce920 (exe 0x52A4E0).
    'ours': 'CProjectile::PlaySoundA',
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x400,
    'members': ('m_pos', 'm_pArea', 'm_sound'),
    'field_mapped': True,
    'pdb_sizeof': 402,
    'returns': 'void',
    'extra': {
        'stop': 0x7AA910, 'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'looping': 0x7AA690, 'looping_ours': ('map', '?SetLoopingFlag@CSound@@QAEHH@Z'),
        'fireforget': 0x7A8F60, 'fireforget_ours': ('map', '?SetFireForget@CSound@@QAEHH@Z'),
        'channel': 0x7AA4B0, 'channel_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play': 0x7A9DB0, 'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'cancel': 0x77E370, 'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'request': 0x77E610, 'request_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'getres': 0x786DF0,
        'getres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'gchitin': 0x8CF6D8, 'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    gch = blk_alloc(0x1900)     # fake CChitin (cDimm at +0x542)
    area = blk_alloc(0x40)      # fake CGameArea passed to SetChannel
    p_old = blk_alloc(0x40)     # fake pre-seeded CResWave
    p_new = blk_alloc(0x40)     # fake CResWave returned by GetResObject
    b_rr0 = blk_alloc(4)
    b_rr1 = blk_alloc(4)
    b_loop = blk_alloc(4)
    b_fnf = blk_alloc(4)
    ptr = {'p_new': p_new, 'p_old': p_old, 'zero': 0}

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        # exe decode: m_pos +6/+0xA, m_pArea +0xEA, m_sound +0xEE,
        # bLoading +0xF2, pRes +0xF6, cResRef +0xFA
        o = {'posx': 6, 'posy': 0xA, 'area': 0xEA, 'snd': 0xEE,
             'bload': 0xF2, 'pres': 0xF6, 'crr': 0xFA}
    else:
        import layout
        sz = CASE['pdb_sizeof']
        no = layout.nested_offset
        o = {
            'posx': no(pdb, 'CProjectile', ('m_pos', 'x'), sizeof=sz),
            'posy': no(pdb, 'CProjectile', ('m_pos', 'y'), sizeof=sz),
            'area': no(pdb, 'CProjectile', ('m_pArea',), sizeof=sz),
            'snd': no(pdb, 'CProjectile', ('m_sound',), sizeof=sz),
            'bload': no(pdb, 'CProjectile', ('m_sound', 'bLoading'), sizeof=sz),
            'pres': no(pdb, 'CProjectile', ('m_sound', 'pRes'), sizeof=sz),
            'crr': no(pdb, 'CProjectile', ('m_sound', 'cResRef'), sizeof=sz),
        }

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [
        ('rr0', b_rr0, 4, 'val'),
        ('rr1', b_rr1, 4, 'val'),
        ('loop', b_loop, 4, 'val'),
        ('fnf', b_fnf, 4, 'val'),
    ])

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    def snd(name, key, nargs, masks):
        spec = {'name': name, 'kind': 'code', 'addr': a(key),
                'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                'arg_masks': masks}
        m.add_stub(spec)

    snd('CSound::Stop', 'stop', 0, [0])
    snd('CSound::SetLoopingFlag', 'looping', 1, [0, None])
    snd('CSound::SetFireForget', 'fireforget', 1, [0, None])
    snd('CSound::SetChannel', 'channel', 2, [0, None, None])
    snd('CSound::Play', 'play', 4, [0, None, None, None, None])
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': a('cancel'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': a('request'), 'conv': 'thiscall', 'nargs': 0, 'pop': 0})
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': a('getres'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'rets': [ptr[inp['getres']]]})

    import struct
    pack = struct.pack
    w = lambda off, data: m.uc.mem_write(this + off, data)
    w(o['posx'], pack('<I', inp['x']))
    w(o['posy'], pack('<I', inp['y']))
    w(o['area'], pack('<I', area))
    w(o['bload'], pack('<I', inp['bload']))
    w(o['pres'], pack('<I', ptr[inp['pres']]))
    w(o['crr'], pack('<II', inp['cr0'], inp['cr1']))
    m.uc.mem_write(b_rr0, pack('<I', inp['res0']))
    m.uc.mem_write(b_rr1, pack('<I', inp['res1']))
    m.uc.mem_write(b_loop, pack('<I', inp['loop']))
    m.uc.mem_write(b_fnf, pack('<I', inp['fnf']))
    m.uc.mem_write(a('gchitin'), pack('<I', gch))
    return m


SETS = {
    # resRef "" == cResRef "": only Stop fires
    'set1-empty': dict(res0=0, res1=0, cr0=0, cr1=0, pres='zero',
                       bload=0, getres='p_new', loop=0, fnf=0, x=11, y=12),
    # fresh load: CancelRequest -> GetResObject -> bLoading=1 -> Request ->
    # operator= ; both sound flags fire
    'set2-fresh-load': dict(res0=0x3157454E, res1=0, cr0=0x31444C4F, cr1=0,
                            pres='p_old', bload=1, getres='p_new',
                            loop=1, fnf=1, x=21, y=22),
    # cResRef == resRef: SetResRef body skipped, SetChannel+Play still fire
    'set3-same-resref': dict(res0=0x454D4153, res1=0, cr0=0x454D4153, cr1=0,
                             pres='p_old', bload=1, getres='p_new',
                             loop=0, fnf=0, x=31, y=32),
    # GetResObject returns NULL: pRes=NULL + cResRef="" writes, no Request
    'set4-getres-null': dict(res0=0x314C554E, res1=0, cr0=0, cr1=0,
                             pres='zero', bload=0, getres='zero',
                             loop=1, fnf=0, x=41, y=42),
    # stale pRes but bLoading==0: the CancelRequest guard fails, assign proceeds
    'set5-guard-bloading0': dict(res0=0x3257454E, res1=0, cr0=0x32444C4F,
                                 cr1=0, pres='p_old', bload=0, getres='p_new',
                                 loop=0, fnf=1, x=51, y=52),
    # release-to-empty: CancelRequest fires, then pRes=NULL + cResRef="",
    # loop flag fires, fire-and-forget does not
    'set6-release-empty': dict(res0=0, res1=0, cr0=0x33444C4F, cr1=0,
                               pres='p_old', bload=1, getres='p_new',
                               loop=1, fnf=0, x=61, y=62),
}
