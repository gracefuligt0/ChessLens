(() => {
  const root=document.createElement('div');root.id='chesslens-evaluation-bar';
  root.style.cssText='position:fixed;z-index:2147483646;pointer-events:none!important;display:none;width:24px;overflow:hidden;border-radius:2px;background:#343434;box-shadow:0 0 0 1px #1116;';
  root.setAttribute('role','meter');root.setAttribute('aria-label','ChessLens position evaluation');
  document.documentElement.appendChild(root);
  const shadow=root.attachShadow({mode:'closed'}),white=document.createElement('div'),label=document.createElement('div');
  white.style.cssText='position:absolute;left:0;top:0;width:100%;height:100%;background:#fff;transform:translateY(50%);transition:transform 1s ease-in;will-change:transform;';
  label.style.cssText='position:absolute;left:0;width:100%;height:24px;display:flex;align-items:center;justify-content:center;font:bold 10px Arial,sans-serif;';
  shadow.append(white,label);
  let previousFraction=null,context=null,enabledBefore=false,lastValueTime=0;
  function clear(reset=false){
    root.style.display='none';delete root.dataset.fen;
    // Keep the visual fill briefly through invalid capture-animation frames.
    if(reset||performance.now()-lastValueTime>2500){previousFraction=null;context=null;}
    if(reset)enabledBefore=false;
  }
  function update(state,value,enabled,fenKey){
    if(!enabled){clear(true);return;}
    if(!state?.visible){clear();return;}
    if(value&&value.fen!==fenKey){clear();return;}
    const nextContext=(state.url||'')+'|'+state.whiteBottom;
    if(context!==nextContext)previousFraction=null;
    context=nextContext;enabledBefore=true;
    const r=state.rect;root.style.left=Math.max(0,r.x-32)+'px';root.style.top=r.y+'px';root.style.height=r.height+'px';root.style.display='block';
    if(!value&&performance.now()-lastValueTime>2500)previousFraction=null;
    const fraction=value?Math.max(0,Math.min(1,value.whiteFraction)):(previousFraction??.5);
    if(value){previousFraction=fraction;lastValueTime=performance.now();}
    const offset=Number(((state.whiteBottom?1:-1)*(1-fraction)*100).toFixed(4));
    const transform='translateY('+offset+'%)';
    // Repeated connector polls must not restart the animation or reset it to 50%.
    if(white.style.transform!==transform)white.style.transform=transform;
    white.style.opacity=value?'1':'.55';
    const whiteEnd=fraction>=.5,bottom=whiteEnd?state.whiteBottom:!state.whiteBottom;
    label.style.bottom=bottom?'0':'auto';label.style.top=bottom?'auto':'0';label.style.color=whiteEnd?'#242424':'#fafafa';label.style.background=whiteEnd?'#f2f2eb':'#343434';
    label.textContent=value?value.score.replace('+',''):'…';
    root.dataset.fen=fenKey;root.dataset.score=value?.score||'pending';root.dataset.whiteFraction=String(fraction);root.dataset.whiteBottom=String(state.whiteBottom);
    root.setAttribute('aria-valuemin','0');root.setAttribute('aria-valuemax','100');
    if(value)root.setAttribute('aria-valuenow',String(Math.round(fraction*100)));else root.removeAttribute('aria-valuenow');
    root.setAttribute('aria-valuetext',value?value.score+' from White’s perspective':'Analysing current position; previous fill held, no current score yet');
    root.title=value?'Stockfish · '+value.score+' (White) · depth '+value.depth:'Analysing current position; previous fill held until the new score is ready';
  }
  globalThis.ChessLensEvaluation={clear,update,pending(state){if(enabledBefore)update(state,null,true,state.fen);}};
})();
