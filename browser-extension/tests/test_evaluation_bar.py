import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

SCRIPT=Path(__file__).resolve().parents[1]/'shared/evaluation.js'

class EvaluationBarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch(headless=True)
    @classmethod
    def tearDownClass(cls):cls.browser.close();cls.p.stop()
    def setUp(self):
        self.page=self.browser.new_page(viewport={'width':1000,'height':1000});self.page.set_content('<style>body{background:#686868}</style>')
        self.page.add_script_tag(content=SCRIPT.read_text(encoding='utf-8').replace("mode:'closed'","mode:'open'"))
    def tearDown(self):self.page.close()
    def update(self,enabled=True,white_bottom=True,fen='position',fraction=.75,score='+2.00',value=True):
        self.page.evaluate('''d=>ChessLensEvaluation.update({visible:true,whiteBottom:d.white_bottom,rect:{x:100,y:70,width:640,height:640}},d.value?{fen:d.fen,score:d.score,whiteFraction:d.fraction,depth:20}:null,d.enabled,'position')''',locals()|{'self':None})
    def test_left_alignment_size_and_white_perspective(self):
        self.update();bar=self.page.locator('#chesslens-evaluation-bar');self.assertEqual(bar.bounding_box(),{'x':68,'y':70,'width':24,'height':640})
        self.assertEqual(bar.get_attribute('data-score'),'+2.00');self.assertEqual(bar.get_attribute('aria-valuenow'),'75')
        self.assertEqual(bar.evaluate('(e)=>getComputedStyle(e).pointerEvents'),'none')
        self.assertEqual(bar.evaluate('(e)=>e.shadowRoot.children[0].style.transform'),'translateY(25%)')
    def test_flipped_board_white_segment_changes_end(self):
        self.update(white_bottom=False);bar=self.page.locator('#chesslens-evaluation-bar')
        self.assertEqual(bar.evaluate('(e)=>e.shadowRoot.children[0].style.transform'),'translateY(-25%)')
        self.assertEqual(bar.get_attribute('data-white-bottom'),'false')
    def test_toggle_off_and_stale_position_hide_the_bar(self):
        self.update();self.update(enabled=False);self.assertFalse(self.page.locator('#chesslens-evaluation-bar').is_visible())
        self.update();self.update(fen='old-position');self.assertFalse(self.page.locator('#chesslens-evaluation-bar').is_visible())
    def test_current_position_pending_does_not_invent_a_zero_score(self):
        self.update(value=False);bar=self.page.locator('#chesslens-evaluation-bar')
        self.assertEqual(bar.get_attribute('data-score'),'pending');self.assertIn('Analysing',bar.get_attribute('aria-valuetext'))
    def test_move_keeps_previous_fill_muted_without_pretending_it_is_the_current_score(self):
        self.update(fraction=.725);bar=self.page.locator('#chesslens-evaluation-bar');target=bar.evaluate('(e)=>e.shadowRoot.children[0].style.transform')
        self.page.evaluate("ChessLensEvaluation.pending({fen:'next',url:'',visible:true,whiteBottom:true,rect:{x:100,y:70,width:640,height:640}})")
        self.assertTrue(bar.is_visible());self.assertEqual(bar.get_attribute('data-fen'),'next')
        self.assertEqual(bar.get_attribute('data-score'),'pending');self.assertIsNone(bar.get_attribute('aria-valuenow'))
        self.assertEqual(bar.evaluate('(e)=>e.shadowRoot.children[0].style.transform'),target)
        self.assertEqual(bar.evaluate('(e)=>e.shadowRoot.children[0].style.opacity'),'0.55')
    def test_a_different_game_resets_the_fill_instead_of_reusing_the_previous_game(self):
        self.update(fraction=.95)
        self.page.evaluate("ChessLensEvaluation.update({url:'https://www.chess.com/game/new',visible:true,whiteBottom:true,rect:{x:100,y:70,width:640,height:640}},null,true,'new-game')")
        self.assertEqual(self.page.locator('#chesslens-evaluation-bar').get_attribute('data-white-fraction'),'0.5')
    def test_native_style_one_second_transform_animation(self):
        self.update()
        transition=self.page.locator('#chesslens-evaluation-bar').evaluate('(e)=>getComputedStyle(e.shadowRoot.children[0]).transition')
        self.assertEqual(transition,'transform 1s ease-in')
    def test_brief_invalid_capture_animation_does_not_reset_the_fill(self):
        self.update(fraction=.725);self.page.evaluate('ChessLensEvaluation.clear()');self.update(value=False)
        self.assertEqual(self.page.locator('#chesslens-evaluation-bar').get_attribute('data-white-fraction'),'0.725')
        self.update(enabled=False);self.update(value=False)
        self.assertEqual(self.page.locator('#chesslens-evaluation-bar').get_attribute('data-white-fraction'),'0.5')
    def test_mate_and_draw_labels_and_segment_limits(self):
        self.update(fraction=1,score='M3');self.assertEqual(self.page.locator('#chesslens-evaluation-bar').get_attribute('aria-valuenow'),'100')
        self.update(fraction=.5,score='½–½');self.assertEqual(self.page.locator('#chesslens-evaluation-bar').get_attribute('data-score'),'½–½')
    def test_scroll_position_and_resize_use_fresh_board_bounds(self):
        self.update();self.page.evaluate("ChessLensEvaluation.update({visible:true,whiteBottom:true,rect:{x:300,y:20,width:400,height:400}},null,true,'position')")
        self.assertEqual(self.page.locator('#chesslens-evaluation-bar').bounding_box(),{'x':268,'y':20,'width':24,'height':400})

if __name__=='__main__':unittest.main(verbosity=2)
