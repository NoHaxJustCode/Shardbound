import struct
import unittest
import zlib

import numpy as np
import make_cobble as m


def chunks(payload):
    assert payload[:8] == b'\x89PNG\r\n\x1a\n'
    result = {}
    index = 8
    while index < len(payload):
        size, typ = struct.unpack_from('!I4s', payload, index)
        data = payload[index+8:index+8+size]
        crc = struct.unpack_from('!I', payload, index+8+size)[0]
        assert zlib.crc32(typ + data) & 0xffffffff == crc
        result[typ] = data
        index += 12 + size
    return result


class CobbleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d, cls.n, cls.orm, cls.h = m.make_maps(128)

    def test_dimensions_and_channels(self):
        for texture in (self.d,self.n,self.orm):
            self.assertEqual(texture.shape, (128,128,3))
            self.assertEqual(texture.dtype, np.uint8)
        self.assertEqual(self.h.shape, (128,128))
        self.assertEqual(self.h.dtype, np.uint16)
        self.assertTrue(np.all(self.orm[...,2] == 0))
        self.assertGreater(np.ptp(self.orm[...,0]), 60)
        self.assertGreater(np.ptp(self.orm[...,1]), 35)
        self.assertGreater(np.ptp(self.h), 30000)
        self.assertGreater(np.unique(self.d.reshape(-1,3),axis=0).shape[0], 1000)

    def test_exact_determinism_and_seed(self):
        again = m.make_maps(128)
        for base, duplicate in zip((self.d,self.n,self.orm,self.h),again):
            np.testing.assert_array_equal(base, duplicate)
        different = m.make_maps(128,m.SEED+1)
        self.assertFalse(np.array_equal(self.h,different[3]))

    def test_continuous_periodicity_both_axes(self):
        rng = np.random.default_rng(721)
        u = rng.random((1,64))
        v = rng.random((63,1))
        p = m.make_parameters(m.SEED)
        a = m.surface_fields(u,v,p)
        b = m.surface_fields(u + 1,v,p)
        c = m.surface_fields(u,v - 1,p)
        for ref,b_,c_ in zip(a,b,c):
            np.testing.assert_allclose(ref,b_,atol=3e-5,rtol=1e-5)
            np.testing.assert_allclose(ref,c_,atol=3e-5,rtol=1e-5)

    def test_normal_unit_and_matches_quantized_height(self):
        decoded = self.n.astype(np.float32) / 127.5 - 1
        self.assertTrue(np.all(decoded[...,2] > 0))
        self.assertLess(np.max(np.abs(np.linalg.norm(decoded,axis=-1) - 1)), 0.008)
        regenerated = m.tangent_normal(self.h.astype(np.float32)/65535)
        self.assertLessEqual(np.max(np.abs(regenerated.astype(int)-self.n.astype(int))), 1)

    def test_directx_y_down_sign(self):
        coordinates = (np.arange(64,dtype=np.float32)+0.5)/64
        ramp = np.tile(0.5 + 0.3*np.sin(coordinates[:,None]*2*np.pi),(1,64))
        normal = m.tangent_normal(ramp).astype(float)/127.5-1
        self.assertLess(normal[0,0,1], 0)  # positive height gradient down, normal points up
        self.assertGreater(normal[32,0,1], 0)
        self.assertLess(np.max(np.abs(normal[...,0])), 0.005)

    def test_mortar_has_ao_and_roughness(self):
        mortar = self.h < 0.16*65535
        tops = self.h > 0.65*65535
        self.assertGreater(np.count_nonzero(mortar), 100)
        self.assertGreater(np.count_nonzero(tops), 1000)
        self.assertLess(np.mean(self.orm[...,0][mortar]),np.mean(self.orm[...,0][tops])-50)
        self.assertGreater(np.mean(self.orm[...,1][mortar]),np.mean(self.orm[...,1][tops])+20)

    def test_png_exact_values_and_colourspace(self):
        d = np.array([[[237,13,201],[11,55,255]]],dtype=np.uint8)
        for srgb in (False,True):
            c = chunks(m.png_bytes(d,srgb=srgb))
            self.assertEqual(b'sRGB' in c,srgb)
            self.assertEqual(struct.unpack('!IIBBBBB',c[b'IHDR']),(2,1,8,2,0,0,0))
            self.assertEqual(zlib.decompress(c[b'IDAT']), b'\x00'+d.tobytes())
        h = np.array([[1,256,65535]],dtype=np.uint16)
        c = chunks(m.png_bytes(h))
        self.assertEqual(struct.unpack('!IIBBBBB',c[b'IHDR']),(3,1,16,0,0,0,0))
        self.assertEqual(zlib.decompress(c[b'IDAT']),b'\x00\x00\x01\x01\x00\xff\xff')
        self.assertNotIn(b'sRGB',c)
        with self.assertRaises(ValueError):
            m.png_bytes(h,srgb=True)

    def test_bad_resolution(self):
        for size in (32,96,257):
            with self.assertRaises(ValueError):
                m.make_maps(size)


if __name__ == "__main__":
    unittest.main()
