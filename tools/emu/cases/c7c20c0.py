"""Case 0x7C20C0 -- CSoundProperties::CSoundProperties().

Exe disasm 0x7C20C0-0x7C20D2:
  eax = ecx
  ecx = 0
  mov [eax],ecx ; +4 ; +8 ; +0xC ; +0x10
  ret
Five DWORD zero stores over the 0x14-byte object, returns this in EAX.
Ours src/CSoundProperties.cpp:29 initializes m_pSoundBuffer,
m_pKsPropertySet, m_dwEAXProperties, m_nMode and m_nPreset to 0; all
five offsets resolved live from the build PDB. Two sets: a zeroed block
and a 0xAA-poisoned block re-snapshotted as this_init so any unwritten
field shows up in final state. returns 'ptr' compares EAX=this.
"""
CASE = {
    'name': 'CSoundProperties::CSoundProperties',
    'short': 'CSoundProperties::CSoundProperties',
    'exe': 0x7C20C0,
    'ours': '??0CSoundProperties@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': 'CSoundProperties',
    'this_size': 0x14,
    'members': ('m_pSoundBuffer', 'm_pKsPropertySet', 'm_dwEAXProperties',
                'm_nMode', 'm_nPreset'),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    if inp['poison']:
        m.uc.mem_write(this, b'\xAA' * size)
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'fresh-zero': dict(poison=0),
    'poison-aa': dict(poison=1),
}
