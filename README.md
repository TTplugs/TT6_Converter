# TT6 Converter · TT6 R1

Convert Yamaha DX7 SysEx voices to starting patches for [TT6 R1](https://github.com/TTplugs/TT6/tree/d237e053f41c4529ac2df8cd6b050e6fc97a4f46) on the S2400. Both versions use the same 32 controls in LV2 port order 3–34, including `feedback_average` (FBavg).

## Open the converter offline

[Download the repository](https://github.com/TTplugs/TT6_Converter/archive/refs/heads/main.zip), extract the ZIP and open **public/index.html** in a browser. Conversion runs locally.

1. Choose a DX7 voice or a 32-voice bank. Patch 0 is the first voice.
2. Select a patch or enable **Batch mode** for a ZIP of FXPs and a JSON manifest.
3. If you have an FXP saved by TT6 on your S2400, select it as the template to reuse its plugin ID and version.
4. Click **Convert** and download the result. Single-patch mode also exports JSON.

The converter writes the little-endian FXP layout used by the earlier converter. Each R1 program is 184 bytes with 32 float values in native parameter units. The default ID is `0x743C7CA6`. The loader on physical S2400 hardware still needs verification. Keep your existing presets and try a new slot first.

## Python CLI

Use Python 3 with the standard library. The CLI accepts Yamaha single-voice and bulk SysEx messages and raw 128-, 155- and 4096-byte payloads. Framed messages are checked for length, 7-bit data and checksum.

```sh
python dx7_to_tt6.py bank.syx --patch-index 0 --print
python dx7_to_tt6.py bank.syx --patch-index 31 --output-json last.json --output-fxp last.fxp
python dx7_to_tt6.py voice.syx --template-fxp my-tt6.fxp --output-fxp converted.fxp
```

## How voices are mapped

- The routing generator checks permutations against all 16 TT6 algorithms. It preserves which DX7 operators feed the output and minimises edits to the modulation graph. Nine of the 32 DX7 graphs have an exact feed-forward match. The others use the closest available routing under this rule.
- TT6 feeds back operator 6. The converter favours the original feedback branch when breaking ties and enables FBavg for patches with feedback. Loop placement and feedback strength can sound different.
- Ratio mode includes coarse/fine tuning, detune and transpose. Fixed-frequency oscillators are approximated at A4 (440 Hz) and then track the keyboard. Ratios are limited to TT6's 0.25–32 range.
- Carrier levels weight the shared attack, sustain, release and velocity response. Each operator has its own decay estimate from falling envelope stages. Full DX7 envelopes, pitch envelopes and keyboard scaling cannot be reproduced by these controls.
- Frequency, LFO and routing references include the Google Music Synthesizer for Android [DX7 engine](https://github.com/google/music-synthesizer-for-android/tree/master/app/src/main/jni) and the [TT6 R1 DSP](https://github.com/TTplugs/TT6/blob/d237e053f41c4529ac2df8cd6b050e6fc97a4f46/src/TT6.cpp).

## Checks

From the repository root, use Python and Node.js. The fixtures contain synthetic patch data only.

```sh
python tools/routes.py
python tests/test_conversion.py
python tests/fixtures.py test-output
node tests/web.cjs test-output
python tests/fixtures.py test-output --check
```

The tests cover raw and framed data, malformed input, tuning, carrier mapping, envelope weighting, FXP layout and byte-for-byte comparison of the web ZIP with Python. The JavaScript test uses a simulated DOM.

During R1 validation, a separate ARM64 test host decoded all 32 synthetic FXPs and connected the parameters to the released TT6 LV2 binary in QEMU. All produced finite, non-silent audio at 44.1 and 48 kHz. This checks parameter compatibility independently of the S2400 preset browser. Sound matching against a hardware DX7 has not been measured.

## Web deployment

The static interface is in `public/`. The optional Cloudflare Worker in `src/worker.js` serves the assets and a `/health` endpoint. The configured route is `tt6.83x5t.studio`. Publishing Git changes and deploying the Worker are separate operations.

## License

GPL-2.0-only.
