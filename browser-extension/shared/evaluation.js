(() => {
  const root=document.createElement('div');root.id='chesslens-evaluation-bar';
  root.style.cssText='position:fixed;z-index:2147483646;pointer-events:none!important;display:none;width:24px;overflow:hidden;border-radius:2px;background:#343434;box-shadow:0 0 0 1px #1116;';
  root.setAttribute('role','meter');root.setAttribute('aria-label','ChessLens position evaluation');
  document.documentElement.appendChild(root);
  const shadow=root.attachShadow({mode:'closed'}),white=document.createElement('div'),label=document.createElement('div');
  white.style.cssText='position:absolute;left:0;width:100%;background:#f2f2eb;transition:height .25s ease;';
  label.style.cssText='position:absolute;left:0;width:100%;height:24px;display:flex;align-items:center;justify-content:center;font:bold 10px Arial,sans-serif;';
  shadow.append(white,label);
  function clear(){root.style.display='none';delete root.dataset.fen;}
  globalThis.ChessLensEvaluation={clear,update(state,value,enabled,fenKey){
    if(!enabled||!state?.visible){clear();return;}
    if(value&&value.fen!==fenKey){clear();return;}
    const r=state.rect;root.style.left=Math.max(0,r.x-32)+'px';root.style.top=r.y+'px';root.style.height=r.height+'px';root.style.display='block';
    const fraction=value?Math.max(0,Math.min(1,value.whiteFraction)):.5;
    white.style.height=(fraction*100)+'%';white.style.top=state.whiteBottom?'auto':'0';white.style.bottom=state.whiteBottom?'0':'auto';
    const whiteEnd=fraction>=.5,bottom=whiteEnd?state.whiteBottom:!state.whiteBottom;
    label.style.bottom=bottom?'0':'auto';label.style.top=bottom?'auto':'0';label.style.color=whiteEnd?'#242424':'#fafafa';label.style.background=whiteEnd?'#f2f2eb':'#343434';
    label.textContent=value?value.score.replace('+',''):'…';
    root.dataset.fen=fenKey;root.dataset.score=value?.score||'pending';root.dataset.whiteFraction=String(fraction);root.dataset.whiteBottom=String(state.whiteBottom);
    root.setAttribute('aria-valuemin','0');root.setAttribute('aria-valuemax','100');root.setAttribute('aria-valuenow',String(Math.round(fraction*100)));
    root.setAttribute('aria-valuetext',value?value.score+' from White’s perspective':'Analysing current position');
    root.title=value?'Stockfish · '+value.score+' (White) · depth '+value.depth:'Analysing current position';
  }};
})();
