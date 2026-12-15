"""Run with unittest discovery. Set FFMPEG_BINARY if FFmpeg is outside PATH."""
import array
import importlib.util
import json
import math
import os
import shutil
import tempfile
import unittest
from pathlib import Path

spec = importlib.util.spec_from_file_location('vo', Path(__file__).resolve().parents[1]/'scripts/voice_over.py')
vo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vo)
ff = os.getenv('FFMPEG_BINARY') or shutil.which('ffmpeg')


def plan():
    return dict(engine='files', voice='recorded', language='fr-FR',
                cues=[dict(start=.5, end=1.4, text='Lumière', file='take.wav')])


class VoiceTests(unittest.TestCase):
    def test_timing_and_locale(self):
        for start, end in [(-1,1), (1,1), (1,3), (0,float('nan'))]:
            data = plan()
            data['cues'][0].update(start=start, end=end)
            with self.assertRaises(ValueError):
                vo.validate(data,2)
        data = plan()
        data['cues'] *= 2
        with self.assertRaisesRegex(ValueError, 'overlapping'):
            vo.validate(data,2)
        with self.assertRaisesRegex(ValueError, 'matching'):
            vo.validate(dict(plan(),engine='kokoro'),2)
        self.assertEqual(vo.timestamp(59.9999), '00:01:00,000')


@unittest.skipUnless(ff, 'Requires FFmpeg')
class DeliveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.video = self.root/'in.mp4'
        self.dest = self.root/'delivery'
        vo.run(ff,'-v','error','-f','lavfi','-i','color=black:s=96x64:d=2:r=24',
               '-f','lavfi','-i','sine=f=250:d=2','-c:v','libx264','-c:a','aac',self.video)
        vo.run(ff,'-v','error','-f','lavfi','-i','sine=f=1000:d=0.65',
               '-af','adelay=240,apad=pad_dur=0.4',self.root/'take.wav')

    def deliver(self, data):
        script = self.root/'script.json'
        script.write_text(json.dumps(data))
        return vo.render(self.video,script,self.dest,ff)

    def test_real_mix(self):
        report = self.deliver(plan())
        self.assertTrue(report['picture_verified'])
        self.assertAlmostEqual(report['speech'][0][1],1.15,delta=.02)
        self.assertIn('00:00:00,500', (self.dest/'captions.srt').read_text())
        def level(name, hz, start):
            raw = vo.run(ff,'-v','error','-i',self.dest/name,'-vn','-ac','1',
                         '-ar','8000','-f','s16le','-')
            samples = array.array('h',raw)[start:start+800]
            return abs(sum(x*math.cos(2*math.pi*i*hz/8000) for i,x in enumerate(samples))) + abs(
                sum(x*math.sin(2*math.pi*i*hz/8000) for i,x in enumerate(samples)))
        self.assertGreater(level('voice.wav',1000,4400),10000)
        self.assertEqual(level('voice.wav',1000,1600),0)
        self.assertLess(level('video.mp4',250,5600),.6*level('video.mp4',250,13600))
        with self.assertRaisesRegex(ValueError,'fresh'):
            self.deliver(plan())

    def test_overflow_and_no_bed(self):
        data = plan()
        data['cues'][0]['end'] = .7
        with self.assertRaisesRegex(ValueError,'retake'):
            self.deliver(data)
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.deliver(dict(plan(), music='off'))['bed'])


if __name__ == '__main__':
    unittest.main()
