"""0x579E50 CProjectile850DDC::AIUpdate(this) -- the cone's per-frame
tick (evidence docs/evidence/57E950.md is read-only; this case upgrades).

Exe 0x579E50 (thiscall): ++m_nFrame (+0x32E); if (m_nFrame > m_nFrames
(+0x30E)): if (m_bDelivered (+0x332) == TRUE): RemoveFromArea (vtable
+0x48), then Delete(m_id (+0x5C), THREAD_ASYNCH (byte 0x851873 == 0,
SUCCESS byte 0x85186C == 0), NULL, INFINITE) on
g_pBaldurChitin+0x1C54 -> +0x372C (0x59A530); rc == SUCCESS -> deleting
dtor (vtable +0).  Else (still flying): m_nFrame % m_nWaveInterval
(+0x312) == 1 -> sub_88 (vtable +0x88); falls through: !m_bDelivered ->
base CProjectileSingleTarget::AIUpdate (0x578AB0).

Ours (src/CProjectileSingleTarget.cpp:899) is the same body; the global
walk is spelled with the getters (GetObjectGame/GetObjectArray) and the
calls are virtual dispatches through this->vfptr.  Fixture seams: fake
vfptr block at this+0 (exe slots 0/0x48/0x88 from the disasm; ours slots
located by value-matching the built ??_7CProjectile850DDC@@6B@ image
bytes -- no pinned ours-side slot numbers), stubs for dtor/
RemoveFromArea/sub_88; Delete's rc drives the delete-this branch (set B
flips it to 7 != SUCCESS and the dtor stub must not fire -- proven with
--verbose); base AIUpdate stubbed void (returns 'void').
"""

import struct

EXE_OFF = {'gchitin': 0x8CF6DC, 'game_in_chitin': 0x1C54, 'goa_in_game': 0x372C}

CASE = {
    'name': 'CProjectile850DDC::AIUpdate',
    'short': 'Projectile850DDC::aiupdate',
    'exe': 0x579E50,
    'ours': ('map', '?AIUpdate@CProjectile850DDC@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectile850DDC',
    'this_size': 0x360,
    'members': ('m_id', 'm_nFrames', 'm_nWaveInterval', 'm_nFrame',
                'm_bDelivered'),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'del_orig': 0x59A530,
        'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rmv_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
        'dtor_ours': ('map', '??1CProjectile850DDC@@UAE@XZ'),
        'dtor2_ours': ('map', '??_ECProjectile850DDC@@UAEPAXI@Z'),
        'sub88_ours': ('map', '?sub_88@CProjectile850DDC@@UAEXXZ'),
        'vt_ours': ('map', '??_7CProjectile850DDC@@6B@'),
        'bai_orig': 0x578AB0,
        'bai_ours': ('map', '?AIUpdate@CProjectileSingleTarget@@UAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vtbl = blk_alloc(0x100)
    chb = blk_alloc(0x2000)
    game = blk_alloc(0x10)
    p = struct.pack
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # dtor candidates share the same stub page slot; whichever variant the
    # build's vtable actually holds, the value-match below plants it.
    stub_of = {STUB_PAGE + 0x100: STUB_PAGE + 0x100,
               STUB_PAGE + 0x200: STUB_PAGE + 0x200,
               STUB_PAGE + 0x300: STUB_PAGE + 0x300}
    if side == 'ours':
        fo = pe.foff(addrs['vt_ours'] - pe.image_base)
        targets = {}
        for cand in ('dtor_ours', 'dtor2_ours'):
            try:
                targets[addrs[cand]] = STUB_PAGE + 0x100
            except Exception:
                pass
        targets[addrs['rmv_ours']] = STUB_PAGE + 0x200
        targets[addrs['sub88_ours']] = STUB_PAGE + 0x300
        def deref(v):
            # the build links incrementally: slots hold ILT `E9 rel32` jump
            # thunks, so resolve one hop before matching (verified: slot 0
            # holds 0x41FE79 -> E9 -> ??_ECProjectile850DDC 0x6BC090).
            if v in targets:
                return v
            try:
                fo2 = pe.foff(v - pe.image_base)
            except ValueError:
                return None
            if pe.data[fo2] == 0xE9:
                rel = struct.unpack_from('<i', pe.data, fo2 + 1)[0]
                return v + 5 + rel
            return None
        slots = {}
        for i in range(0x100 // 4):
            v = struct.unpack_from('<I', pe.data, fo + 4 * i)[0]
            t = deref(v)
            # first occurrence only: the tail of this vtable repeats the
            # secondary-base copy (e.g. RemoveFromArea again at 0xF4), and
            # the primary-vtable slot is the one the body dispatches.
            if t in targets and targets[t] not in slots:
                slots[targets[t]] = 4 * i
        missing = set(targets.values()) - set(slots)
        if missing:
            raise ValueError(f'vtable slots not found by value-match: '
                             f'{sorted(hex(s) for s in missing)}')
    else:
        # exe disasm: call *0x88(%eax) (0x579E7C), *0x48(%edx) (0x579EA2),
        # *(%edx) (0x579EE7) against mov (%esi),%reg vfptr loads.
        slots = {STUB_PAGE + 0x100: 0,
                 STUB_PAGE + 0x200: 0x48,
                 STUB_PAGE + 0x300: 0x88}
    for st in (STUB_PAGE + 0x100, STUB_PAGE + 0x200, STUB_PAGE + 0x300):
        m.uc.mem_write(vtbl + slots[st], p('<I', st))
    for off in range(0, 0x100, 4):
        if off not in set(slots.values()):
            m.uc.mem_write(vtbl + off, p('<I', 0xDEADBEEF))
    m.uc.mem_write(this, p('<I', vtbl))

    # seed the fields this body touches
    o = ctx['off'][side]
    m.set_this(o['m_nFrame'], p('<i', inp['frame']))
    m.set_this(o['m_nFrames'], p('<i', inp['frames']))
    m.set_this(o['m_nWaveInterval'], p('<i', inp['interval']))
    m.set_this(o['m_bDelivered'], p('<B', inp['delivered']))
    m.set_this(o['m_id'], p('<i', inp['gid']))

    # the exe walks the globals inline; ours goes through the getters.
    # the array receiver is aligned to game+0x372C on both sides.
    if side == 'orig':
        m.uc.mem_write(EXE_OFF['gchitin'], p('<I', chb))
        m.uc.mem_write(chb + EXE_OFF['game_in_chitin'], p('<I', game))
    else:
        m.uc.mem_write(addrs['gchitin_ours'], p('<I', chb))
    goa = game + EXE_OFF['goa_in_game']

    m.add_stub({'name': 'CProjectile850DDC::~CProjectile850DDC',
                'kind': 'code', 'addr': STUB_PAGE + 0x100,
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + 0x200, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile850DDC::sub_88', 'kind': 'code',
                'addr': STUB_PAGE + 0x300, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'arg_masks': [0, 0, 0, 0, None],
                'default': {'ret': inp['del_rc']}})
    m.add_stub({'name': 'CProjectileSingleTarget::AIUpdate', 'kind': 'code',
                'addr': addrs['bai_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': goa}})
    return m


def _s(**kw):
    base = dict(gid=0x1234, frame=0, frames=10, interval=3, delivered=0,
                del_rc=0)
    base.update(kw)
    return base


SETS = {
    'A-deliver': _s(frame=5, frames=5, delivered=1, del_rc=0),
    'B-del-fail': _s(frame=5, frames=5, delivered=1, del_rc=7),
    'C-wave': _s(frame=0, frames=10, interval=3, delivered=0),
    'D-nowave': _s(frame=1, frames=10, interval=3, delivered=0),
    'E-expired-undelivered': _s(frame=9, frames=5, delivered=0),
}
