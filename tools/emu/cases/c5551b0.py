"""0x5551B0 CProjectile::RemoveSelf()

exe: call [vt+0x48] RemoveFromArea; ecx=[0x8CF6DC] g_pBaldurChitin;
eax=[ecx+0x1C54] (GetObjectGame inlined); ecx=[esi+0x5C] m_id;
edx zero-extends byte [0x851873] THREAD_ASYNCH; push -1/0/thread/id;
lea ecx,[eax+0x372C] (GetObjectArray inlined); call 0x59A530
CGameObjectArray::Delete; cmp al,[0x85186C] SUCCESS; equal -> mov
edx,[esi]; push 1; mov ecx,esi; call [edx] (scalar deleting dtor
vcall, slot 0); pop esi; ret.
ours (0x6CEA90): same shape -- vcall [vt+0x48]; g_pBaldurChitin from
global 0xECC284; real out-of-line GetObjectGame 0x48D420
(mov eax,[ecx+0x1C54]) and GetObjectArray 0x639200 (lea eax,[ecx+
0x372C]) where the exe inlined both field reads (no call records
either side); mov cl,[0xC58AC7] THREAD_ASYNCH; push -1/0/thread/id;
call thunk 0x40AB1E -> 0x59C2D0 Delete; cmp al,[0xC58AC0] SUCCESS;
equal -> mov eax,[esi]; push 1; mov ecx,esi; call [eax] (same slot-0
deleting-dtor vcall); pop esi; ret.

Both sides' byte globals hold 0x00 (exe .data 0x85186C/0x851873,
ours .data 0xC58AC0/0xC58AC7; src/CGameObjectArray.cpp SUCCESS =
THREAD_ASYNCH = 0), so the branch conditions and the thread argument
byte match.  arg_masks masks the thread slot to its low byte: ours
loads it with mov cl into the leftover GetObjectGame return value
(upper 24 bits carry the game pointer, compiler traffic) while the
exe zero-extends with xor edx,edx/mov dl -- the byte is the semantic
value.  Delete is stubbed at each side's own real entry (scripted
BYTE return; args compared in declaration order id/thread/obj/
timeout); the g_pBaldurChitin global is seeded to a fixture chitin
block whose +0x1C54 is the fixture game pointer, so ours' two real
accessors walk the same chain the exe inlines.
"""
from pathlib import Path

CASE = {
    'name': 'CProjectile::RemoveSelf',
    'short': 'CProjectile::RemoveSelf',
    'exe': 0x5551B0,
    'ours': 'CProjectile::RemoveSelf',
    'convention': 'thiscall',
    'this_class': 'CProjectile',
    'this_size': 0x400,
    'members': ('m_id',),
    'field_mapped': True,
    'pdb_sizeof': 402,
    'returns': 'void',
    'extra': {
        'delete': 0x59A530,
        'delete_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'gchitin': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    projvt = blk_alloc(0x100)   # projectile vtable: +0 dtor, +0x48 RemoveFromArea
    gch = blk_alloc(0x2000)     # fake CBaldurChitin: +0x1C54 pInfGame
    game = blk_alloc(0x2000)    # fake CInfGame (GetObjectArray adds 0x372C)

    if side == 'orig':
        o = {'id': 0x5C}
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        # m_id lives in the CGameObject primary base (offset 0)
        o = {'id': layout.nested_offset(pdb, 'CGameObject', ('m_id',))}

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    import struct
    pack = struct.pack
    w = lambda off, data: m.uc.mem_write(this + off, data)
    w(o['id'], pack('<I', inp['id']))
    # vtable slots must point AT the stub trampolines (a code hook fires
    # only where execution actually lands)
    m.uc.mem_write(this + 0, pack('<I', projvt))
    m.uc.mem_write(projvt + 0, pack('<I', projvt + 0))
    m.uc.mem_write(projvt + 0x48, pack('<I', projvt + 0x48))
    m.uc.mem_write(a('gchitin'), pack('<I', gch))
    m.uc.mem_write(gch + 0x1C54, pack('<I', game))

    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': projvt + 0x48, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'rets': []})
    m.add_stub({'name': 'CProjectile::scalar deleting dtor', 'kind': 'code',
                'addr': projvt + 0, 'conv': 'thiscall', 'nargs': 1,
                'pop': 4, 'rets': []})
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': a('delete'), 'conv': 'thiscall', 'nargs': 4,
                'pop': 16, 'rets': [inp['delrc']],
                'arg_masks': [None, None, 0xFF, None, None]})
    return m


SETS = {
    # SUCCESS: Delete(id, THREAD_ASYNCH, NULL, INFINITE) then delete this
    'set1-success-dtor': dict(id=0x1234, delrc=0),
    # Delete fails: dtor vcall must NOT fire
    'set2-fail-nodtor': dict(id=0x1234, delrc=1),
    # different id pins the m_id argument fetch
    'set3-id-pinned': dict(id=0x77AA11, delrc=0),
}
