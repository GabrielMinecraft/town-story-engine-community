// The entry point: the router (location.hash -> page), the mini player and start-up.
// Every other module is reached from here.

import {S, $, setNav} from "./core.js";
import {loadList, showVideos} from "./list.js";
import {show} from "./video.js";
import {showHistory} from "./history.js";
import {showIdeas} from "./ideas.js";
import {showAssets} from "./assets.js";
import {showHealth} from "./health.js";
import {showMoves} from "./moves.js";
import {showChannel} from "./channel.js";
import {showNotes} from "./notes.js";
import {showSettings} from "./settings.js";
import {showHome} from "./home.js";
import {showStudio} from "./studio.js";
import {showYear} from "./year.js";
import {showScriptLab} from "./scriptlab.js";
import {pageSplash} from "./splash.js";
import "./keys.js";                        // the keyboard shortcuts (they wire themselves up)
import "./help.js";                        // the Help box and version line

$("#miniclose").onclick=()=>{$("#minivid").pause();$("#mini").style.display="none"};
// the skip link moves focus to the page without touching the address (the hash is the router)
$("#skip").onclick=e=>{e.preventDefault(); $("#main").focus()};
window.onhashchange=()=>{$("#minivid").pause();$("#mini").style.display="none";const n=decodeURIComponent(location.hash.slice(1)); $("#lb").style.display="none";
  clearTimeout(S.pollT);
  if(S.studioStop){S.studioStop();S.studioStop=null}
  if(n.startsWith("@")) $("#main").scrollTop=0;
  pageSplash();   // the visit's splash line on every page (#97, game layer)
  if(n.startsWith("@assets")) return showAssets(n.split("/")[1]);
  if(n.startsWith("@videos")) return showVideos(n.split("/")[1]);
  if(n==="@studio") return showStudio();
  if(n==="@history") return showHistory();
  if(n==="@health") return showHealth();
  if(n.startsWith("@notes")) return showNotes(n.split("/")[1]);
  if(n.startsWith("@channel")) return showChannel(null,n.split("/")[1],n.split("/")[2]);   // @channel/<video>[/<platform>]: its numbers form open
  if(n.startsWith("@moves")) return showMoves(n.split("/")[1]);
  if(n.startsWith("@ideas")){const f=n.split("/")[1]; if(f!==undefined) S.ideaF=f==="all"?"":f; return showIdeas()}
  if(n.startsWith("@settings")) return showSettings(n.split("/")[1]);   // @settings/<tab>: one section
  if(n.startsWith("@year")) return showYear(n.split("/")[1]);        // Year in the Studio
  if(n.startsWith("@scriptlab")) return showScriptLab(n.split("/")[1]);   // @scriptlab/<video>: its script.txt
  if(n){setNav("videos"); const qi=n.indexOf("?"); return show(qi<0?n:n.slice(0,qi),false,qi<0?null:new URLSearchParams(n.slice(qi+1)).get("go"))}
  $("#main").scrollTop=0; showHome()};
loadList().then(()=>window.onhashchange());
setInterval(()=>loadList(),20000);     // keeps the "rendering" / notes badges on the video cards current
