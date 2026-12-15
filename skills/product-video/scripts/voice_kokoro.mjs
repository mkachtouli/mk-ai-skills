// Run via voice_over.py. Keep weights and npm packages in a separate local runtime.
import {createRequire} from 'node:module';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';

const [runtime, dir] = process.argv.slice(2);
const {language, voice, cues} = JSON.parse(readFileSync(0, 'utf8'));
const local = createRequire(join(runtime, 'package.json'));
const {KokoroTTS} = local('kokoro-js');
const {env, Tensor, RawAudio} = local('@huggingface/transformers');
env.allowRemoteModels = false;
env.localModelPath = runtime + '/';
const tts = await KokoroTTS.from_pretrained('model', {dtype:'fp32', device:'cpu'});
const suite = voice === 'private-suite';
const selected = suite ? 'af_heart' : voice;
if (!Object.hasOwn(tts.voices, selected) || !/^[ab][fm]_/.test(selected)) {
  throw Error('Select private-suite or an installed English voice ID');
}
const locale = selected.startsWith('a') ? 'en-US' : 'en-GB';
if (!['en', locale].includes(language)) throw Error('Voice and locale do not match');

if (suite) {
  // Reproduce the approved timbre using the 256-value duration-indexed styles in kokoro-js 1.2.1.
  function style(name) {
    const bytes = readFileSync(join(runtime, 'node_modules/kokoro-js/voices', name + '.bin'));
    if (bytes.length !== 510 * 256 * 4) throw Error('Unexpected voice file layout');
    return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4);
  }
  const heart = style('af_heart'), nicole = style('af_nicole'), bella = style('af_bella');
  const mix = heart.map((x,i) => .36*x + .54*nicole[i] + .10*bella[i]);
  tts.generate_from_ids = async (ids, {speed}) => {
    const offset = 256 * (ids.dims.at(-1) - 2);
    if (offset < 0 || offset >= mix.length) throw Error('Split the line into shorter cues');
    const {waveform} = await tts.model({
      input_ids: ids, style: new Tensor('float32', mix.slice(offset,offset+256), [1,256]),
      speed: new Tensor('float32', [speed], [1])
    });
    return new RawAudio(waveform.data, 24000);
  };
}
for (const [i, cue] of cues.entries()) {
  const take = await tts.generate(cue.text, {voice:selected, speed:cue.speed});
  await take.save(join(dir, i+'.wav'));
}
