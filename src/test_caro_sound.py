import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import chess
from PySide6.QtWidgets import QApplication,QDialog,QCheckBox
from PySide6.QtCore import QSettings
from celebrations import CaroKannCelebration,is_early_caro,CARO_START,import_custom_sound
from core import ASSETS
from overlay import Controller
from test_player_guidance import FakeEngine
from test_evaluation import FakeEvaluation
from test_tab_bridge import state

APP=QApplication.instance() or QApplication([])

def position(*moves):
    board=chess.Board()
    for move in moves:board.push_san(move)
    return board

class CaroDetectionTests(unittest.TestCase):
    def test_exact_opening_and_fast_followups(self):
        for moves in [('e4','c6'),('e4','c6','d4'),('e4','c6','d4','d5')]:
            self.assertTrue(is_early_caro(position(*moves)))
    def test_other_openings_and_later_c6_are_not_opening_events(self):
        for moves in [(),('e4',),('e4','c5'),('e4','e5'),('d4','d5'),('e4','e5','Nf3','Nc6'),('e4','c6','d4','d5','Nc3')]:
            self.assertFalse(is_early_caro(position(*moves)))
        later=CARO_START.copy();later.fullmove_number=10;self.assertFalse(is_early_caro(later))
    def test_rescans_refresh_and_board_flip_do_not_replay(self):
        calls=[];sound=CaroKannCelebration(True,lambda:(calls.append('clip') or True));context=('tab',7,'/game/1')
        board=position('e4','c6')
        for _ in range(10):sound.observe(board,chess.WHITE,context)
        self.assertEqual(calls,['clip']);self.assertEqual(sound.played_count,1)
    def test_only_white_and_enabled_option_can_play_the_sound(self):
        calls=[];sound=CaroKannCelebration(False,lambda:(calls.append('clip') or True));board=position('e4','c6')
        sound.observe(board,chess.WHITE,'game');self.assertEqual(calls,[])
        sound.enabled=True;sound.observe(board,chess.BLACK,'game');self.assertEqual(calls,[])
        sound.observe(board,chess.WHITE,'game');self.assertEqual(calls,['clip'])
    def test_new_game_context_allows_a_new_reaction(self):
        calls=[];sound=CaroKannCelebration(True,lambda:(calls.append('clip') or True))
        sound.observe(CARO_START,chess.WHITE,('/game/1',));sound.observe(CARO_START,chess.WHITE,('/game/2',))
        self.assertEqual(len(calls),2)
    def test_new_starting_position_on_same_bot_url_allows_next_game(self):
        calls=[];sound=CaroKannCelebration(True,lambda:(calls.append('clip') or True))
        sound.observe(CARO_START,chess.WHITE,'bot')
        sound.observe(chess.Board(),chess.WHITE,'bot');sound.observe(CARO_START,chess.WHITE,'bot')
        self.assertEqual(len(calls),2)
    def test_missing_clip_is_silent_instead_of_retrying_every_scan(self):
        calls=[];sound=CaroKannCelebration(True,lambda:(calls.append('attempt') or False))
        for _ in range(5):sound.observe(CARO_START,chess.WHITE,'game')
        self.assertEqual(len(calls),1);self.assertEqual(sound.played_count,0);self.assertIn('Options',sound.error)
    def test_test_button_does_not_consume_the_game_event(self):
        calls=[];sound=CaroKannCelebration(True,lambda:(calls.append('clip') or True));sound.test();sound.observe(CARO_START,chess.WHITE,'game')
        self.assertEqual(len(calls),2);self.assertEqual(sound.played_count,1)

class CaroIntegrationTests(unittest.TestCase):
    def test_clip_uses_a_separate_local_file(self):
        with tempfile.TemporaryDirectory() as folder,patch('celebrations.DATA',Path(folder)):
            legacy=import_custom_sound(ASSETS/'sounds/chime.wav','caro-kann.wav')
            brilliant=import_custom_sound(ASSETS/'sounds/chime.wav')
            self.assertNotEqual(legacy,brilliant);self.assertTrue(legacy.is_file());self.assertTrue(brilliant.is_file())
            self.assertFalse((ASSETS/'sounds/caro-kann.wav').exists())
    def test_eval_only_controller_triggers_once_without_move_help(self):
        with tempfile.TemporaryDirectory() as folder,patch('overlay.FastEngineThread',FakeEngine),patch('overlay.EvaluationThread',FakeEvaluation):
            settings=QSettings(str(Path(folder)/'settings.ini'),QSettings.Format.IniFormat)
            settings.setValue('assistance_enabled',False);settings.setValue('evaluation_enabled',True);settings.setValue('caro_sound_enabled',True)
            c=Controller(APP,autostart=False,settings=settings);c.player_side='White';calls=[]
            c.caro_celebration.playback=lambda:(calls.append('clip') or True)
            def adopt(board):
                snapshot=state(board);snapshot['board']=board;c.capture_tab(snapshot)
            try:
                adopt(chess.Board());adopt(position('e4'));self.assertEqual(calls,[])
                for _ in range(5):adopt(position('e4','c6'))
                self.assertEqual(calls,['clip']);self.assertFalse(c.engine.calls);self.assertTrue(c.evaluator.calls)
                self.assertFalse(c.results);self.assertFalse(c.overlay.moves)
            finally:c.quit()
    def test_opening_sound_setting_is_independent_and_saved(self):
        with tempfile.TemporaryDirectory() as folder,patch('overlay.FastEngineThread',FakeEngine),patch('overlay.EvaluationThread',FakeEvaluation):
            settings=QSettings(str(Path(folder)/'settings.ini'),QSettings.Format.IniFormat);c=Controller(APP,autostart=False,settings=settings)
            def accept(dialog):
                checks={x.text():x for x in dialog.findChildren(QCheckBox)}
                checks['Caro-Kann reaction — when I am White'].setChecked(True)
                checks['Play a sound when I make a brilliant move'].setChecked(False)
                return QDialog.DialogCode.Accepted
            try:
                with patch.object(QDialog,'exec',accept):c.options()
                self.assertTrue(c.caro_celebration.enabled);self.assertFalse(c.celebration.enabled)
                self.assertTrue(settings.value('caro_sound_enabled',type=bool))
            finally:c.quit()

if __name__=='__main__':unittest.main(verbosity=2)
