# Voice-over for a locked product edit

Accept natural language or parameters. For example, use `voice_over=on language=en-US voice=private-suite music=keep`, `language=fr-FR voice=Thomas` or `language=ar-MA voice="warm female" tone=intimate`. A request for narration enables it. Keep it optional for other jobs. A request for a script or voice samples alone ends there.

## Choose the voice and language

- Take the requested spoken language, region, voice ID or description, tone, pace, supplied script and music choice from the user. The chat language can differ from the audience language. Use the approved version when asked for the same voice. If unspecified, match the existing titles and audience and state the choice. If unclear or the user wants to choose, offer two or three available voices for that locale with the same short line as a sample. Avoid silently swapping genders, locales or dialects. Moroccan Darija requires matching speech and a native phrasing check. Standard Arabic is a different option.
- `kokoro` runs offline with a prepared Node runtime. Use `private-suite` for the approved soft, warm US female sound (36% Heart, 54% Nicole, 10% Bella at 0.89 speed). Other English options include `af_heart`, `am_michael` and British `bf_emma`. Check installed IDs in the runtime's `node_modules/kokoro-js/voices`. The blend uses the kokoro-js 1.2.1 layout. Reuse a local runtime with this version and `@huggingface/transformers` installed, plus the FP32 files from [Kokoro ONNX](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX) under `model/` (`config.json`, `tokenizer.json`, `tokenizer_config.json`, `onnx/model.onnx`). Set `KOKORO_RUNTIME` to the directory containing both `node_modules` and `model`. Keep models outside the skill. Look for a previous project runtime before downloading anything.
- `say` uses local macOS voices. Check `say -v '?'` for names and locales, e.g. Thomas for fr-FR or Majed for ar. Audition pronunciation and timbre. If a voice is missing, silent or unsuitable, offer alternatives before switching.
- `files` accepts recorded or separately synthesized takes in any language. Set `voice` to the selected name and add `"file":"take1.wav"` per cue relative to the plan. Use one take per cue at native speed. Confirm that the recording matches the text and dialect. For hosted synthesis check support, quote and authorization before spending or sharing material. Keep local jobs local.

## Spot the shots before speaking

1. Start from the approved master without narration, keeping original music and effects. If only a narrated mix exists, look for the clean master or aligned stems before replacing speech. Never stack two narrators. For new edits lock the cut first. Do not alter picture, overlays or duration to fit speech.
2. Listen at normal speed and inspect the cut. Mark scene changes, musical phrases, strong transients, page turns, switch clicks and logo holds. Place each phrase on its visual subject. Leave gaps for key sounds and the final music release. Match the rhythm without forcing a word on every beat. Translate for natural speech, preserve verified claims and units and check brand pronunciation. Keep approved copy unchanged unless edits are authorized.
3. Write a UTF-8 JSON plan. Times are seconds on the actual edit. Each start is the intended speech onset and end is a hard limit. Exclude protected moments from these windows. Adapt the example to each cut.

```json
{
  "engine":"kokoro", "language":"en-US", "voice":"private-suite",
  "bed_db":-4, "duck_db":-8,
  "cues":[
    {"start":0.50,"end":3.55,"text":"In daylight, brushed brass catches the sun."},
    {"start":5.15,"end":6.40,"speed":0.91,"text":"With a touch..."},
    {"start":7.43,"end":10.04,"text":"Light spills through a lattice of stars,"},
    {"start":11.20,"end":14.45,"speed":0.88,"text":"bathing the room in a soft amber glow."}
  ]
}
```

Run from the skill directory with Python 3.9+ and FFmpeg on PATH or set `FFMPEG_BINARY`.

```sh
python3 scripts/voice_over.py approved.mp4 plan.json new-delivery
```

The helper expects a short, zero-based, MP4-compatible edit. It uses the first audio track or works with a silent video. Supply `--bed aligned-music-and-effects.wav` to replace the track. Use `"music":"off"` to mute the complete original soundtrack. Provide a separate effects-only stem via `--bed` to retain effects in this case. Preserve track alignment and length. `bed_db` sets the overall soundtrack gain and `duck_db` adds attenuation during measured speech with smooth attack and release. Adjust after listening. A plan or cue may set `speed` between 0.75 and 1.25 for synthesis. Prefer small changes. On overflow shorten authorized copy or retake within the same shot. Never clip a line.

## Review and handoff

Check `review.json` against shot markers and listen through the encoded `video.mp4`, including on a mono fold-down. Check starts, endings, spoken meaning, breaths, click clearance, ducking and music recovery. The script checks video packet hashes, timestamps, decoding and duration. It cannot assess meaning or musical taste. Check the final mix with FFmpeg `-af ebur128=peak=true`, aiming around −16 LUFS and below −1 dBTP for this web preset. Rebalance if needed. Deliver the new video, optionally the aligned `voice.wav` and `captions.srt`, and report language, voice, duration and any spend or limitations. Keep the source and earlier versions.
