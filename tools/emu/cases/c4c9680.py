"""0x4C9680 CGameSound::Marshal(pSoundObject).

exe 0x4C9680: assert pSoundObject != NULL (0x4C968D, never fires --
the NULL arg is not part of any set, c4f9590 precedent), operator
new(0xD4) 0x4C96AA with the value-init rep stosd of 0x35 dwords
(0x4C96BF) inlined after it, store *pSoundObject (0x4C96C9), then
rep movsd of the same 0x35 dwords from this+0x6E (m_soundObject,
0x4C96EF).  ours: `*pSoundObject = new CAreaFileSoundObject` (the
ctor's memset(this,0,212) is the same zero-init; FileFormat.h
static offsets make the object 0xD4 in both images) + memcpy of
sizeof(CAreaFileSoundObject) from &m_soundObject.

So the observable contract is: *pSoundObject written exactly once
with the fresh block, the block fully zeroed, then all 0xD4 bytes
of m_soundObject copied into it.  The operator new stub (exe
0x7FC95B / ours map-named ??2@YAPAXI@Z, cdecl pop 4) returns one
shared preseeded heap block per side, seeded 0xCC so the zero-init
must demonstrably overwrite it; the copy is compared byte-for-byte
through the final state, so the sets vary the m_soundObject seed
pattern (including 0xFF everywhere and boundary values in the
fields the loader cares about).

sizeof(CAreaFileSoundObject) = 0x94 + 0x40 = 0xD4 both images (exe
new size 0xD4 / rep count 0x35; ours header pins the same layout).

Returns 'void' -- `void Marshal(CAreaFileSoundObject**)`
(src/CGameSound.h); exe `ret 4` (0x4C96F4), EAX not part of the
contract.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CGameSound::Marshal',
    'short': 'CGameSound::Marshal',
    'exe': 0x4C9680,
    'ours': 'CGameSound::Marshal',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1B8,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'nw_orig': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),   # operator new
        'memcpyiat_ours': ('import', 'memcpy'),
        'memsetiat_ours': ('import', 'memset'),
    },
}

SO_SIZE = 0xD4


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    # exe frozen m_soundObject +0x6E; ours resolved live from the PDB.
    if side == 'orig':
        off_so = 0x6E
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_so = layout.our_offsets(pdb, 'CGameSound')['m_soundObject'][0]

    this = blk_alloc(0x1B8)
    argp = blk_alloc(4)
    out = blk_alloc(SO_SIZE)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pSoundObject', argp, 4, 'ref')])
    m.set_arg('pSoundObject', 0, struct.pack('<I', out))

    seed = bytes([inp['seed'] & 0xFF]) * SO_SIZE
    m.uc.mem_write(this + off_so, seed)

    # the fresh allocation: 0xCC-filled so both the zero-init and the
    # copy must overwrite every byte for the state to come out equal.
    block = m.preseed_heap(SO_SIZE, b'\xCC' * SO_SIZE, 0)

    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': addrs['nw_' + side], 'conv': 'cdecl',
                'nargs': 1, 'pop': 0, 'default': {'ret': block}})  # cdecl: exe pops (0x4c96b1 add esp,4)
    if side == 'ours':
        # our rebuild imports memset (the new'd object's ctor memset) and
        # memcpy through IAT thunks (jmp dword ptr [slot], 0xbc9499 shape);
        # vanilla inlines rep stosd (0x4c96bf) + rep movsd (0x4c96e3).
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m


SETS = {
    # typical field pattern
    'set1-typical': dict(seed=0xA7),
    # all-ones: proves the zero-init + copy cover every byte
    'set2-ff': dict(seed=0xFF),
    # all-zero m_soundObject: copy of a zeroed source over a zeroed block
    'set3-zero': dict(seed=0x00),
    # alternate low-bit pattern (0x55 / 0xAA walker coverage)
    'set4-stripes': dict(seed=0x55),
}
