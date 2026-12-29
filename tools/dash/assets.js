// The Assets page: characters, sets, models, props, creatures, sounds, music, kits, and their previews. Faces and
// poses are on the Moves page (they're used by name in plan.json); the old #@assets/faces and /poses links go there.

import {S, $, esc, ic, gb, setNav} from "./core.js";
import {loadList} from "./list.js";
import {openLb} from "./lightbox.js";

// ------------------------------------------------ assets
let assetData=null, assetTab="characters", assetQ="", useF="", openFam=new Set(), redrawing=null;
const setLook={};                            // set name -> the look slug its card shows ("" = its own look), #95
// the look a set's card shows: one of a.looks (its setlib json "looks", the set's own first), or null for a set
// that lists none
function shownLook(a){return a.looks&&a.looks.length?(a.looks.find(l=>l.slug===setLook[a.name])||a.looks[0]):null}
const REDRAW=["characters","models","sets","props","creatures"];   // tabs whose pictures the engine draws (poses: Moves)
function usedHtml(a){
  if(!a.used) return "";
  if(a.in_sets&&a.in_sets.length) return `<div class="used" title="placed by these sets">in sets: ${a.in_sets.map(esc).join(", ")}</div>`+usedHtml({used:a.used});
  if(!a.used.length) return `<div class="used none">not used in a video yet</div>`;
  return `<div class="used" title="${esc(a.used.join(", "))}">used in ${a.used.length}: ${a.used.map(n=>`<a href="#${esc(n)}">${esc(n)}</a>`).join(", ")}</div>`;
}
const TABS={characters:"Characters", sets:"Sets", models:"Models", props:"Props", creatures:"Creatures",
  sounds:"Sounds", music:"Music", kits:"Kits"};
const TABIC={characters:"user", sets:"map", models:"box", props:"tag", creatures:"paw", sounds:"volume", music:"music", kits:"star"};
const AUDIO_TABS=["sounds","music"], SQUARE=["models","props","creatures"], NOPIC=["sounds","music","kits"];
const ON_MOVES=["faces","poses"];            // moved to the Moves page: an old link to them opens it there
// the collection: how many of a tab's things at least one video uses ("14 of 31 sets used")
function tally(tab){const xs=(assetData[tab]||[]).filter(a=>Array.isArray(a.used)); return xs.length?{used:xs.filter(a=>a.used.length).length,all:xs.length}:null}
const VIEWS=["front","back","wide"];
async function showAssets(tab){
  const [t,opt]=String(tab||"").split("?");                // #@assets/sets?unused opens with "Not used yet" picked
  tab=t; if(opt==="unused"||opt==="used") useF=opt;
  if(ON_MOVES.includes(tab)){location.replace("#@moves/"+tab); return}
  S.current=null; assetTab=TABS[tab]?tab:"characters"; setNav("assets"); loadList();
  assetData=await (await fetch("/api/assets")).json();
  const lists=Object.entries(assetData).filter(([,v])=>Array.isArray(v));
  const missing=lists.filter(([k])=>!NOPIC.includes(k)).map(([,v])=>v).flat().filter(a=>!a.pics.length).length
    +(assetData.poses_missing||0)              // pose pictures (shown on Moves) are drawn by the same button
    +(assetData.sets||[]).flatMap(s=>(s.looks||[]).slice(1)).filter(l=>!l.pics.length).length;   // and set looks
  const total=lists.filter(([k])=>k!=="kits").reduce((a,[,l])=>a+l.filter(x=>!x.mode).length,0);
  const tl=tally(assetTab);
  $("#main").innerHTML=`<div class="page"><div class="phead"><div><h1>Assets</h1>
      <p class="sub"><b>${total}</b> things you can put in a video, and which videos use them. Click a picture to enlarge it.
        Faces and poses are on <a href="#@moves/faces">Moves</a>, with the line to copy into a plan.</p></div></div>
    <div class="alay"><nav class="acats">${Object.entries(TABS).map(([k,l])=>`<a href="#@assets/${k}" class="${k===assetTab?"on":""}">${ic(TABIC[k]||"box",17)}<span class="t">${l}</span><span class="n">${assetData[k].length}</span></a>`).join("")}</nav>
    <div class="amain"><div class="tbar"><div class="isearch">${ic("search",15)}<input type="search" id="q" placeholder="Search ${esc(TABS[assetTab].toLowerCase())}" value="${esc(assetQ)}" spellcheck="false"></div>
      <select id="uf" title="Filter by use in videos" aria-label="Filter by use in videos"><option value="">Used or not</option><option value="used">Used in a video</option><option value="unused">Not used yet</option></select>
      ${tl?`<span class="acount" title="Things at least one video uses; the rest are greyed out"><b>${tl.used}</b> of ${tl.all} ${esc(TABS[assetTab].toLowerCase())} ${assetTab==="kits"?"tried":"used"}</span>`:""}
      <span class="grow"></span>
      <span class="apics">${missing?`<b style="color:var(--warn)">${missing}</b> item${missing>1?"s have":" has"} no picture yet`:`<span style="color:var(--ok)">${ic("check",13)}</span> every item has a picture`}</span>
      ${assetTab==="characters"?`<button id="ncbtn" class="sm" title="Make a new character from the cast's clothes, hair and skin (new_character.py)">${ic("plus",14)} New character</button>`:""}
      <button id="pvbtn" class="sm ghost" title="Runs python make_video.py previews: only what's missing (sets take about 5 s each, characters a bit longer)">Draw missing pictures</button>
      ${assetData.pictures_size?`<button id="pvclr" class="sm ghost" title="Runs python make_video.py previews --clear: frees ${gb(assetData.pictures_size)}; Draw missing pictures makes them again">${ic("trash",13)} Delete pictures</button>`:""}</div>
    <pre id="pvlog" style="margin:-8px 0 16px;display:none"></pre>
    ${assetTab==="characters"?`<div id="ncform" class="ncform" hidden></div>`:""}
    <div class="grid" id="grid"></div></div></div></div>`;
  if($("#ncbtn")) $("#ncbtn").onclick=()=>openNewChar();
  if(ncShown&&assetTab==="characters") openNewChar();
  $("#q").oninput=e=>{assetQ=e.target.value;renderGrid()};
  $("#uf").value=useF; $("#uf").onchange=e=>{useF=e.target.value;renderGrid()};
  $("#uf").style.display=assetData[assetTab].length&&"used" in assetData[assetTab][0]?"":"none";
  $("#pvbtn").onclick=async()=>{await fetch("/api/previews",{method:"POST",headers:{"X-Dashboard":"1"}});pollPreviews()};
  if($("#pvclr")) $("#pvclr").onclick=async()=>{
    if(!confirm(`Delete every drawn picture (${gb(assetData.pictures_size)})?\n\nCharacters, models, sets, props, creatures and poses `
      +"show \"no picture yet\" until you press Draw missing pictures (that takes a while: Blender draws each one again)."
      +"\n\nYour characters, sets and videos aren't touched.")) return;
    const r=await (await fetch("/api/previews/clear",{method:"POST",headers:{"X-Dashboard":"1"}})).json();
    if(r.error) return alert(r.error);
    const q=assetQ; await showAssets(assetTab); assetQ=q;
    const o=$("#pvlog"); o.style.display="block"; o.textContent=`Deleted ${r.deleted} pictures, freed ${gb(r.freed)}.`;
  };
  renderGrid(); pollPreviews(true);
}
function renderGrid(){
  const q=assetQ.toLowerCase().trim();
  let items=assetData[assetTab].filter(a=>(!q||[a.name,a.sub,a.id,a.look,a.source,a.family,a.crowd?"crowd":"",(a.used||[]).join(" "),
      (a.looks||[]).map(l=>l.label).join(" ")].join(" ").toLowerCase().includes(q))
    &&(!useF||!a.used||(useF==="used")===(a.used.length>0)));
  // characters: a base with variants is one stacked card; clicking it opens/closes its variants right after it
  // (a variant whose base is filtered out shows on its own)
  const fam=assetTab==="characters", kids={}, role=[];
  if(fam){
    const shown=new Set(items.map(a=>a.name)), isKid=a=>a.variant_of&&shown.has(a.variant_of), out=[];
    items.filter(isKid).forEach(a=>(kids[a.variant_of]=kids[a.variant_of]||[]).push(a));
    items.filter(a=>!isKid(a)).forEach(a=>{
      const ks=kids[a.name]||[];
      out.push(a); role.push(ks.length?"fam":"");
      if(ks.length&&openFam.has(a.name)) ks.forEach(k=>{out.push(k); role.push("var")});
    });
    items=out;
  }
  const g=$("#grid");
  const un=a=>Array.isArray(a.used)&&!a.used.length?" unused":"";
  const head=(k,n)=>`<div class="h2" style="grid-column:1/-1;margin:10px 0 0">${esc(k)} <span style="color:var(--faint)">${n}</span></div>`;
  if(assetTab==="kits"){                     // tools/kits.py: tried = a video uses any of the kit's pieces
    g.style.setProperty("--cw","340px");
    g.innerHTML=items.map(a=>`<div class="card kit${un(a)}" style="cursor:default"><div class="t">
        <b>${esc(a.name)}</b><span class="tag ${a.used.length?"okt":""}">${a.used.length?`${ic("check",12)} tried`:"not tried yet"}</span>
        <small>${esc(a.sub)}</small>
        <div class="kitp">${Object.entries(a.pieces).map(([k,v])=>`<div><i>${esc(k)}</i> ${v.map(x=>`<code>${esc(x)}</code>`).join(" ")}</div>`).join("")}</div>
        ${a.used.length?`<div class="used">${a.used.map(n=>`<a href="#${esc(n)}" title="uses ${esc(a.by[n].join(", "))}">${esc(n)}</a>`).join(", ")}</div>`
          :`<div class="used none">no video uses it yet: try it in your next one</div>`}</div></div>`).join("")||`<p class="note">Nothing matches.</p>`;
    g.querySelectorAll(".used a").forEach(x=>x.onclick=e=>e.stopPropagation());
    return;
  }
  if(AUDIO_TABS.includes(assetTab)){
    g.style.setProperty("--cw","300px");
    const groups={}; items.forEach(a=>(groups[a.sub]=groups[a.sub]||[]).push(a));
    g.innerHTML=Object.keys(groups).sort().map(k=>head(k,groups[k].length)+
      groups[k].map(a=>`<div class="card${un(a)}" style="cursor:default"><div class="t"><b title="${esc(a.name)}">${esc(a.name)}</b>
        ${a.mode?`${a.default?`<span class="tag okt">your setting</span>`:""}<small>${esc(a.what)}</small>`:""}${usedHtml(a)}
        ${a.audio?`<audio controls preload="none" src="${a.audio}" style="width:100%;height:32px;margin-top:6px"></audio>`:""}</div></div>`).join("")).join("")
      ||`<p class="note">Nothing matches.</p>`;
    return;
  }
  g.style.setProperty("--cw",assetTab==="sets"?"300px":"170px");
  g.style.setProperty("--ar",SQUARE.includes(assetTab)?"1/1":"3/4");
  g.innerHTML=items.map((a,i)=>{
    let pic;
    const lk=assetTab==="sets"?shownLook(a):null, pics=lk?lk.pics:a.pics;
    if(assetTab==="sets") pic=pics.length?`<div class="strip">${pics.map(p=>`<div style="background-image:url('${p}')"></div>`).join("")}</div>`
                                         :`<div class="pic" style="aspect-ratio:27/16">no picture yet${lk&&lk.slug?" in this look":""}</div>`;
    else pic=`<div class="pic${["models","props","creatures"].includes(assetTab)?" cover":""}" style="${a.pics[0]?`background-image:url('${a.pics[0]}')`:""}">${a.pics[0]?"":"no picture yet"}</div>`;
    // a set's look buttons: Default first, a dot on the looks a video uses, dashed = no picture yet
    const looks=lk?`<div class="looks" role="group" aria-label="Looks of ${esc(a.name)}">${a.looks.map(l=>`<button type="button" data-look="${esc(l.slug)}"
        class="${l===lk?"on":""}${l.pics.length?"":" nopic"}" aria-pressed="${l===lk}"
        title="${esc(l.label)}: ${esc(lookCode(l.look))}${l.used.length?"\nused in "+esc(l.used.join(", ")):""}${l.pics.length?"":"\nno picture yet: Draw missing pictures"}">${esc(l.label)}${l.used.length?`<span class="u"></span>`:""}</button>`).join("")}</div>`:"";
    const sub=assetTab==="sets"?`<span class="tag" style="margin:0 4px 0 0">${esc(a.source)}</span><span class="tag" style="margin:0 4px 0 0">${esc(a.look)}</span> ${esc(a.sub)}`
             :assetTab==="models"?`${esc(a.sub)} &middot; id ${esc(a.id)}`:esc(a.sub);
    const r=role[i]||"", open=openFam.has(a.name), n=r==="fam"?kids[a.name].length:0;
    if(r==="fam") pic=pic.replace(/<\/div>$/,`${a.pics[0]?`<button class="zoom" title="Enlarge the picture">&#x2922;</button>`:""}</div>`);
    const badge=r==="fam"?`<span class="tag vtag">${open?"hide variants &#9652;":`+${n} variant${n>1?"s":""} &#9662;`}</span>`
               :r==="var"?`<span class="tag vtag">variant of ${esc(a.variant_of)}</span>`:"";
    const key=assetTab==="models"?a.id:lk?`${a.name}@${lk.slug||"default"}`:a.name;
    const busy=redrawing&&redrawing.tab===assetTab&&(redrawing.name===key||redrawing.name===a.name);
    const rd=REDRAW.includes(assetTab)?`<button class="redraw" data-redraw="${esc(key)}" title="Draw ${lk?"this look's pictures":"this picture"} again">${ic("redo",13)} Redraw</button>`:"";
    const v3=assetTab==="sets"?`<button class="v3btn" data-set3d="${esc(a.name)}" title="Spin around this set in 3D${lk&&lk.slug?" ("+esc(lk.label)+")":""}">3D</button>`:"";
    const of=a.own_faces?`<span class="tag" title="assets/avatars_classic/${esc(a.name)}/faces: always used for this character">own faces</span>`:"";
    const cr=a.crowd?`<a class="tag crowdtag" href="#@settings/crowd" title="${a.crowd==="shared"?"In the shared background crowd (bounce/moves/crowd.py): walks by in every video":"You added it to the background crowd: it walks by in your videos. Change it in Settings > Crowd"}">${ic("user",11)} crowd</a>`:"";
    const made=fam&&a.name===ncNew?" made":"";            // the character just made with the form
    return `<div class="card${r?" "+r:""}${r==="fam"&&open?" open":""}${busy?" drawing":""}${made||un(a)}" data-i="${i}">${rd}${v3}${pic}<div class="t"><b title="${esc(a.name)}">${esc(a.name)}</b>${badge}${of}${cr}<small>${sub}</small>${looks}${usedHtml(a)}</div></div>`}).join("")
    ||`<p class="note">Nothing matches.</p>`;
  g.querySelectorAll(".used a,.crowdtag").forEach(x=>x.onclick=e=>e.stopPropagation());
  g.querySelectorAll("[data-set3d]").forEach(b=>b.onclick=e=>{e.stopPropagation();
    const a=items[+b.closest(".card").dataset.i], lk=shownLook(a);
    open3d(a.name, lk?{looks:a.looks.map(l=>({label:l.label, slug:l.slug})), slug:lk.slug,
      onLook:s=>{setLook[a.name]=s; renderGrid()}}:{})});
  g.querySelectorAll("[data-look]").forEach(b=>b.onclick=e=>{e.stopPropagation();
    const a=items[+b.closest(".card").dataset.i]; setLook[a.name]=b.dataset.look; renderGrid();
    const nb=g.querySelector(`.card[data-i="${items.indexOf(a)}"] [data-look="${CSS.escape(b.dataset.look)}"]`); if(nb) nb.focus()});
  g.querySelectorAll("[data-redraw]").forEach(b=>b.onclick=async e=>{e.stopPropagation();
    const name=b.dataset.redraw, tab=assetTab;
    const r=await (await fetch("/api/previews",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},
      body:JSON.stringify({kind:tab,name})})).json();
    if(r.error) return alert(r.error);
    redrawing={tab,name}; renderGrid(); pollPreviews()});
  if($("#pvbtn")) g.querySelectorAll("[data-redraw]").forEach(b=>b.disabled=$("#pvbtn").disabled);
  const mc=g.querySelector(".card.made"); if(mc&&ncScroll){ncScroll=false; mc.scrollIntoView({block:"center"})}
  g.querySelectorAll(".card").forEach(c=>c.onclick=e=>{const a=items[+c.dataset.i];
    if(c.classList.contains("fam")&&!e.target.closest(".zoom")){openFam.has(a.name)?openFam.delete(a.name):openFam.add(a.name); renderGrid(); return}
    const lk=assetTab==="sets"?shownLook(a):null, pics=lk?lk.pics:a.pics;
    if(!pics.length) return;
    S.gallery=pics; S.caps=pics.map((_,k)=>a.name+(lk&&lk.slug?" ("+lk.label+")":"")+(assetTab==="sets"?" - "+VIEWS[k]:assetTab==="characters"?(k?" - close-up":" - full body"):""));
    openLb(0)});
}
// a look as a beat's plan.json "look" takes it ({"base": "night", "v2": true} -> "night", or the JSON)
function lookCode(l){if(!l) return ""; const ks=Object.keys(l); return ks.length===1&&ks[0]==="base"?`"look": "${l.base}"`:`"look": ${JSON.stringify(l)}`}
// the 3D set viewer (tools/set3d.js + three.js), loaded the first time it's opened
function open3d(name,opts){import("/set3d.js").then(m=>m.open(name,opts)).catch(e=>alert("The 3D viewer couldn't load: "+e.message))}
async function pollPreviews(first){
  clearTimeout(S.pollT);
  const s=await (await fetch("/api/previews")).json(), b=$("#pvbtn"), o=$("#pvlog");
  if(!b) return;
  if(s.log&&(s.running||!first)){o.style.display="block"; o.textContent=s.log; o.scrollTop=o.scrollHeight}
  b.disabled=s.running; b.textContent=s.running?"Drawing... (you can keep browsing)":"Draw missing pictures";
  if($("#pvclr")) $("#pvclr").disabled=s.running;
  document.querySelectorAll("[data-redraw]").forEach(x=>x.disabled=s.running);    // one drawing job at a time
  if(s.running) S.pollT=setTimeout(()=>pollPreviews(),2500);
  else if(!first){redrawing=null; const q=assetQ; showAssets(assetTab).then(()=>{assetQ=q; showMade()})}
  else redrawing=null;
}

// ------------------------------------------------ New character (Assets > Characters): POST /api/character runs
// new_character.py, then the server draws the pictures with the Redraw job, so progress shows the same way
let ncInfo=null, ncShown=false, ncV=null, ncNew="", ncScroll=false, ncLb=false, ncBusy=false;
const NC_PARTS=["shirt","pants","hair"];
const ncDefault=()=>({name:"",role:"",like:"ben",variant_of:"",skin:"",height:null,bald:false,copy_user:"",
  shirt:{mode:"keep",from:"",id:""},pants:{mode:"keep",from:"",id:""},hair:{mode:"keep",from:"",id:""}});
// once the pictures are drawn: open the new character's pictures, like clicking its card
function showMade(){
  if(!ncLb||assetTab!=="characters") return; ncLb=false;
  const a=(assetData.characters||[]).find(x=>x.name===ncNew);
  if(!a||!a.pics.length) return;
  S.gallery=a.pics; S.caps=a.pics.map((_,k)=>a.name+(k?" - close-up":" - full body")); openLb(0);
}
async function openNewChar(){
  const box=$("#ncform"); if(!box) return;
  if(!ncInfo) ncInfo=await (await fetch("/api/character")).json();
  if(!ncV) ncV=ncDefault();
  ncShown=true; box.hidden=false; $("#ncbtn").disabled=true;
  const thumbs={}; (assetData.characters||[]).forEach(a=>thumbs[a.name]=a.pics[0]||"");
  const cast=ncInfo.cast, key=ncInfo.roblox_key;
  const sel=(id,val,blank,label)=>`<select id="${id}"${label?` aria-label="${esc(label)}"`:""}>${blank?`<option value="">${esc(blank)}</option>`:""}${cast.map(n=>`<option${n===val?" selected":""}>${esc(n)}</option>`).join("")}</select>`;
  const th=id=>`<span class="ncthumb" id="${id}"></span>`;
  const part=p=>{const v=ncV[p], lbl={shirt:"Shirt",pants:"Pants",hair:"Hair and hats"}[p];
    return `<div class="sl ncpart" data-part="${p}">${lbl}
      <div class="ncseg">${[["keep","Keep"],["from","From a cast member"],["id","Roblox catalog id"]].map(([m,t])=>
        `<label class="sr"><input type="radio" name="nc-${p}" value="${m}"${v.mode===m?" checked":""}${m==="id"&&!key?" disabled":""}> ${t}</label>`).join("")}</div>
      <div class="crow" data-show="from">${sel("nc-"+p+"-from",v.from||"ben","",lbl+" from")}${th("nc-"+p+"-th")}</div>
      <div class="crow" data-show="id"><input id="nc-${p}-id" aria-label="${lbl}: Roblox catalog id" value="${esc(v.id)}" inputmode="numeric" spellcheck="false"
        placeholder="${p==="hair"?"ids, separated by commas":"like 6456894334"}"></div></div>`};
  box.innerHTML=`<div class="nchead"><b>New character</b><small>Makes a character you can use in any video by its name. It runs
      <code>new_character.py</code>, then draws its pictures (about a minute). The steps are in CHARACTERS.md.</small></div>
    <div class="ncgrid">
      <label class="sl">Name<input id="nc-name" value="${esc(ncV.name)}" maxlength="24" spellcheck="false" autocomplete="off" placeholder="like coach_bob">
        <small id="nc-name-msg">Small letters, numbers and _. This is what a video's cast uses.</small></label>
      <label class="sl"><span>Who they are <small>(optional)</small></span><input id="nc-role" value="${esc(ncV.role)}" maxlength="80" placeholder="like the gym coach"></label>
      <div class="sl">Start from<div class="crow">${sel("nc-like",ncV.like,"","Start from")}${th("nc-like-th")}</div>
        <small>Everything you don't change comes from this character.</small></div>
      <div class="sl ncvar"><span>Variant of <small>(optional)</small></span><div class="crow"><select id="nc-variant" aria-label="Variant of">
          <option value="">No, a new character</option>${cast.filter(n=>!(ncInfo.variant_of||{})[n]).map(n=>`<option${n===ncV.variant_of?" selected":""}>${esc(n)}</option>`).join("")}</select>${th("nc-variant-th")}</div>
        <small id="nc-var-msg"></small></div>
      <div class="sl ncdim">Skin<div class="ncsw">
        <button type="button" class="ncs same" data-skin="" title="The same as the starting character">Same</button>
        ${Object.entries(ncInfo.skins).map(([n,c])=>`<button type="button" class="ncs" data-skin="${esc(n)}" title="${esc(n)}" style="background:${esc(c)}"></button>`).join("")}
        <input type="color" id="nc-hex" value="${/^#[0-9a-f]{6}$/i.test(ncV.skin)?esc(ncV.skin):"#e0ac86"}" title="Any colour"></div>
        <small id="nc-skin-msg"></small></div>
      ${NC_PARTS.map(part).join("")}
      <div class="sl ncdim"><label class="sr"><input type="checkbox" id="nc-bald"${ncV.bald?" checked":""}> Bald <small>(no hair or hats)</small></label></div>
      <label class="sl ncdim"><span>Height <span class="sv" id="nc-hv"></span></span>
        <input type="range" id="nc-height" min="${ncInfo.height[0]}" max="${ncInfo.height[1]}" step="0.01">
        <small>1.0 is a kid, 1.1 to 1.2 a grown-up.</small></label>
      <label class="sl"><span>Copy a Roblox user <small>(optional)</small></span><input id="nc-user" value="${esc(ncV.copy_user)}" maxlength="20" spellcheck="false"${key?"":" disabled"} placeholder="a Roblox username">
        <small>Copies what that account is wearing, skin and height too, so the fields above are not used.</small></label>
    </div>
    ${key?`<p class="note">Catalog ids and copying a user download from Roblox with your ROBLOX_API_KEY.</p>`
      :`<p class="note">Catalog ids and copying a user need a free ROBLOX_API_KEY in keys.env. The steps are in CHARACTERS.md, "Use any Roblox item". The cast's clothes work without it.</p>`}
    <div class="ncerr" id="nc-err" hidden></div>
    <div class="ncbtns"><button class="sm" id="nc-go">Make character</button><button class="sm ghost" id="nc-x">Cancel</button></div>`;
  const q=s=>box.querySelector(s);
  const sync=()=>{
    const u=!!ncV.copy_user.trim();
    const keepOn=["nc-name","nc-user","nc-variant"];       // a copied user can still be a variant of someone
    box.querySelectorAll(".ncgrid>*").forEach(el=>{if(!keepOn.some(id=>el.contains(q("#"+id)))) el.classList.toggle("off",u)});
    box.querySelectorAll(".ncgrid input,.ncgrid select,.ncgrid button").forEach(el=>{
      if(keepOn.includes(el.id)) return;
      const p=el.closest(".ncpart"), hairOff=p&&p.dataset.part==="hair"&&ncV.bald;
      el.disabled=u||hairOff||(el.type==="radio"&&el.value==="id"&&!key)});
    NC_PARTS.forEach(p=>{const d=q(`[data-part=${p}]`);
      d.querySelectorAll("[data-show]").forEach(x=>x.hidden=x.dataset.show!==ncV[p].mode);
      d.classList.toggle("off",u||(p==="hair"&&ncV.bald));
      q(`#nc-${p}-th`).style.backgroundImage=thumbs[ncV[p].from||"ben"]?`url('${thumbs[ncV[p].from||"ben"]}')`:""});
    q("#nc-like").value=ncV.like;
    q("#nc-like-th").style.backgroundImage=thumbs[ncV.like]?`url('${thumbs[ncV.like]}')`:"";
    const vb=ncV.variant_of;
    q("#nc-variant-th").style.backgroundImage=vb&&thumbs[vb]?`url('${thumbs[vb]}')`:"";
    q("#nc-var-msg").textContent=vb?`Another outfit or look of ${vb}: grouped with ${vb} on this page${u?"":", and it starts from them unless you pick another start"}.`
      :"Pick a character to make another outfit or look of them (like dad_beach for dad).";
    box.querySelectorAll(".ncs").forEach(b=>b.classList.toggle("on",b.dataset.skin===ncV.skin));
    q("#nc-hex").classList.toggle("on",/^#/.test(ncV.skin));
    q("#nc-skin-msg").textContent=ncV.skin||"The same as "+ncV.like+".";
    const h=ncV.height??(ncInfo.heights[ncV.like]||1);
    q("#nc-height").value=h; q("#nc-hv").textContent=Number(h).toFixed(2)+(ncV.height==null?" (like "+ncV.like+")":"");
    // the name, checked as it's typed (the server checks again)
    const n=ncV.name.trim(), taken=cast.includes(n)||(assetData.characters||[]).some(a=>a.name===n);
    const bad=!n?"":!/^[a-z]/.test(n)?"Start with a small letter.":!/^[a-z][a-z0-9_]*$/.test(n)?"Only small letters, numbers and _.":taken?"There is already a character called "+n+".":"";
    q("#nc-name-msg").textContent=bad||(n?"Free to use.":"Small letters, numbers and _. This is what a video's cast uses.");
    q("#nc-name-msg").className=bad?"bad":n?"good":"";
    q("#nc-go").disabled=ncBusy||!n||!!bad;
  };
  q("#nc-name").oninput=e=>{ncV.name=e.target.value; sync()};
  q("#nc-role").oninput=e=>{ncV.role=e.target.value};
  q("#nc-like").onchange=e=>{ncV.like=e.target.value; sync()};
  q("#nc-variant").onchange=e=>{const b=e.target.value, was=ncV.variant_of; ncV.variant_of=b;
    if(b) ncV.like=b;                                       // a variant starts from its character
    const n=q("#nc-name");                                  // and its name from theirs: dad -> dad_
    if(b&&(!ncV.name.trim()||ncV.name===was+"_")){ncV.name=b+"_"; n.value=ncV.name; n.focus(); n.setSelectionRange(n.value.length,n.value.length)}
    else if(!b&&ncV.name===was+"_"){ncV.name=""; n.value=""}
    sync()};
  q("#nc-user").oninput=e=>{ncV.copy_user=e.target.value; sync()};
  q("#nc-bald").onchange=e=>{ncV.bald=e.target.checked; sync()};
  q("#nc-height").oninput=e=>{ncV.height=+e.target.value; sync()};
  q("#nc-hex").oninput=e=>{ncV.skin=e.target.value.toUpperCase(); sync()};
  box.querySelectorAll(".ncs").forEach(b=>b.onclick=()=>{ncV.skin=b.dataset.skin; sync()});
  NC_PARTS.forEach(p=>{
    box.querySelectorAll(`[name=nc-${p}]`).forEach(r=>r.onchange=()=>{ncV[p].mode=r.value; if(r.value==="from"&&!ncV[p].from) ncV[p].from=q(`#nc-${p}-from`).value; sync()});
    q(`#nc-${p}-from`).onchange=e=>{ncV[p].from=e.target.value; sync()};
    q(`#nc-${p}-id`).oninput=e=>{ncV[p].id=e.target.value};
  });
  q("#nc-x").onclick=()=>{ncShown=false; box.hidden=true; $("#ncbtn").disabled=false};
  q("#nc-go").onclick=()=>makeChar(q, sync);
  sync();
}
async function makeChar(q, sync){
  const v=ncV, body={name:v.name.trim()};
  if(v.variant_of) body.variant_of=v.variant_of;
  if(v.copy_user.trim()) body.copy_user=v.copy_user.trim();
  else {
    Object.assign(body,{like:v.like, role:v.role.trim(), skin:v.skin, bald:v.bald});
    if(v.height!=null) body.height=v.height;
    NC_PARTS.forEach(p=>{if(p==="hair"&&v.bald) return;
      if(v[p].mode==="from") body[p+"_from"]=v[p].from;
      if(v[p].mode==="id") body[p]=v[p].id.trim()});
  }
  const err=q("#nc-err"), go=q("#nc-go");
  ncBusy=true; sync(); go.textContent="Making the character..."; err.hidden=true;
  let r;
  try{
    r=await (await fetch("/api/character",{method:"POST",headers:{"X-Dashboard":"1","Content-Type":"application/json"},body:JSON.stringify(body)})).json();
  }catch(e){r={error:"The dashboard didn't answer: "+e.message}}
  ncBusy=false;
  if(r.error){
    go.textContent="Make character"; sync();
    err.hidden=false;
    err.innerHTML=`${ic("alert",15)} <span>${esc(r.error)}</span>${r.raw?`<details><summary>What new_character.py said</summary><pre>${esc(r.raw)}</pre></details>`:""}`;
    return;
  }
  // made: close the form, show the new card (search and filters cleared so it's there) and follow its drawing
  ncV=null; ncShown=false; ncNew=r.name; ncScroll=true; ncLb=true; ncInfo=null;
  assetQ=""; useF=""; redrawing={tab:"characters",name:r.name};
  await showAssets("characters");
  if(!r.running){redrawing=null; showMade()}
}

export {showAssets};
