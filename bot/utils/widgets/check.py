"""Diagnostic widget of the prototype: what a Telegram app supports."""

# Shows the theme, the bubble width, a local tap counter (the DOM changes
# without the bot), a counter in localStorage and a request to the bot
CHECK_WIDGET_HTML = (
    "<style>body{margin:0;font:14px/1.4 system-ui,sans-serif;"
    "color:var(--tg-theme-text-color)}.w{padding:8px 12px}"
    ".b{display:inline-block;margin:6px 6px 0 0;padding:6px 12px;"
    "border-radius:8px;background:var(--tg-theme-button-color);"
    "color:var(--tg-theme-button-text-color)}"
    ".h{color:var(--tg-theme-hint-color)}</style>"
    "<div class=w><b>Widget check</b><div id=i class=h></div>"
    "<div id=o>—</div>"
    "<span class=b id=c>Tap: 0</span><span class=b id=q>Ask the bot</span>"
    "</div><script>"
    "const $=i=>document.getElementById(i),W=window.TelegramWidget;"
    "let n=0,s=0;try{s=+localStorage.getItem('s')||0}catch(e){}"
    "$('i').textContent=`TelegramWidget: ${!!W}, scheme: "
    "${W&&W.colorScheme}, width: ${document.body.offsetWidth}px, "
    "opened: ${s} time(s) before`;"
    "try{localStorage.setItem('s',s+1)}catch(e){}"
    "$('c').addEventListener('click',()=>$('c').textContent='Tap: '+(++n));"
    "$('q').addEventListener('click',()=>{if(!W)return;"
    "const t=Date.now();W.request('ping').then("
    "a=>$('o').textContent=`Bot: ${a.result} (${Date.now()-t} ms)`,"
    "e=>$('o').textContent='Error: '+e.code)});"
    "</script>"
)
