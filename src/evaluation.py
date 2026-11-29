"""Position evaluation on both turns, independent of move-assistance searches."""
import math,threading,time
import chess,chess.engine
from PySide6.QtCore import QThread,Signal,Qt
from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter,QColor,QFont
from core import open_engine,score_text

def evaluation_payload(board,score,depth=0,phase='refined'):
    white=score.pov(chess.WHITE)
    cp=white.score();mate=white.mate()
    fraction=1. if mate is not None and mate>0 else 0. if mate is not None and mate<0 else .5+.48*math.tanh((cp or 0)/400)
    return {'fen':board.fen(),'cp':cp,'mate':mate,'score':score_text(white),
            'whiteFraction':fraction,'depth':depth,'phase':phase}

def terminal_evaluation(board):
    outcome=board.outcome()
    if not outcome:return None
    if outcome.winner is None:
        result=evaluation_payload(board,chess.engine.PovScore(chess.engine.Cp(0),chess.WHITE))
        result.update(score='½–½',whiteFraction=.5)
    else:
        result={'fen':board.fen(),'cp':None,'mate':0,'score':'1–0' if outcome.winner else '0–1',
                'whiteFraction':1. if outcome.winner else 0.,'depth':0,'phase':'refined'}
    result['terminal']=outcome.termination.name.replace('_',' ').title()
    return result

class EvaluationThread(QThread):
    result=Signal(int,object)
    failure=Signal(int,str)
    def __init__(self):
        super().__init__();self.condition=threading.Condition();self.pending=None;self.serial=0;self.stopping=False
    def submit(self,generation,board,seconds=1.5):
        with self.condition:
            self.serial+=1;self.pending=(generation,board.copy(),seconds,self.serial);self.condition.notify()
    def cancel(self):
        with self.condition:self.serial+=1;self.pending=None;self.condition.notify()
    def run(self):
        engine=None
        try:
            while True:
                with self.condition:
                    while self.pending is None and not self.stopping:self.condition.wait()
                    if self.stopping:break
                    generation,board,seconds,serial=self.pending;self.pending=None
                cancelled=lambda:self.stopping or serial!=self.serial
                try:
                    if not board.is_valid():raise ValueError('The position is not verified.')
                    terminal=terminal_evaluation(board)
                    if terminal:
                        if not cancelled():self.result.emit(generation,terminal)
                        continue
                    if engine is None:
                        engine=open_engine();engine.configure({'Threads':1,'Hash':64})
                    if cancelled():continue
                    best=None;published=0.;started=time.perf_counter()
                    with engine.analysis(board,chess.engine.Limit(time=seconds)) as search:
                        for info in search:
                            if cancelled():search.stop();break
                            if 'score' not in info or info.get('upperbound') or info.get('lowerbound'):continue
                            best=info.copy();now=time.perf_counter()
                            if info.get('depth',0)>=10 and now-started>=.12 and now-published>=.3:
                                self.result.emit(generation,evaluation_payload(board,info['score'],info.get('depth',0),'searching'));published=now
                    if best and not cancelled():self.result.emit(generation,evaluation_payload(board,best['score'],best.get('depth',0)))
                except Exception as exc:
                    if not cancelled():self.failure.emit(generation,str(exc))
                    if isinstance(exc,chess.engine.EngineTerminatedError):engine=None
        finally:
            if engine:
                try:engine.quit()
                except Exception:pass
    def stop(self):
        with self.condition:self.stopping=True;self.serial+=1;self.condition.notify()
        self.wait(10000)

class EvaluationOverlay(QWidget):
    """Screen-recognition fallback. Browser connections use their own aligned bar."""
    def __init__(self):
        super().__init__(None,Qt.WindowType.FramelessWindowHint|Qt.WindowType.Tool|
                         Qt.WindowType.WindowStaysOnTopHint|Qt.WindowType.WindowTransparentForInput|Qt.WindowType.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating);self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setWindowTitle('ChessLens evaluation');self.value=None;self.white_bottom=True
    def position(self,frame):
        x,y,w,h=frame['rect'];sw,sh=frame['dimensions'];gx,gy,gw,gh=frame['geometry']
        self.setGeometry(max(gx,round(gx+x*gw/sw)-31),round(gy+y*gh/sh),24,round(h*gh/sh));self.white_bottom=frame['white_bottom']
    def set_evaluation(self,value):
        self.value=value
        if value:self.show();self.update()
        else:self.hide()
    def paintEvent(self,event):
        if not self.value:return
        p=QPainter(self);p.fillRect(self.rect(),QColor('#343434'))
        height=round(self.height()*self.value['whiteFraction'])
        p.fillRect(0,self.height()-height if self.white_bottom else 0,self.width(),height,QColor('#f2f2eb'))
        text=self.value['score'].replace('+','');p.setFont(QFont('Arial',8,QFont.Weight.Bold))
        white_end=self.value['whiteFraction']>=.5
        bottom=self.white_bottom if white_end else not self.white_bottom
        p.fillRect(0,self.height()-24 if bottom else 0,self.width(),24,QColor('#f2f2eb' if white_end else '#343434'))
        p.setPen(QColor('#242424' if white_end else '#fafafa'))
        p.drawText(self.rect().adjusted(0,self.height()-24 if bottom else 0,0,0 if bottom else -self.height()+24),Qt.AlignmentFlag.AlignCenter,text)
