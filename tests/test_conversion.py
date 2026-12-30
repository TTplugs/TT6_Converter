"""Synthetic fixtures only. Run with python tests/test_conversion.py."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import struct
import sys
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import dx7_to_tt6 as conv
from routes import DX, TT, best_route, FB


def wrap(payload, fmt):
    n = len(payload)
    return bytes([240, 67, 0, fmt, n >> 7, n & 127]) + payload + bytes([-sum(payload) & 127, 247])


def patch(i, packed):
    voice = bytearray()
    for op in range(6, 0, -1):
        coarse = (op + i) % 8
        level = 99 - (op + i) % 6 * 4
        detune = 7 + (op % 3) - 1
        voice.extend([95, 73, 52, 75, 99, 82, 71, 0, 0, 0, 0])
        if packed:
            voice.extend([0, detune << 3, 12, level, coarse << 1, i])
        else:
            voice.extend([0, 0, 0, 0, 3, level, 0, coarse, i, detune])
    voice.extend([99]*4 + [50]*4 + [i, i % 8])
    if packed:
        voice.extend([44, 0, 21, 0, 48])
    else:
        voice.extend([0, 44, 0, 21, 0, 0, 0, 3])
    voice.extend([24])
    voice.extend(f"TEST{i:02}".ljust(10).encode())
    assert len(voice) == (128 if packed else 155)
    return bytes(voice)


BANK = wrap(b"".join(patch(i, True) for i in range(32)), 9)
SINGLE = wrap(patch(31, False), 0)


class Tests(unittest.TestCase):
    def test_r1_layout(self):
        self.assertEqual(len(conv.TT6_SYMBOLS), 32)
        self.assertEqual(conv.TT6_SYMBOLS[-2:], ["vel_amount", "feedback_average"])
        with TemporaryDirectory() as tmp:
            fxp = Path(tmp) / "single.fxp"
            values = conv.build_tt6_params(conv.extract_voices(SINGLE)[0])[0]
            conv.write_fxp(fxp, 123, 2, "TEST", values)
            data = fxp.read_bytes()
            self.assertEqual(len(data), 184)
            self.assertEqual(conv.read_fxp_header(fxp), dict(
                chunk_size=176, version=1, fx_id=123, fx_version=2, num_params=32))
            self.assertEqual(struct.unpack_from("<f", data, 180)[0], 1)

    def test_graphs(self):
        for i, (algo, order, carriers) in enumerate(conv.ROUTES):
            self.assertEqual((algo, order, carriers), best_route(DX[i], FB[i]))
            self.assertEqual(set(order[int(k)-1] for k in TT[algo][0]), set(carriers))
            self.assertEqual(sorted(order), list("123456"))
        self.assertEqual([conv.ROUTES[i][0] for i in (2, 4, 21, 23, 28, 31)], [1, 2, 4, 5, 7, 10])

    def test_formats(self):
        voices = conv.extract_voices(BANK)
        self.assertEqual(len(voices), 32)
        self.assertEqual(conv.extract_voices(BANK[6:-2]), voices)
        self.assertEqual(conv.extract_voices(SINGLE + BANK), [voices[31]] + voices)
        for i, voice in enumerate(voices):
            self.assertEqual(voice, conv.parse_unpacked_voice(patch(i, False)))
            self.assertEqual(voice, conv.extract_voices(patch(i, True))[0])
            params, symbols = conv.build_tt6_params(voice)
            self.assertEqual(len(params), 32)
            self.assertEqual(list(symbols.values()), params)
            self.assertEqual(symbols["feedback_average"], float(i % 8 != 0))

    def test_invalid(self):
        for raw in [SINGLE[:-1], SINGLE[:1] + b"\x41" + SINGLE[2:],
                    SINGLE[:-2] + bytes([SINGLE[-2] ^ 1, 247]), BANK[:-3] + BANK[-2:],
                    BANK + SINGLE[:-1], bytes(127), bytes(129), bytes(154), bytes(156),
                    bytes(4095), bytes(4097)]:
            with self.assertRaises(ValueError):
                conv.extract_voices(raw)

    def test_pitch_and_envelope(self):
        voice = conv.extract_voices(SINGLE)[0]
        op = voice.ops[0]
        op.coarse, op.fine, op.detune = 0, 99, 7
        self.assertAlmostEqual(conv.op_ratio_from_dx7(op), .995)
        self.assertAlmostEqual(conv.op_ratio_from_dx7(op, 36), 1.99)
        op.mode, op.coarse, op.fine = 1, 7, 0
        self.assertAlmostEqual(conv.op_ratio_from_dx7(op), 1000 / 440)
        voice.algorithm = 4
        for op in voice.ops[1::2]:
            op.r1, op.l3, op.r4 = 0, 99, 0
        a = conv.build_tt6_params(voice)[0]
        for op in voice.ops[1::2]:
            op.r1, op.l3, op.r4 = 99, 0, 99
        self.assertEqual(a[19:22], conv.build_tt6_params(voice)[0][19:22])


def check_web(folder):
    with zipfile.ZipFile(folder / "batch.zip") as z:
        manifest = json.loads(z.read("TT6_BATCH_manifest.json"))
        assert manifest["extracted_patches"] == 32 and z.testzip() is None
        for i, voice in enumerate(conv.extract_voices(BANK)):
            data = z.read(manifest["patches"][i]["fxp_file"])
            path = folder / f"{i}.fxp"
            params = conv.build_tt6_params(voice)[0]
            conv.write_fxp(path, 0x743C7CA6, 1, voice.name, params)
            assert path.read_bytes() == data and len(data) == 184
            assert struct.unpack_from("<I", data, 24)[0] == 32
        assert (folder / "single.fxp").read_bytes() == (folder / "31.fxp").read_bytes()


if __name__ == "__main__":
    unittest.main()
