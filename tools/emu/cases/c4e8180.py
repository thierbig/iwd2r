"""0x4E8180 CItem::~CItem: the counts, both sounds, and the item file handed back.

The sounds' destructor and the resource manager are stand-ins.  What the dead
object keeps is not compared (the resource helper of ours is a base class).
"""
import sequence

FN = sequence.functions(
    dtor=(0x4E8180, '??1CItem@@UAE@XZ'), sound=(0x7A8E20, '??1CSound@@UAE@XZ'),
    CancelRequest=(0x77E370, '?CancelRequest@CRes@@QAEHXZ'),
    Release=(0x787CE0, '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'))
FN.update({'chitin_orig': 0x8CF6D8, 'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A')})
CASE = {'name': 'CItem::~CItem', 'short': '~CItem', 'exe': 0x4E8180, 'ours': FN['dtor_ours'], 'convention': 'thiscall',
        'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    obj, chitin, res = q.block(0x400), q.block(0x4000), q.block(0x60)
    q.poke(addrs['chitin_' + side], chitin)
    q.named.update({chitin + q.at(0x542, 'CChitin', 'cDimm'): 'cDimm', res: 'item file'})
    for i in range(2):
        q.named[obj + 0x24 + 0x64 * i] = f'sound {i}'
    q.poke(obj + 4, inp['requested'], res if inp['file'] else 0)
    q.m.uc.mem_write(obj + 0xC, inp['name'].ljust(8, b'\0'))
    q.stub('sound', 'thiscall', 0, lambda a: (0, [q.name(a[0])]))
    q.stub('CancelRequest', 'thiscall', 0, lambda a: (1, [q.name(a[0])]))
    q.stub('Release', 'thiscall', 1, lambda a: (1, [q.name(a[0]), q.name(a[1])]))
    q.call('dtor', obj)
    q.see('file', lambda: [q.u32(obj + 4), q.u32(obj + 8)])
    return q.done()


SETS = {
    'requested': {'requested': 1, 'file': 1, 'name': b'00SWDL01'},
    'released': {'requested': 0, 'file': 1, 'name': b'A'},
    'no name': {'requested': 1, 'file': 1, 'name': b''},
    'no file': {'requested': 0, 'file': 0, 'name': b'POTN52'},
    'nothing': {'requested': 0, 'file': 0, 'name': b''},
}
