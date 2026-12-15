"""Fit narration to shot windows and mix it over a locked, zero-based product edit."""
import argparse
import json
import math
import os
import re
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path


def run(*cmd, data=None):
    result = subprocess.run(cmd, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors='replace')[-1200:])
    return result.stdout


def picture(ff, movie):
    # Compare encoded packets with rational presentation times even if MP4 changed time base.
    info = run(ff, '-v', 'error', '-i', movie, '-map', '0:v:0', '-c', 'copy',
               '-f', 'framehash', '-hash', 'sha256', '-').decode()
    tb = Fraction(re.search(r'#tb 0: (\S+)', info)[1])
    packets = []
    for line in info.splitlines():
        if not line.startswith('#'):
            _, _, pts, dur, _, digest = line.split(',')
            packets.append((int(pts)*tb, int(dur)*tb, digest.strip()))
    if not packets or min(p[0] for p in packets) != 0 or any(p[1] <= 0 for p in packets):
        raise ValueError('Use a zero-based video with known frame durations')
    return packets, float(max(t+d for t,d,_ in packets))


def validate(plan, duration):
    lang, voice, mode = plan['language'], plan['voice'], plan['engine']
    if not re.fullmatch(r'[a-z]{2,3}(-[A-Z0-9]{2,3})?', lang) or not voice.strip():
        raise ValueError('Choose a language and voice')
    if mode not in ('kokoro', 'say', 'files') or not plan['cues']:
        raise ValueError('Choose kokoro, say or files and supply at least one cue')
    if mode == 'kokoro' and lang not in ('en', 'en-US', 'en-GB'):
        raise ValueError('Use a matching system voice or recordings for this language')
    if not -30 <= plan.get('duck_db', -8) <= 0 or not -40 <= plan.get('bed_db', -4) <= 0:
        raise ValueError('Use duck_db in [-30, 0] and bed_db in [-40, 0]')
    end = 0
    for i, c in enumerate(plan['cues'], 1):
        if not end <= c['start'] < c['end'] <= duration or not c['text'].strip():
            raise ValueError(f'Cue {i} is empty, overlapping, unordered or outside the video')
        c.setdefault('speed', plan.get('speed', .89 if mode == 'kokoro' and voice == 'private-suite' else 1))
        if not .75 <= c['speed'] <= 1.25 or (mode == 'files' and c['speed'] != 1):
            raise ValueError(f'Check cue {i} speed. Recorded takes use 1.0')
        end = c['end']


def synthesize(plan, runtime, folder, base):
    cues = plan['cues']
    if plan['engine'] == 'files':
        return [(base / c['file']).resolve(strict=True) for c in cues]
    takes = [folder / f'{i}.wav' for i in range(len(cues))]
    if plan['engine'] == 'kokoro':
        if not runtime:
            raise ValueError('Set KOKORO_RUNTIME or --runtime to the local model directory')
        run('node', Path(__file__).with_name('voice_kokoro.mjs'), Path(runtime).resolve(),
            folder, data=json.dumps(plan).encode())
    else:
        voice = plan['voice']
        voices = re.findall(r'^(.+?)\s+([a-z]{2,3}_[A-Z0-9]+)\s+#', run('say','-v','?').decode(), re.M)
        locales = {lang.replace('_','-') for v,lang in voices if v == voice}
        if not any(plan['language'] in (loc,loc.split('-')[0]) for loc in locales):
            raise ValueError('No matching installed voice and locale. Check say -v "?"')
        for c, path in zip(cues, takes):
            run('say', '-v', voice, '-r', str(round(165*c['speed'])), '-o', path,
                '--data-format=LEI16@24000', '-f', '-', data=c['text'].encode())
    return takes


def timestamp(t):
    s, ms = divmod(round(t*1000), 1000)
    return f'{s//3600:02}:{s//60%60:02}:{s%60:02},{ms:03}'


def prepare(ff, path, cue, index, folder):
    # Strip only boundary silence. Preserve pauses within phrases and reject overruns.
    def analyze(source):
        args = [ff, '-hide_banner', '-nostats', '-i', source, '-vn', '-af',
                'silencedetect=n=-54dB:d=0.04,ebur128=peak=true', '-f', 'null', '-']
        return subprocess.run(args, stderr=subprocess.PIPE, check=True).stderr.decode()
    wav = folder / f'line{index}.wav'
    run(ff, '-v', 'error', '-i', path, '-vn', '-ar', '48000', '-ac', '1', '-c:a', 'pcm_s24le', wav)
    if wav.stat().st_size < 1024:
        raise ValueError(f'Cue {index} produced no audio. Verify local voice access or supply a recording')
    log = analyze(wav)
    length = len(run(ff,'-v','error','-i',wav,'-f','s16le','-')) / 96000
    silent = [(float(a),float(b)) for a,b in re.findall(
        r'silence_start: ([\d.]+).*?silence_end: ([\d.]+)',log,re.S)]
    left = silent[0][1] if silent and silent[0][0] < .002 else 0
    right = silent[-1][0] if silent and silent[-1][1] >= length-.002 else length
    active = right-left
    if active < .08:
        raise ValueError(f'Cue {index} has no usable speech')
    if active > cue['end'] - cue['start']:
        raise ValueError(f'Cue {index} needs {active:.3f}s. Shorten or retake it before mixing')
    lufs = re.findall(r'I:\s+(-?[\d.]+) LUFS', log)
    if not lufs or float(lufs[-1]) < -50:
        raise ValueError(f'Cue {index} is too quiet')
    gain = min(18, -17 - float(lufs[-1]))
    pad = min(.045, left, cue['start'])
    tail = min(.06, length-right, cue['end']-cue['start']-active)
    chain = (f'atrim=start={left-pad}:end={right+tail},asetpts=PTS-STARTPTS,'
             f'highpass=f=72,volume={gain}dB,acompressor=threshold=0.16:ratio=2.3:attack=5:release=110,'
             f'adelay={round((cue["start"]-pad)*48000)}S:all=1')
    return wav, chain, cue['start']+active


def render(video, script, output, ff, runtime=None, bed=None):
    plan = json.loads(script.read_text(encoding='utf8'))
    packets, duration = picture(ff, video)
    validate(plan, duration)
    if output.exists() or output.is_symlink():
        raise ValueError('Choose a fresh output directory')
    if bed is None and plan.get('music', 'keep') not in ('keep','off'):
        raise ValueError('Use music=keep, off or supply an aligned --bed')
    if bed is None and plan.get('music') != 'off':
        info = subprocess.run([ff,'-hide_banner','-i',video], stderr=subprocess.PIPE).stderr
        if b'Audio:' in info:
            bed = video
    output.parent.mkdir(parents=True,exist_ok=True)
    samples = round(duration * 48000)
    limits = ['-t', str(duration), '-fs', str(6*samples + 65536)]
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        folder = Path(tmp)
        result = folder / 'delivery'
        result.mkdir()
        sources = synthesize(plan, runtime, folder, script.parent)
        args = [ff, '-v','error','-nostdin']
        filters, labels, captions, times = [], [], [], []
        envelope = '0'
        for i, (source, cue) in enumerate(zip(sources, plan['cues'])):
            wav, chain, end = prepare(ff, source, cue, i+1, folder)
            args += ['-i',wav]
            filters.append(f'[{i}:a]{chain}[v{i}]')
            labels.append(f'[v{i}]')
            start = cue['start']
            times.append([start, round(end,3)])
            captions.append(f"{i+1}\n{timestamp(start)} --> {timestamp(end)}\n{cue['text'].strip()}\n")
            # Reach full attenuation at speech onset and release into gaps, never stack dips.
            fade = f'clip(min(1+(t-{start})/0.15,1+({end}-t)/0.32),0,1)'
            envelope = f'max({envelope},{fade})'
        filters.append(''.join(labels)+f'amix=inputs={len(labels)}:normalize=0,apad=whole_len={samples},atrim=end_sample={samples},asetpts=N/SR/TB,asplit[dry][vo]')
        filters.append('[vo]pan=stereo|c0=c0|c1=c0[speech]')
        mix = '[speech]'
        if bed:
            args += ['-i', bed]
            depth = plan.get('duck_db', -8)
            level = plan.get('bed_db', -4)
            filters.append(f'[{len(labels)}:a:0]aresample=48000:first_pts=0,asetnsamples=n=480,'
                           f"volume='pow(10,({level}+{depth}*({envelope}))/20)':eval=frame[bed]")
            mix += '[bed]amix=inputs=2:duration=first:normalize=0'
        else:
            mix += 'anull'
        filters.append(mix+',volume=2dB,alimiter=limit=0.79:level=false:latency=1[mixed]')
        run(*args, '-filter_complex',';'.join(filters), '-map','[dry]', *limits, '-c:a','pcm_s24le',
            result/'voice.wav','-map','[mixed]', *limits,'-ar','48000','-ac','2','-c:a','pcm_s24le',folder/'mix.wav')
        movie = result/'video.mp4'
        lang = plan['language'].split('-')[0]
        iso = {'en':'eng','fr':'fra','ar':'ara','es':'spa','de':'deu','it':'ita','pt':'por'}.get(lang,'und')
        run(ff,'-v','error','-i',video,'-i',folder/'mix.wav','-map','0:v:0','-map','1:a:0',
            '-c:v','copy','-c:a','aac','-b:a','288k','-metadata:s:a:0',f'language={iso}',
            '-movflags','+faststart',movie)
        if picture(ff,movie)[0] != packets:
            raise ValueError('Video packet or timestamp mismatch')
        run(ff,'-v','error','-xerror','-i',movie,'-map','0:v:0','-map','0:a:0','-f','null','-')
        audio = run(ff,'-v','error','-i',movie,'-vn','-ar','16000','-ac','1','-f','s16le','-')
        if abs(len(audio)/32000 - duration) > .05:
            raise ValueError('Audio duration mismatch')
        (result/'captions.srt').write_text('\n'.join(captions), encoding='utf8')
        report = dict(language=plan['language'],voice=plan['voice'],engine=plan['engine'],
                      seconds=duration, speech=times, bed=bool(bed), picture_verified=True)
        (result/'review.json').write_text(json.dumps(report, indent=2)+'\n')
        result.rename(output)
        return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('script', type=Path, help='UTF-8 cue plan in JSON')
    parser.add_argument('output', type=Path, help='New directory for the verified files')
    parser.add_argument('--ffmpeg', dest='ff', default=os.getenv('FFMPEG_BINARY','ffmpeg'))
    parser.add_argument('--runtime', default=os.getenv('KOKORO_RUNTIME'))
    parser.add_argument('--bed', type=Path, help='Override original audio with aligned music and effects')
    try:
        print(json.dumps(render(**vars(parser.parse_args())), indent=2))
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
