import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
from unittest.mock import patch
import chess,chess.engine
from PySide6.QtCore import QObject,Signal,QEventLoop,QTimer
from PySide6.QtWidgets import QApplication
from evaluation import EvaluationThread,evaluation_payload,terminal_evaluation,EvaluationOverlay
from overlay import Controller
from test_player_guidance import FakeEngine,move_item,frame
from test_tab_bridge import state
from tab_bridge import TabBridge
from core import image_array

APP=QApplication.instance() or QApplication([])

class FakeEvaluation(QObject):
    result=Signal(int,object);failure=Signal(int,str)
    def __init__(self):super().__init__();self.calls=[]
    def start(self):pass
    def stop(self):pass
    def cancel(self):pass
    def submit(self,generation,board,seconds=1.5):self.calls.append((generation,board.copy()))

def value(board,cp=150):return evaluation_payload(board,chess.engine.PovScore(chess.engine.Cp(cp),chess.WHITE),18)

class EvaluationMathTests(unittest.TestCase):
    def test_white_perspective_does_not_change_sign_on_black_turn(self):
        board=chess.Board();board.push_san('e4')
        item=evaluation_payload(board,chess.engine.PovScore(chess.engine.Cp(-150),chess.BLACK))
        self.assertEqual(item['cp'],150);self.assertEqual(item['score'],'+1.50');self.assertGreater(item['whiteFraction'],.5)
    def test_standard_chesscom_scale_measured_on_the_native_bar(self):
        samples={-1000:.05,-400:.05,-300:.1625,-200:.275,-100:.3875,-33:.462875,0:.5,33:.537125,100:.6125,200:.725,300:.8375,400:.95,1000:.95}
        for cp,expected in samples.items():
            self.assertAlmostEqual(value(chess.Board(),cp)['whiteFraction'],expected,places=6)
    def test_mate_and_draw_have_meaningful_values(self):
        board=chess.Board();item=evaluation_payload(board,chess.engine.PovScore(chess.engine.Mate(-3),chess.WHITE))
        self.assertEqual(item['whiteFraction'],0);self.assertEqual(item['mate'],-3)
        draw=chess.Board('8/8/8/8/8/2k5/8/K7 w - - 0 1');self.assertEqual(terminal_evaluation(draw)['score'],'½–½')
        mate=chess.Board('7k/6Q1/6K1/8/8/8/8/8 b - - 0 1');result=terminal_evaluation(mate)
        self.assertEqual(result['score'],'1–0');self.assertEqual(result['whiteFraction'],1)
    def test_screen_bar_alignment_orientation_and_click_through(self):
        overlay=EvaluationOverlay();f=frame(chess.Board());f['rect']=(80,40,640,640);overlay.position(f);overlay.set_evaluation(value(chess.Board(),200))
        overlay.animation.setCurrentTime(1000)
        self.assertEqual(overlay.geometry().getRect(),(49,40,24,640))
        rgba=image_array(overlay.grab().toImage());self.assertEqual(list(rgba[80,12,:3]),[52,52,52]);self.assertEqual(list(rgba[560,12,:3]),[242,242,235])
        f['white_bottom']=False;overlay.position(f);overlay.update();rgba=image_array(overlay.grab().toImage())
        self.assertEqual(list(rgba[80,12,:3]),[242,242,235]);self.assertEqual(list(rgba[560,12,:3]),[52,52,52]);overlay.close()
    def test_repeated_screen_updates_do_not_restart_the_animation(self):
        overlay=EvaluationOverlay();v=value(chess.Board(),200);overlay.set_evaluation(v);overlay.animation.setCurrentTime(500)
        overlay.set_evaluation(v);self.assertEqual(overlay.animation.currentTime(),500);overlay.close()

class EvaluationControllerTests(unittest.TestCase):
    def setUp(self):
        self.patches=[patch('overlay.FastEngineThread',FakeEngine),patch('overlay.EvaluationThread',FakeEvaluation)]
        for p in self.patches:p.start()
        self.c=Controller(APP,autostart=False);self.saved={k:self.c.settings.value(k) for k in self.c.settings.allKeys()}
        self.c.player_side='White';self.c.set_display_settings(False,True)
    def tearDown(self):
        for key in self.c.settings.allKeys():
            if key not in self.saved:self.c.settings.remove(key)
        for k,v in self.saved.items():self.c.settings.setValue(k,v)
        self.c.settings.sync();self.c.quit()
        for p in self.patches:p.stop()
    def adopt(self,board):
        snap=state(board);snap['board']=board;self.c.capture_tab(snap)
    def test_eval_only_analyses_both_turns_without_requesting_any_move_help(self):
        board=chess.Board();self.adopt(board);c=self.c
        self.assertEqual(len(c.evaluator.calls),1);self.assertFalse(c.engine.calls)
        generation=c.eval_generation;c.on_evaluation(generation,value(board));self.assertEqual(c.bridge.evaluation['cp'],150)
        board.push_san('e4');self.adopt(board)
        self.assertEqual(len(c.evaluator.calls),2);self.assertFalse(c.engine.calls)
        c.on_evaluation(generation,value(chess.Board(),400));self.assertIsNone(c.eval_value)
        c.on_evaluation(c.eval_generation,value(board,-75));self.assertEqual(c.bridge.evaluation['score'],'-0.75')
        self.assertEqual(c.results,[]);self.assertEqual(c.overlay.moves,[])
        c.on_result(c.generation,{'fen':board.fen(),'moves':[move_item('b1c3')],'terminal':''})
        self.assertEqual(c.results,[])
    def test_repeated_frames_do_not_restart_the_eval(self):
        board=chess.Board();self.adopt(board)
        for _ in range(8):self.adopt(board)
        self.assertEqual(len(self.c.evaluator.calls),1)
    def test_eval_and_assistance_can_be_switched_independently(self):
        c=self.c;self.adopt(chess.Board());c.on_evaluation(c.eval_generation,value(c.board))
        c.set_display_settings(True,True);self.assertTrue(c.engine.calls);self.assertTrue(c.evaluation_enabled)
        c.set_display_settings(True,False);self.assertIsNone(c.bridge.evaluation);self.assertIsNone(c.eval_value);self.assertTrue(c.assistance_enabled)
        c.set_display_settings(False,False);self.assertFalse(c.results)
        self.assertFalse(c.settings.value('assistance_enabled',type=bool));self.assertFalse(c.settings.value('evaluation_enabled',type=bool))
    def test_invalid_or_missing_board_clears_eval_and_stale_results(self):
        self.adopt(chess.Board());c=self.c;generation=c.eval_generation;c.on_evaluation(generation,value(c.board))
        c.capture_tab(None);self.assertIsNone(c.bridge.evaluation);c.on_evaluation(generation,value(chess.Board()));self.assertIsNone(c.eval_value)
    def test_pause_clears_eval_and_resume_requests_a_fresh_position(self):
        self.adopt(chess.Board());c=self.c;c.on_evaluation(c.eval_generation,value(c.board))
        c.toggle_pause();self.assertIsNone(c.eval_value);self.assertTrue(c.paused)
        self.assertFalse(c.bridge.display['evaluationEnabled']);self.assertFalse(c.bridge.display['assistanceEnabled'])

class EvaluationTransportTests(unittest.TestCase):
    def test_bar_is_independent_of_move_assistance_and_has_exact_position_identity(self):
        bridge=TabBridge();bridge.set_display(False,True);board=chess.Board();bridge.publish_evaluation(value(board),7,True)
        result=bridge.ingest(state(board));self.assertIsNotNone(result['evaluation']);self.assertFalse(result['render']);self.assertIsNone(result['analysis'])
        next_board=board.copy();next_board.push_san('e4');self.assertIsNone(bridge.ingest(state(next_board))['evaluation'])
        self.assertIsNone(bridge.ingest(state(board,tab=8))['evaluation'])
        flipped=state(board);flipped['whiteBottom']=False;self.assertIsNone(bridge.ingest(flipped)['evaluation'])
        bridge.set_display(True,False);self.assertIsNone(bridge.ingest(state(board))['evaluation'])

class EvaluationEngineTests(unittest.TestCase):
    def test_worker_returns_only_eval_for_each_turn_and_checkmate(self):
        worker=EvaluationThread();received=[];errors=[];loop=QEventLoop();boards=[chess.Board(),chess.Board()]
        boards[1].push_san('e4');boards.append(chess.Board('7k/6Q1/6K1/8/8/8/8/8 b - - 0 1'))
        def result(generation,item):
            received.append((generation,item))
            if item['phase']=='refined':
                if generation<len(boards):worker.submit(generation+1,boards[generation],.35)
                else:loop.quit()
        worker.result.connect(result);worker.failure.connect(lambda gen,msg:(errors.append(msg),loop.quit()));worker.start();worker.submit(1,boards[0],.35);QTimer.singleShot(8000,loop.quit)
        try:loop.exec()
        finally:worker.stop()
        self.assertFalse(errors,errors)
        self.assertEqual({g for g,item in received if item['phase']=='refined'},{1,2,3})
        for g,item in received:self.assertEqual(item['fen'],boards[g-1].fen());self.assertNotIn('moves',item);self.assertNotIn('pv',item)
        self.assertTrue(all(item['phase']=='refined' for g,item in received),'Shallow intermediate scores must not make the bar jump')
        self.assertEqual(received[-1][1]['score'],'1–0')

if __name__=='__main__':unittest.main(verbosity=2)
