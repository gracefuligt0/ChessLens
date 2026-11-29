import unittest,tempfile,wave
from pathlib import Path
from unittest.mock import patch
from core import ASSETS
from celebrations import brilliant_sound_path,caro_sound_path,import_custom_sound,SOUND_NAMES

class BundledVoiceTests(unittest.TestCase):
    def test_fresh_install_uses_bundled_clips_without_local_files(self):
        with tempfile.TemporaryDirectory() as folder,patch('celebrations.DATA',Path(folder)):
            self.assertEqual(brilliant_sound_path('witty'),ASSETS/'sounds/brilliant.wav')
            self.assertEqual(brilliant_sound_path('custom'),ASSETS/'sounds/brilliant.wav')
            self.assertEqual(caro_sound_path(),ASSETS/'sounds/caro-kann.wav')
            self.assertIn('witty',SOUND_NAMES)
    def test_custom_recordings_still_override_the_bundled_clips(self):
        with tempfile.TemporaryDirectory() as folder,patch('celebrations.DATA',Path(folder)):
            brilliant=import_custom_sound(ASSETS/'sounds/chime.wav')
            caro=import_custom_sound(ASSETS/'sounds/chime.wav','caro-kann.wav')
            self.assertEqual(brilliant_sound_path('custom'),brilliant)
            self.assertEqual(caro_sound_path(),caro)
            self.assertEqual(brilliant_sound_path('chime'),ASSETS/'sounds/chime.wav')
    def test_both_voice_assets_are_short_valid_pcm_wavs(self):
        for name in ['brilliant','caro-kann']:
            with wave.open(str(ASSETS/'sounds'/f'{name}.wav')) as sound:
                self.assertEqual(sound.getsampwidth(),2)
                self.assertEqual(sound.getnchannels(),1)
                self.assertTrue(.1<sound.getnframes()/sound.getframerate()<5)

if __name__=='__main__':unittest.main()
