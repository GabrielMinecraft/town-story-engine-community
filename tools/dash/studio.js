/* The Studio page: a little pixel-art office of the pipeline, drawn on a canvas.
 *
 * An ES module like the rest of tools/dash/: the router (main.js) calls showStudio(), and calls S.studioStop
 * (set here) when you leave the page. tools/dashsrv/server.py serves it from disk on every load, so a change shows
 * after a browser refresh (no restart), exactly like the page itself.
 */

import {S, $, esc, store, ic, dur, setNav, gameOn, chimeOn, smooth, setHTML, whenIdle} from "./core.js";
import {dialog} from "./dialog.js";
import {renderList} from "./list.js";
import {ISTL} from "./ideas.js";
import {makeLook} from "./studio_look.js";

// ------------------------------------------------ studio: a little pixel office of the pipeline
async function showStudio(){
  S.current=null; setNav("studio"); renderList(false);
  $("#main").innerHTML=`<div class="page studio">
    <div class="phead"><div><h1>Studio</h1>
      <p class="sub">A cartoon office of how your videos get made. The video characters, notes and yellow <b style="color:var(--accent)">!</b> are your real work.</p></div>
      <div class="grow"></div>
      <div class="stu-ctrls">
        <span class="stu-floors" id="stuFloors" role="group" aria-label="Floors (Page Up / Page Down)"></span>
        <button class="sm" id="stuZoomOut" hidden title="See the whole office again (Esc)">Zoom out</button>
        <button class="ghost sm" id="stuPause" aria-pressed="false" title="Pause the cartoon office">Pause</button>
        <button class="ghost sm" id="stuSpeed" title="Change how fast the cartoon moves">1&times; speed</button>
        <button class="ghost sm" id="stuSound" aria-pressed="false" title="Tiny footsteps and typing sounds">Sound: off</button>
        <button class="ghost sm" id="stuFit" aria-pressed="false" title="Shrink the office to fit your screen">Fit screen</button>
        <button class="ghost sm" id="stuListBtn" aria-pressed="false" aria-controls="stuMobile" aria-label="List view" title="List view: the office as a list in words, each room's lamp, who works there, its videos and the rewards">List</button>
        <button class="ghost sm" id="stuGuideBtn" title="How to read the office">Guide</button>
      </div></div>
    <div class="studio-grid">
      <div>
        <div class="stu-live idle" id="stuLive"><span class="dot"></span><span>Reading your videos...</span></div>
        <div class="stu-today" id="stuToday"><b>Today at the studio</b><span>reading your videos...</span></div>
        <div class="stu-notice" id="stuNotice" aria-live="polite">Director: starting the day.</div>
        <div class="stu-render" id="stuRender" hidden></div>
        <div class="stu-stage">
          <div class="stu-wrap"><div class="stu-opening" id="stuOpening" aria-hidden="true"><i class="stu-lamp a"></i><span>Opening the office...</span></div><canvas id="stuCv" width="1680" height="1470" tabindex="0" aria-label="Top-down pixel office. Click a video character to approve a stop, run a check or start a preview for that video, a person for their job, an idea note in Ideas for the ideas page, or a room to see what that team has. Hover for labels. With the keyboard, use the arrow keys to move and Enter to open. The List button above (List view) shows the same office as a list in words."></canvas></div>
          <div class="stu-cheer" id="stuCheer" hidden role="region" aria-labelledby="stuCheerHead"></div>
          <div class="stu-power" id="stuPower" hidden><div class="sign"><b>POWER CUT</b><span>The dashboard server isn't answering.<br>Trying again in a few seconds...</span></div></div>
          <div class="stu-guide" id="stuGuide" hidden><div class="stu-guide-card" role="dialog" aria-labelledby="stuGuideH">
            <h2 id="stuGuideH">Welcome to the studio</h2>
            <p class="note" style="margin:0 0 10px">This is a little cartoon office of how your videos get made. Here is how to read it:</p>
            <ul>
              <li><b>Rooms</b> are the steps a video goes through, from Ideas to Upload.</li>
              <li><b>The little people</b> are the team (a cartoon). Click one for their job.</li>
              <li><b>Video characters</b> are your real videos. Click one to approve a stop, run <code>check</code> or start a preview without leaving the office.</li>
              <li><b>Yellow !</b> means real work is waiting on you. Click it to deal with it here.</li>
              <li><b>Grey shirts</b> are the assistant's real helpers (its agents). A blue spinner over one means it saved its work in the last 10 minutes: a review round, a <code>plan.json</code>, a cast sheet, a set. Click it to see which file.</li>
              <li><b>Lamps over rooms:</b> <span class="stu-lamp g"></span> working, <span class="stu-lamp a"></span> busy, <span class="stu-lamp r"></span> waiting on you, <span class="stu-lamp o"></span> quiet.</li>
              <li><b>Lights:</b> a quiet room has its lights off. The windows and lighting follow your computer's clock, from morning to night, and the office dresses up for the holidays.</li>
              <li><b>Click a room to zoom in</b> (Esc or a click in a corridor zooms back out). Some walls show real numbers: the Archive's books are your uploads, the Study's binders your traps log, the Review whiteboard your open notes and the Growth TV how long viewers stayed.</li>
              <li><b>The brass plates</b> along the corridor upstairs are the wall of fame: one for every fork in <code>CREDITS.md</code> that gave the engine a piece. Hover one for who and what; click for the full list.</li>
              <li><b>Floors:</b> the office has three. The ground floor, where the Studio opens, is production: the videos move along it from Ideas to Upload. Upstairs are the offices (yours, Control, Review, the Study, the Archive, Growth, the Planning office and the Screening room), and the Machine room and the Storage vault are in the basement. The buttons over the office (or Page Up and Page Down, or a click on the lift at the end of the hall: its top half goes up, its bottom half down) change floors, and each button shows its rooms' lamps and how many are waiting on you. People take the lift between them.</li>
              <li><b>The Idea garden</b>, after Upload, has a plant for every idea you keep: a seed when it's new, a seed in a pot for maybe, a sprout when it's up next and a bloom once it's made into a video (blooms stay). The compost heap holds the dropped ones. An idea saved for a date has a little calendar tag on a stake, red once it's time to start it. Hover a plant for its idea; click it to open it on the Ideas page.</li>
              <li><b>The Screening room</b>, upstairs by Growth, has two screens: the newest <b>Compare two looks</b> from a video's Beats tab plays on them, look A on the left and B on the right. Hover a screen for which look it is; click it to open the comparison. The projector at the back runs while a comparison renders.</li>
              <li><b>The Planning office</b>, upstairs next to the Screening room, looks ahead (the Control room's calendar looks back): a corkboard of this month and the next two with a pin for everything coming up. Blue is an upload scheduled in the ledger, yellow an idea saved for a date (red once it's time to start it)${gameOn()?', a sandy week a planned break and green this week\'s challenge':''}. The flip calendar on the table counts the days to the next one. Hover a pin for what it is; click it to open it.</li>
              <li><b>The Machine room</b>, down in the basement, is this computer: the gauge on its wall is the disk (amber when space gets low, blinking red when a render could run out), the server lights blink fast while Blender renders, and each machine along the wall is one thing <code>setup_check.py</code> looks for, broken and smoking if it's missing.</li>
              <li><b>The Storage vault</b>, next to the Machine room, has a box on the shelves for every video, as big as the video is on disk (the biggest on the bottom shelves). A box glows when cleaning up its render leftovers would free a lot, is taped shut while its video renders and has its flaps open until the video is finished. The sign by the door is the space on disk and what cleanup would free. Hover a box for its numbers; click it to clean it up (it asks first).</li>
              <li${gameOn()?'':' hidden'}><b>The calendar in the Control room</b> is your weekly streak: green weeks had a video out, a beach umbrella is a planned break, yellow is the month's free week, and this week is circled.</li>
              <li><b>Little celebrations:</b> when you mark a video uploaded, confetti falls in the Archive and the team hops to its feet; when a render finishes, the bell on the Render floor rings. With <b>Sound: on</b> you hear them too. With reduced motion there's no confetti or hopping and the bell doesn't swing; Office chatter still says it. The office starts paused. After Resume (remembered), people appear at their destinations without walking.</li>
              <li><b>The night shift:</b> from about 9 pm the team goes home one by one and comes back between 7 and 8:30 in the morning. Anyone with something waiting on you stays (or comes back in), and so does a busy agent. Point at an empty desk to see whose it is and when they're back.</li>
              <li><b>Colours:</b> the floors and walls follow your dashboard theme (Settings &gt; Appearance). The lamps and the lantern gold never change.</li>
              <li><b>Red light turning in the Study:</b> the Health page's picture check found a new problem in a finished video. Click the Study, then open Health.</li>
              <li><b>Grey shirts</b> are our real agents (<code>.claude/agents/</code>): the scriptwriter, reviewer, stager and the rest, at the desks where they do their work. Hover one for its model and job.</li>
              <li${gameOn()?'':' hidden'}><b>Golden Lantern rewards:</b> a lantern hangs on a room's brass hook once its work earns one, your office shelf gets a trophy for each kind of milestone (bronze, silver, then gold; click your office for <b>everything still to earn</b> and how close you are), the frames on your office wall fill with a certificate for each first step (first voice, first upload and the rest), the Ideas room's whiteboard has this week's challenge pinned up (green once done), the Growth plaque names your best-retention video (with a bronze, silver or gold medal under it for each hook type you've mastered), and Growth keeps your <b>records</b> (quickest idea to upload, cleanest first check, best script score). A first clean script (scriptcheck passed before the voice, scorecard 15+) lights the Script room, and 5 problems fixed (check problems, or guessed caption words moved into place) light the Study. New ones sparkle once. Hover a piece to see what it was for.</li>
            </ul>
            <p class="note" style="margin:0 0 12px">Keyboard: Tab to the office, use the arrow keys to move, and press Enter to open.</p>
            <button class="ghost sm" id="stuGuideOk">Got it, let's look</button>
          </div></div>
        </div>
        <p class="note stu-hint">Click a <b style="color:var(--accent)">video character</b> to approve, check or preview it right here, or a person, a note or a room to see more. Click a room to zoom in on it; Esc or a corridor zooms back out. Ctrl-click a video for its full page.</p>
        <div class="stu-legend"><span><i class="stu-lamp g"></i> working</span><span><i class="stu-lamp a"></i> busy</span><span><i class="stu-lamp r"></i> waiting on you</span><span><i class="stu-lamp o"></i> quiet</span></div>
        <div class="stu-mobile" id="stuMobile" role="region" aria-label="The office as a list"></div>
        <div class="stu-card stu-who" id="stuWho"><p class="role" style="margin:0">Pick a video, a person or a room.</p></div>
        <p class="vh" id="stuSay" role="status"></p>
      </div>
      <aside>
        <details class="stu-card first" open><summary><h2>Waiting on you</h2><span class="stu-sum-n" id="stuNeedsN"></span></summary><div id="stuNeeds" style="margin-top:8px"><p class="note" style="margin:0">Reading your videos...</p></div></details>
        <details class="stu-card" open><summary><h2>Studio log</h2></summary><ul class="stu-log" id="stuLog" style="margin-top:8px"><li>Reading your videos...</li></ul></details>
        <details class="stu-card"><summary><h2>Office chatter</h2></summary><ul class="stu-log" id="stuComms" style="margin-top:8px"><li>Quiet for now.</li></ul></details>
        <details class="stu-card"><summary><h2>Pipeline</h2></summary><div class="stu-flow" id="stuFlow" style="margin-top:10px"></div><p class="note" style="margin:10px 0 0">Every stop waits for your OK. Click a step to see the videos there.</p></details>
        <details class="stu-card"><summary><h2>House rules</h2></summary><ol class="stu-rules" id="stuRules" style="margin-top:10px"></ol></details>
      </aside>
    </div></div>
    <div class="stu-tip" id="stuTip"></div>`;
  startStudio();
}

function startStudio(){
  /* ---------------- office canvas engine (adapted from kimcm86's studio/office.html) ---------------- */
  const SC=3, W=560, H=490;
  const cv=$("#stuCv"), g=cv.getContext("2d");
  g.imageSmoothingEnabled=false;
  const P=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(Math.round(x),Math.round(y),w,h);};
  const REDUCED=!!(window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches);

  /* ---------------- rooms (office pixels) ---------------- */
  const HALL_X=8, OF=0, GF=1;                            // the offices floor (upstairs) and the ground floor
  const CORS=[158,322];                                  // the ground floor's corridors (the cart, the night exit)
  const ROOMS=[
   {id:'ceo',  n:'You',      title:'You (the boss)', x:16,y:4,w:180,h:112,row:0,fl:0, floor:'carpet', wall:'#7a2e25',
    lead:'You', job:['Approve each stop when it looks right','Pick which ideas to make next','Watch the video and listen to the voice before upload'], out:[]},
   {id:'gm',   n:'Control',  title:'Control room', x:196,y:4,w:180,h:112,row:0,fl:0, floor:'wood', wall:'#6d4c2e',
    lead:'Director (Claude main session)', job:['Turn an idea or script into work orders','Fix review notes and check staging','Run voice, renders and upload prep'], out:['scripts/','my-notes/']},
   {id:'legal',n:'Review',   title:'Review desk', x:376,y:4,w:180,h:112,row:0,fl:0, floor:'wood', wall:'#5b4a7a',
    lead:'Review lead', job:['Show every stop and note that waits for you','Keep track of open notes and fixes','Send each video back for a re-check after a fix'], out:['review.json']},
   {id:'study',n:'Study',    title:'Study & notes', x:16,y:136,w:180,h:112,row:1,fl:0, floor:'green', wall:'#3e6b3a',
    lead:'Lead: Director', job:['Read the staging-issues log before staging','Keep the house style in STORY_PIPELINE.md','Write down each trap so it is not hit twice'], out:['my-notes/staging-issues.md']},
   {id:'arch', n:'Archive',  title:'Archive', x:196,y:136,w:180,h:112,row:1,fl:0, floor:'light', wall:'#5a5f66',
    lead:'Keeper: Director', job:['Keep the video ledger row by row','Store out.mp4 paths and upload status','Keep past scripts and plans'], out:['my-notes/video-ledger.md']},
   {id:'meet', n:'Ideas',    title:'Ideas room', x:16,y:4,w:135,h:144,row:0,fl:1, floor:'blue', wall:'#2d4a5e',
    lead:'Pitch: Director', job:['Pitch ideas with a rule and a hook','Check each pitch against videos already made','Save every pitch to the ideas backlog'], out:['my-notes/ideas.json']},
   {id:'plan', n:'Pre-pro',  title:'Pre-production', x:151,y:4,w:135,h:144,row:0,fl:1, floor:'check', wall:'#3f6fb5',
    lead:'Story lead', job:['Premise, beats, hook and ending','Pre-production docs before any render','Decide what sets and characters the script needs'], out:['preprod/','scripts/<name>.md']},
   {id:'script',n:'Script',  title:'Script room', x:286,y:4,w:135,h:144,row:0,fl:1, floor:'check', wall:'#3f6fb5',
    lead:'Script lead', job:['Write the 40-150 s script','Short lines, easy to say and animate','Every line names something the camera can show'], out:['script.txt']},
   {id:'sound',n:'Voice',    title:'Voice booth', x:421,y:4,w:135,h:144,row:0,fl:1, floor:'check', wall:'#c86a1c',
    lead:'Voice lead', job:['Narration with the free voice by default','Word timings for every beat','Keep the voice louder than the music'], out:['audio/vo.wav','timings.json']},
   {id:'rvc',  n:'Cast',     title:'Cast room', x:421,y:168,w:135,h:144,row:1,fl:1, floor:'check', wall:'#a8457f',
    lead:'Cast lead', job:['Cast sheet: who is in the video','Faces, outfits, hands, cropping','Make sure nobody is hidden or tiny'], out:['cast_sheet.jpg']},
   {id:'rndv', n:'Sets lab', title:'Sets & animation lab', x:286,y:168,w:135,h:144,row:1,fl:1, floor:'lab', wall:'#1f8a76',
    lead:'Sets lead (animation)', job:['Build sets and props the script asks for','Smooth moves: anticipation, follow-through','Reuse models from assets/models first'], out:['bounce/render/setlib/','assets/models/']},
   {id:'rndc', n:'Character',title:'Character lab', x:151,y:168,w:135,h:144,row:1,fl:1, floor:'lab', wall:'#1f8a76',
    lead:'Character lead', job:['Build a new character when the script needs one','Outfits, faces and poses','Keep the cast sheet up to date'], out:['new_character.py','CHARACTERS.md']},
   {id:'rvv',  n:'Staging',  title:'Staging & storyboard', x:16,y:168,w:135,h:144,row:1,fl:1, floor:'check', wall:'#a8457f',
    lead:'Staging lead', job:['Every line plays in the place it names','No overlaps, no back-of-head shots','Storyboard sheets for your OK'], out:['sets_sheet.jpg','sheet_*.jpg']},
   {id:'prod', n:'Render',   title:'Render floor', x:16,y:332,w:180,h:144,row:2,fl:1, floor:'check', wall:'#c86a1c',
    lead:'Render lead', job:['Stage plan.json, then run check','Preview first, then the 1080x1920 final','Re-render only the beats that changed'], out:['plan.json','bounce/clips/<name>/']},
   {id:'copy', n:'Upload',   title:'Upload desk', x:196,y:332,w:180,h:144,row:2,fl:1, floor:'check', wall:'#55616e',
    lead:'Upload lead', job:['Thumbnail, title and description','Upload checklist and ledger status','You do the upload yourself'], out:['upload.json','thumbnail.jpg']},
   // the idea garden (#58): a plant per idea you keep, from GET /api/ideas `garden` (ideas.garden()), on the ground floor
   {id:'garden',n:'Garden',  title:'Idea garden', x:376,y:332,w:180,h:144,row:2,fl:1, floor:'green', wall:'#4f7a3a',
    lead:'Gardener', job:['A plant for every idea you keep','Seeds grow as ideas go from new to next to used','Dropped ideas go on the compost heap'], out:['my-notes/ideas.json']},
   {id:'grow', n:'Growth',   title:'Growth desk', x:376,y:136,w:180,h:112,row:1,fl:0, floor:'check', wall:'#5f8f2e',
    lead:'Growth lead', job:['Titles that tell the truth','Watch what the numbers say','No clickbait'], out:['my-notes/video-ledger.md']},
   // the Screening room (#92): two screens showing the newest of #81's side-by-side looks (GET /api/screening),
   // rows of seats, and a projector at the back that runs while a comparison renders. On the upstairs plot by Growth.
   {id:'screen',n:'Screening',title:'Screening room', x:376,y:268,w:180,h:208,row:2,fl:0, floor:'screen', wall:'#5a2a3a',
    lead:'Projectionist', job:['Show two looks of the same beats side by side','Play the newest comparison on the two screens','Run the projector while a comparison renders'], out:['bounce/clips/<name>/compare/']},
   // the Planning office (#91): a corkboard of this month and the next two with a pin for everything coming up
   // (GET /api/planning: scheduled uploads, ideas saved for a date, planned breaks; the week's challenge from the
   // progress summary). Upstairs on the middle plot, next to the Screening room. The Control room's calendar looks back.
   {id:'cal',n:'Planning', title:'Planning office', x:196,y:268,w:180,h:208,row:2,fl:0, floor:'cal', wall:'#3e5f73',
    lead:'Planner', job:['A pin on the board for everything coming up, three months ahead','Uploads scheduled in the ledger, ideas saved for a date','Planned breaks and this week\'s challenge'], out:['my-notes/video-ledger.md','my-notes/ideas.json']},
   // this PC (GET /api/machine): the disk gauge, the server racks (faster lights while Blender renders) and one machine
   // per setup_check.py line, broken while it's missing. Downstairs in the basement (fl:2, #71).
   {id:'mach', n:'Machine',  title:'Machine room', x:16,y:110,w:180,h:112,row:1,fl:2, floor:'machine', wall:'#3d5a73',
    lead:'Machine keeper', job:['Keep an eye on the free disk space (renders fail late when it runs out)','Blender, FFmpeg and the voice installed and working','Run the renders on this PC'], out:['bounce/out/','setup_check.py']},
   // the Storage vault (#90): a box per video on the shelves, sized by its disk use, from GET /api/machine `vault`
   // (the Machine room's background walk); a box glows when cleanup would free space from it. Next to the Machine room.
   {id:'vault',n:'Vault',    title:'Storage vault', x:196,y:110,w:180,h:112,row:1,fl:2, floor:'vault', wall:'#5e5440',
    lead:'Vault keeper', job:['A box on the shelves for every video, as big as it is on disk','Make room: clean up the render leftovers of finished videos','Leave the boxes of videos still rendering taped shut'], out:['bounce/clips/<name>/','tools/cleanup.py']},
  ];
  ROOMS.forEach(r=>{r.dx=r.x+Math.floor(r.w/2);r.fl=r.fl??GF;});
  const RM=Object.fromEntries(ROOMS.map(r=>[r.id,r]));
  // Floors (#71), top to bottom: the offices upstairs, production on the ground floor (where the Studio opens) and
  // the basement. Each is its own W x H office, shown one at a time. cors = its corridors, last = its bottom row,
  // lc = the corridor the lift opens onto, lift = where you stand in the lift (the hall end, in the wall just above or under that corridor),
  // plots = the empty spaces marked "Room to build". A person on another floor walks to the lift, rides, and walks
  // on from the lift there (route()).
  const FLOORS=[
    {n:'Upstairs',k:'U',cors:[126,258],last:2,lc:0,lift:{x:HALL_X,y:106},   // last 2: the plots are its next row; the lift is in the wall by your office
     plots:[{x:16,y:268,w:180,h:208}]},          // the second is the Planning office (#91), the third the Screening room (#92)
    {n:'Ground floor',k:'G',cors:CORS,last:2,lc:1,lift:{x:HALL_X,y:342},plots:[]},
    {n:'Basement',k:'B',cors:[100],last:1,lc:0,lift:{x:HALL_X,y:120},
     plots:[{x:376,y:110,w:180,h:112},{x:16,y:4,w:180,h:86},{x:196,y:4,w:180,h:86},{x:376,y:4,w:180,h:86}]},   // the Storage vault took the one by the Machine room (#90)
  ];
  const BF=2;                                            // the basement
  const FLOOR_KEY='studioFloor';                         // the floor's letter, so a new floor never shifts it
  let VIEW=FLOORS.findIndex(F=>F.k===store.get(FLOOR_KEY)); if(VIEW<0) VIEW=GF;   // first time: the ground floor
  const onView=x=>(x.fl??GF)===VIEW;                     // a room or a person on the floor you're looking at
  // the Archive's uploaded videos line up on a fixed shelf grid instead of scattering to find empty floor
  // the Archive's 6 stand shoulder to shoulder in two tight groups of 3, close to the door, with room for it between them
  const ARCH_SPOTS=(()=>{const r=RM.arch,y=r.y+76,sp=13,sides=[r.dx-26,r.dx+26];return sides.flatMap(cx=>[-1,0,1].map(o=>({x:cx+o*sp,y})));})();

  /* ---------------- staff ---------------- */
  const TC={ceo:'#e0b040',gm:'#e8604c',legal:'#8a63d2',plan:'#3f8efc',script:'#3f8efc',rndv:'#20b39a',rndc:'#20b39a',
            prod:'#f08a24',sound:'#f08a24',garden:'#58b85e',rvc:'#d65aa0',rvv:'#d65aa0',copy:'#6b7b8c',grow:'#8bc34a',arch:'#b08d57',
            mach:'#4f86b8',screen:'#c2455a',vault:'#c79a3e',cal:'#4cc3dc'};
  const SUB='#c9c4b8';                                   // the agents' grey shirt: no team colour may match it
  // [name, role, agent]: a worker with an agent is one of our real subagents (.claude/agents/), named after it
  // and in the grey shirt; only real agents wear grey. If its file is gone (/api/agents doesn't list it), the
  // worker goes back to being ordinary crew under its crew name. An agent that works in two rooms has a desk in
  // each (the scriptwriter pitches in Pre-production and writes in Script; the reviewer reviews in Staging and at
  // the Review desk), so every room still shows who does its work.
  const STAFF_DEF={
   ceo:[['You','Boss']],
   gm:[['Director','Director'],['Deputy','Crew']],
   legal:[['Review lead','Team lead'],['Stop checker','Crew','reviewer'],['Commit checker','Crew','change-reviewer']],
   arch:[['Archivist','Crew']],
   plan:[['Story lead','Team lead'],['Pitch writer','Crew','scriptwriter'],['Beat mapper','Crew']],
   script:[['Script lead','Team lead'],['Line writer','Crew','scriptwriter'],['Picture checker','Crew']],
   rndv:[['Sets lead','Team lead'],['Set builder','Crew','asset-builder'],['Test renderer','Crew']],
   rndc:[['Character lead','Team lead'],['Model maker','Crew','character-builder'],['Outfit fitter','Crew']],
   prod:[['Render lead','Team lead'],['Frame checker','Crew'],['Queue runner','Crew'],['Tester','Crew','engine-dev']],
   sound:[['Voice lead','Team lead'],['Timing checker','Crew']],
   rvc:[['Cast lead','Team lead'],['Outfit checker','Crew'],['Sheet printer','Crew','character-builder']],
   rvv:[['Staging lead','Team lead'],['Overlap checker','Crew','stager'],['Sheet checker','Crew','reviewer']],
   copy:[['Upload lead','Team lead'],['Thumbnail maker','Crew','publisher']],
   grow:[['Growth lead','Team lead'],['Title writer','Crew','publisher']],
   mach:[['Machine keeper','Team lead']],
   garden:[['Gardener','Crew']],
   screen:[['Projectionist','Crew']],
   vault:[['Vault keeper','Crew']],
   cal:[['Planner','Crew']],
  };
  const HAIR=['#2b1d14','#4a2f1d','#1c1c22','#6b4423','#a0522d','#3b2a20','#d8b26a'];
  const SKIN=['#f4cfae','#eebf98','#d9a27a','#f7d9bd','#c98d64'];
  const STYLES=['short','bob','long','bun','curly','ponytail','cap'];
  const CAPS=['#3a2f28','#2c3446','#5c4632'];
  function hex(c){c=c.replace('#','');if(c.length===3)c=c.split('').map(x=>x+x).join('');return [parseInt(c.slice(0,2),16),parseInt(c.slice(2,4),16),parseInt(c.slice(4,6),16)];}
  function mix(c,to,amt){const a=hex(c),b=hex(to);const m=a.map((v,i)=>Math.round(v+(b[i]-v)*amt));return '#'+m.map(v=>v.toString(16).padStart(2,'0')).join('');}
  const light=(c,a=.25)=>mix(c,'#ffffff',a), dark=(c,a=.28)=>mix(c,'#000000',a);
  let seed=7; const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
  const pick=a=>a[Math.floor(rnd()*a.length)];
  // floors, walls, doors that open, day and night, lighting and the small things that move (studio_look.js)
  // One look per floor, each with only its own rooms and corridors; LOOK (the ground floor's) does what every floor
  // shares: the clock, shadows, mugs and plants. A room's celebration goes through its own floor's look.
  const LOOKS=FLOORS.map((F,i)=>{const rs=ROOMS.filter(r=>r.fl===i);
    return makeLook({g,W,H,ROOMS:rs,RM:Object.fromEntries(rs.map(r=>[r.id,r])),CORS:F.cors,TC,REDUCED,light,dark,LAST_ROW:F.last,under:i===BF,roof:i===0});});
  const LOOK=LOOKS[GF];                                 // the clock, shadows, mugs: the same on every floor

  function seatsFor(r,n){
    if(r.id==='ceo') return [{x:r.dx,y:r.y+58,desk:{x:r.dx-11,y:r.y+38,w:22,big:1}}];
    if(r.id==='gm') return [{x:r.dx,y:r.y+58,desk:{x:r.dx-11,y:r.y+38,w:22,big:1}},{x:r.x+r.w-18,y:r.y+60,desk:null}];
    if(r.id==='arch') return [{x:r.dx,y:r.y+32,desk:null}];
    if(r.id==='garden') return [{x:r.dx,y:r.y+126,desk:null}];           // on the path, by the compost
    if(r.id==='screen') return [{x:r.dx+18,y:r.y+r.h-20,desk:null}];      // by the projector at the back
    if(r.id==='vault') return [{x:r.dx,y:r.y+r.h-12,desk:null}];          // in the aisle between the shelves
    if(r.id==='cal') return [{x:r.x+28,y:r.y+142,desk:null}];             // at the end of the planning table
    if(r.id==='legal'){const cols=[r.x+24,r.dx,r.x+r.w-24];return cols.map(cx=>({x:cx,y:r.y+56,desk:{x:cx-9,y:r.y+38,w:18}}));}
    const s=[],wide=r.w>=160,pad=wide?32:28;
    const cols=[r.x+pad,r.x+r.w-pad],rows=r.h>=100?[r.y+50,r.y+88]:[r.y+54];
    for(let i=0;i<n;i++){const cx=cols[i%2],cy=rows[Math.floor(i/2)]||rows[0];s.push({x:cx,y:cy,desk:{x:cx-9,y:cy-18,w:18}});}
    return s;
  }
  const staff=[];
  Object.entries(STAFF_DEF).forEach(([rid,list])=>{
    const r=RM[rid],seats=seatsFor(r,list.length);
    list.forEach(([name,role,agent],i)=>{
      const st=seats[i];
      const lead=role==='Team lead'||role==='Director'||role==='Boss';
      const style=pick(STYLES);
      staff.push({name:agent||name,role:agent?'Agent':role,room:rid,where:rid,sub:!!agent,lead,
        agent:agent||null,crew:{name,role},model:'',job:'',
        shirt:agent?SUB:TC[rid],hair:pick(HAIR),skin:pick(SKIN),
        style,cap:style==='cap'?pick(CAPS):null,
        glasses:rnd()<.35,beard:rnd()<.18,headset:rnd()<.22,
        lanyard:lead?pick(['#ffcf5a','#c9c4b8','#8a94a3']):null,
        seat:{x:st.x,y:st.y},desk:st.desk,x:st.x,y:st.y,fl:r.fl,path:[],state:'work',wait:1+rnd()*8,
        face:'down',step:0,doing:'',real:null});
    });
  });
  const jobOf=p=>p.real||(p.busy?busyText(p.busy):(p.sub?'Working on their part: ':'')+pick(RM[p.room].job));
  staff.forEach(p=>p.doing=jobOf(p));
  // The real team, read once from .claude/agents/ (GET /api/agents): names, models and jobs for the agent workers.
  // AGENTS.extra = agents with no desk yet, listed in the Control room so the office keeps up with the team.
  let AGENTS={list:null,extra:[]};
  const agentRooms=name=>staff.filter(p=>p.agent===name).map(p=>RM[p.room].title);
  async function loadAgents(){
    let list=null;
    try{const r=await fetch('/api/agents');if(r.ok){const d=await r.json();list=Array.isArray(d.agents)?d.agents:null;}}catch(e){}
    if(!list) return;                                    // no answer: keep the agent workers as they are
    const by=Object.fromEntries(list.map(a=>[a.name,a]));
    staff.forEach(p=>{
      if(!p.agent) return;
      const a=by[p.agent];
      if(a){p.name=a.name;p.role='Agent';p.sub=true;p.shirt=SUB;p.model=a.model||'';p.job=a.job||'';}
      else{p.name=p.crew.name;p.role=p.crew.role;p.sub=false;p.shirt=TC[p.room];p.agent=null;}   // file gone: crew again
    });
    const seated=new Set(staff.map(p=>p.agent).filter(Boolean));
    AGENTS={list,extra:list.filter(a=>!seated.has(a.name))};
  }
  const agentLine=p=>p.agent?`${p.model?p.model+' agent':'Agent'}${p.job?': '+p.job:''}`:'';
  // Busy agents (GET /api/agent-work, every load): an agent whose files changed in the last 10 minutes (a review
  // round, a plan.json save, a cast sheet, a set; AGENT_WORK in tools/dashsrv/studio.py) is busy at one of its desks: the one in
  // the room its video is in now, else its home desk below. Busy workers stay at the desk with a blue spinner, their
  // room's lamp goes amber, and Office chatter says what they saved. p.busy={what,file,video,at}.
  const WORK_DESK={scriptwriter:'script',reviewer:'legal',stager:'rvv','character-builder':'rndc','asset-builder':'rndv',publisher:'copy','engine-dev':'prod'};
  let WORK=null,BUSY_FOR=600,workSeen=null;
  const busyText=b=>`Just saved ${b.what}${b.video?` for ${b.video}`:''} (${agoWords(Date.now()/1000-b.at)})`;
  async function loadWork(){
    try{const r=await fetch('/api/agent-work');if(!r.ok)return;const d=await r.json();
      WORK=d&&d.work&&typeof d.work==='object'?d.work:{};BUSY_FOR=+d.busy_for||600;}catch(e){return;}
    applyWork();
  }
  function applyWork(){
    if(!WORK) return;
    const now=Date.now()/1000,first=workSeen===null,seen=new Map();
    staff.forEach(p=>{if(p.agent)p.busy=null;});
    Object.entries(WORK).forEach(([a,w])=>{
      const desks=staff.filter(p=>p.agent===a); if(!desks.length||!w) return;
      const v=w.video&&(DATA.videos||[]).find(x=>x.name===w.video),vr=v?roomOf(v):null;
      const p=desks.find(d=>d.room===vr)||desks.find(d=>d.room===WORK_DESK[a])||desks[0];
      const at=now-(+w.ago||0); if(now-at>=BUSY_FOR) return;
      p.busy={what:w.what||'its work',file:w.file||'',video:w.video||null,at};
      seen.set(a,w.file);
      if(!first&&workSeen.get(a)!==w.file){                                 // newly busy, or a different file
        said(p,`${busyText(p.busy).replace(/ \(.*\)$/,'')}: ${w.file}.`);
        if(p.state!=='walk'&&p.where!==p.room) p.wait=Math.min(p.wait,.3);   // back to the desk
      }
      if(p.state==='work') p.doing=jobOf(p);
    });
    workSeen=seen;
    if(selRoom&&selRoom.id==='gm') showRoom(selRoom);                       // the team list says who is busy
  }
  const busyRooms=()=>new Set(staff.filter(p=>p.busy).map(p=>p.room));
  // The wall of fame (#26): a brass name plate for every fork in CREDITS.md (GET /api/credits, read once, so it
  // stays current), along the upstairs corridor's wall under the top rooms, between their doors and lanterns. The
  // original project gets a wider gold plate first. Hover one for who and what came over; click for the full list.
  let CREDITS=[],creditSpots=[];
  async function loadCredits(){
    try{const r=await fetch('/api/credits');if(!r.ok)return;const d=await r.json();
      CREDITS=Array.isArray(d.credits)?d.credits:[];}catch(e){return;}
    const y=FLOORS[OF].cors[0]-9,keep=ROOMS.filter(r=>r.row===0&&r.fl===OF).map(r=>[r.dx-9,r.dx+18]);   // upstairs: a door and its lantern
    const free=(x,w)=>x>=18&&x+w<=W-30&&!keep.some(([a,b])=>x+w>a&&x<b);         // W-30: the water cooler
    creditSpots=[];let x=18;
    CREDITS.forEach(c=>{
      const w=c.original?9:5;
      while(x<W&&!free(x,w)) x++;
      if(x+w>W-30) return;                                                          // full: the panel lists the rest
      creditSpots.push({x,y,w,c}); x+=w+2;
    });
  }
  function creditWall(){
    creditSpots.forEach(({x,y,w,c},i)=>{
      const lit=hoverCredit===c;
      P(x,y+4,w,1,'rgba(0,0,0,.18)');                                               // its shadow on the tiles
      P(x,y,w,4,c.original?'#d9a520':'#a8823a');P(x,y,w,1,c.original?'#ffe08a':'#d9b66a');
      P(x+1,y+2,w-2,1,c.original?'#7a5a10':'#6b4f1f');                              // the engraved name
      if(lit) P(x-1,y-1,w+2,1,'rgba(255,243,176,.8)');
      if(c.original||i%9===4) P(x+Math.floor(w/2),y-1,1,1,'#8b95a5');              // a screw now and then
    });
  }
  let hoverCredit=null;
  function creditAt(x,y){return creditSpots.find(s=>x>=s.x-1&&x<s.x+s.w+1&&y>=s.y-2&&y<s.y+7)||null;}
  function showCredits(){
    if(!whoEl) return;
    lastWho='';
    const shown=creditSpots.length,more=CREDITS.length-shown;
    whoEl.innerHTML=`<h3>Wall of fame</h3><div class="role">The corridor upstairs &middot; from <code>CREDITS.md</code></div>
      <p class="role" style="margin:8px 0 0">Every plate is someone whose fork of the engine gave us a piece we brought over: read, tested and
      usually rewritten. ${shown} plate${shown===1?'':'s'} on the wall${more>0?`, and ${more} more than the wall has room for`:''}. The gold one is the project this one is a fork of.</p>
      <div class="doing" style="max-height:320px;overflow:auto">${CREDITS.map(c=>`<div style="margin:4px 0"><a href="${esc(c.url)}" target="_blank" rel="noopener noreferrer"><b>${esc(c.name)}</b></a>
        <span style="color:var(--dim)">${esc(c.what)}</span></div>`).join('')}</div>
      <p class="role" style="margin:8px 0 0">Thank you, everyone. The details, with each commit, are in <code>CREDITS.md</code>.</p>`;
  }

  /* ---------------- our real data ---------------- */
  let DATA={videos:[],home:{videos:[],ideas:[],idea_counts:{},ideas_total:0},ideas:[],garden:null};
  let RENDER={}, OFFLINE=false;
  const STAGE_ROOM={preprod:'plan',script:'script',voice:'sound',cast:'rvc',sets:'rndv',plan:'rvv',board:'rvv',final:'prod'};
  const STEPS=[['Ideas','meet'],['Pre-production','plan'],['Script','script'],['Voice','sound'],['Cast','rvc'],['Sets','rndv'],['Staging','rvv','plan'],['Storyboard','rvv','board'],['Final','prod','final'],['Upload','copy']];
  const STU_ICON={stalled:'alert',render:'spin',notes:'pencil',approve:'check',check:'alert',timing:'alert',upload:'upload'};
  const RULES=[
   '<b>Hook first:</b> the rule is visible and something big moves in the first second.',
   '<b>Every line plays where it says,</b> with extras in the background and no shot over 3 s. A place that is not built yet gets a real set, not a flat baseplate.',
   '<b>Roblox models first:</b> dress a set with saved or free Roblox models; build a prop by hand only when nothing fits.',
   '<b>The picture shows what the line says</b> &mdash; every object, place and action.',
   '<b>Nothing blocked, overlapping, tiny or seen from the back of the head.</b> <code>check</code> reports all of it.',
   '<b>Story first:</b> write the best script, then build the sets and characters it needs.',
   '<b>Your script stays yours:</b> a script you bring is used word for word unless you ask for changes.',
   '<b>Short and bouncy:</b> 30&ndash;150 s, one-word captions, a cut every second or two.',
   '<b>Your OK at every stop,</b> and every note gets fixed and marked done. Only you can hear the voice and music.',
   '<b>No repeats:</b> ideas are checked against the ledger and the other ideas.',
   '<b>Commit straight to main,</b> never rewrite pushed history, and ask before anything outward-facing.'
  ];
  // the Archive only has room for a few people: the rest of your uploaded videos are "filed" (counted, no character)
  const ARCH_CAP=6;
  const archShown=()=>(DATA.videos||[]).filter(v=>v.uploaded).sort((a,b)=>(b.changed||0)-(a.changed||0)).slice(0,ARCH_CAP).map(v=>v.name);
  let archSet=new Set();
  const roomOf=v=>{
    if(v.uploaded) return archSet.has(v.name)?'arch':'filed';
    if(v.stages&&v.stages.length&&v.stages.every(s=>s.done)) return 'copy';
    const s=(v.stages||[]).find(s=>!s.done);
    return STAGE_ROOM[s&&s.key]||'plan';
  };
  const stageLabel=v=>{const s=(v.stages||[]).find(s=>!s.done);return s?s.label:'Final'};
  const directorTarget=()=>{
    const vs=DATA.videos||[];
    const v=vs.filter(x=>!x.uploaded).sort((a,b)=>(b.changed||0)-(a.changed||0))[0]
      ||vs.slice().sort((a,b)=>(b.changed||0)-(a.changed||0))[0];
    return v?{v,room:roomOf(v)}:null;
  };
  const renderMap=()=>{const m={};(DATA.home.videos||[]).forEach(v=>v.items.forEach(i=>{if(i.kind==='render'||i.kind==='stalled')m[v.name]=i.text}));return m};

  /* ---------------- real clips (one little character per video) ---------------- */
  const CLIP_KEY='studioClipRooms';
  const clips=[], clipByName=new Map();
  const CLIP_SHIRTS=['#f3ede0','#7fd0ff','#ffcf5a','#ff9a76','#a9e58a','#d8a7ff','#ffb3c7','#79d6d0'];
  const IDEA_COLORS={next:'#ffcf5a',new:'#7fd0ff',maybe:'#d8a7ff'}, IDEA_RANK={next:0,new:1,maybe:2};
  const IDEA_WALL_CAP=16;   // the cork board's two panels each hold 4 columns x 2 rows (see ideaBoard)
  const hashStr=s=>{let h=0;for(let i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))>>>0;return h;};
  const trunc=(s,n)=>{s=String(s||'');return s.length>n?s.slice(0,n-1)+'…':s;};
  const allIdeas=()=>DATA.ideas&&DATA.ideas.length?DATA.ideas:(DATA.home.ideas||[]).map(i=>({...i,status:'next'}));
  const wallIdeas=()=>allIdeas().filter(i=>['next','new','maybe'].includes(i.status))
    .sort((a,b)=>((IDEA_RANK[a.status]??9)-(IDEA_RANK[b.status]??9))||(b.id-a.id)).slice(0,IDEA_WALL_CAP);
  function seenMap(){try{const x=JSON.parse(store.get(CLIP_KEY)||'{}');return x&&typeof x==='object'?x:{}}catch(e){return {}}}
  function saveSeen(obj){store.set(CLIP_KEY,JSON.stringify(obj));}
  function findClipSpot(roomId,exclude){
    const r=RM[roomId], used=[];
    staff.forEach(p=>{if(p.room===roomId&&p.seat)used.push({x:p.seat.x,y:p.seat.y});});
    clips.forEach(p=>{if(p!==exclude&&p.room===roomId&&p.spot)used.push({x:p.spot.x,y:p.spot.y});});
    used.push(...propSpots(r));
    if(roomId==='arch'){
      const free=ARCH_SPOTS.find(s=>!used.some(u=>Math.hypot(s.x-u.x,s.y-u.y)<8));
      if(free) return free;
    }
    const seed=hashStr(roomId),yMax=r.y+r.h-(roomId==='prod'?BELT_ROOM_GAP:9);
    let best=null,bd=-1;
    for(let y=r.y+27;y<=yMax;y+=4)for(let x=r.x+11;x<=r.x+r.w-11;x+=4){
      let d=used.length?1e9:0;
      used.forEach(u=>{d=Math.min(d,Math.hypot(x-u.x,y-u.y));});
      const wall=Math.min(x-r.x,r.x+r.w-x,y-r.y,r.y+r.h-y);
      const score=d*0.9+wall*0.14+((x*7+y*13+seed)%17)*0.012;
      if(score>bd){bd=score;best={x,y};}
    }
    return best||{x:r.x+r.w/2,y:r.y+r.h-14};
  }
  // where a new walk starts from: the room they were heading for, unless they're on another floor (sent somewhere new
  // halfway through a lift trip), then the nearest room on the floor they're on
  function walkFrom(p,fromRoom){
    const fl=p.fl??GF; if(RM[fromRoom]&&RM[fromRoom].fl===fl) return fromRoom;
    return ROOMS.filter(r=>r.fl===fl).sort((a,b)=>Math.hypot(a.dx-p.x,a.y+a.h/2-p.y)-Math.hypot(b.dx-p.x,b.y+b.h/2-p.y))[0].id;
  }
  function startClipWalk(p,toRoom,fromRoom,toSpot){
    p.room=toRoom; p.spot=toSpot;
    p.path=route({x:p.x,y:p.y},walkFrom(p,fromRoom),toRoom,toSpot);
    p.where=toRoom; p.state='walk'; p.carry=true; p.after='clipwork'; p.step=0; p.face='down';
  }
  function syncClips(){
    archSet=new Set(archShown());
    const seen=seenMap(), present=new Set(), nextSeen={};
    (DATA.videos||[]).forEach(v=>{
      const target=roomOf(v);
      if(target==='filed') return;                 // an older upload: counted in the Archive, no character
      present.add(v.name); nextSeen[v.name]=target;
      let p=clipByName.get(v.name);
      if(p){
        p.v=v;
        if(p.room!==target){
          const dest=findClipSpot(target,p), fromRoom=p.where;
          startClipWalk(p,target,fromRoom,dest);
        }
      }else{
        const dest=findClipSpot(target,null), prev=seen[v.name];
        const startRoom=(prev&&RM[prev]&&prev!==target)?prev:target;
        const startSpot=startRoom===target?dest:findClipSpot(startRoom,null);
        const h=hashStr(v.name);
        p={name:v.name,isClip:true,v:v,role:'Video',room:target,where:startRoom,spot:dest,fl:RM[startRoom].fl,
           x:startSpot.x,y:startSpot.y,path:[],state:'work',after:'clipwork',step:0,face:'down',
           seat:startSpot,desk:null,sub:false,lead:false,real:null,carry:false,
           shirt:v.uploaded?'#8b93a3':CLIP_SHIRTS[h%CLIP_SHIRTS.length],hair:HAIR[h%HAIR.length],skin:SKIN[(h>>>3)%SKIN.length]};
        clipByName.set(v.name,p); clips.push(p);
        if(startRoom!==target) startClipWalk(p,target,startRoom,dest);
      }
    });
    for(let i=clips.length-1;i>=0;i--){
      const p=clips[i];
      if(!present.has(p.name)){clipByName.delete(p.name);clips.splice(i,1);}
    }
    saveSeen(nextSeen);
  }
  function arriveClip(p){
    p.state='work'; p.carry=false; p.where=p.room; p.face='down';
    p.x=p.spot.x; p.y=p.spot.y; p.fl=RM[p.room].fl;
  }
  function firstTarget(kinds){
    for(const v of DATA.home.videos||[])for(const i of v.items||[]){
      if(!kinds||kinds.includes(i.kind)) return {name:v.name,go:i.kind||'review'};
    }
    return null;
  }
  function staffTarget(p){
    if(p.name==='Director') return firstTarget(null);
    if(p.name==='Review lead') return firstTarget(['approve','notes','check','timing','render','stalled','upload']);
    if(p.name==='Render lead') return firstTarget(['render','stalled']);
    if(p.name==='Timing checker') return firstTarget(['timing']);
    if(p.name==='Upload lead') return firstTarget(['upload']);
    if(p.page) return null;                            // their work is on a page (the Growth lead: Channel)
    return firstTarget(null);
  }
  function renderPct(p){
    if(!p) return 0;
    if(p.phase&&/join/i.test(p.phase)) return 100;
    return p.expected?Math.max(0,Math.min(100,Math.round(100*p.done/p.expected))):0;
  }
  function agoText(secs){
    secs=Math.max(0,Math.round(secs||0));
    if(secs<5) return 'just started';
    if(secs<60) return `started ${secs} second${secs===1?'':'s'} ago`;
    const m=Math.round(secs/60);
    if(m<60) return `started ${m} minute${m===1?'':'s'} ago`;
    const h=Math.floor(m/60); return `started ${h} hour${h===1?'':'s'} ago`;
  }
  function agoWords(secs){                         // "5 minutes ago", "3 hours ago"
    const m=Math.max(0,Math.round(secs/60));
    if(m<1) return 'just now';
    if(m<60) return `${m} minute${m===1?'':'s'} ago`;
    const h=Math.round(m/60); return `${h} hour${h===1?'':'s'} ago`;
  }
  function renderStartedSecs(p){
    if(p.job&&p.job.running&&p.job.seconds!=null) return p.job.seconds;
    if(p.started) return Math.max(0,Date.now()/1000-p.started);
    return null;
  }
  function roomBrief(r){
    const count=DATA.videos.filter(v=>roomOf(v)===r.id).length, bits=[];
    bits.push(count?`${count} video${count===1?'':'s'} here`:'no videos here right now');
    if(r.id==='meet'){const n=wallIdeas().length;bits.push(`${n} idea${n===1?'':'s'} on the wall`);}
    if(r.id==='legal'){const n=(DATA.home.videos||[]).reduce((a,v)=>a+v.items.length,0);bits.push(n?`${n} waiting on you`:'nothing waiting on you');}
    if(r.id==='prod'){const js=Object.entries(RENDER);if(js.length)bits.push(js.map(([n,p])=>`rendering ${n}: ${p.stalled?'stalled':renderPct(p)+'%'}`).join(', '));}
    if(r.id==='garden'){const G=DATA.garden;bits.length=0;if(G)bits.push(`${G.plants.length+G.more} plant${G.plants.length+G.more===1?'':'s'}`,`${G.compost} on the compost`);}
    if(r.id==='screen'){bits.length=0;const n=SCR?SCR.total:0;bits.push(n?`${n} comparison${n===1?'':'s'}`:'no comparisons yet');
      if(SCR&&SCR.running)bits.push('the projector is running: '+SCR.running.label);}
    if(r.id==='mach'){const d=machDisk();bits.length=0;if(d)bits.push(`${gbText(d.free)} free on the disk`);if(machMissing().length)bits.push(machWords());}
    if(r.id==='cal'){bits.length=0;const n=planItems().length,nx=planNext(),due=planDue().length;
      bits.push(n?`${n} pin${n===1?'':'s'} on the board`:'nothing coming up yet');
      if(due)bits.push(`${due} idea${due===1?'':'s'} to start now`);else if(nx)bits.push('next: '+dayWords(nx.date));}
    if(r.id==='vault'){const b=vaultBoxes();bits.length=0;
      if(b){bits.push(`${b.length} box${b.length===1?'':'es'}, ${gbText(vaultTotal())} in all`);const f=vaultFree();bits.push(f?`cleanup would free ${gbText(f)}`:'nothing to clean up');}
      else bits.push('counting the boxes');}
    bits.push('room is '+STATUS_WORD[statusMap()[r.id]]);
    return bits.join(' · ');
  }
  const STATUS_WORD={green:'working',amber:'busy',red:'waiting on you',off:'quiet'};
  function statusMap(lit){
    lit=lit||litRooms();
    const needs=DATA.home.videos||[],m={};
    const stalled=Object.values(RENDER).some(p=>p&&p.stalled),busy=busyRooms();
    ROOMS.forEach(r=>{
      if(r.id==='prod'&&stalled) m[r.id]='red';
      else if((r.id==='ceo'||r.id==='legal')&&needs.length) m[r.id]='red';
      else if(r.id==='copy'&&needs.some(v=>v.items.some(i=>i.kind==='upload'))) m[r.id]='red';
      else if(r.id==='sound'&&needs.some(v=>v.items.some(i=>i.kind==='timing'))) m[r.id]='red';   // Timing checker
      else if(r.id==='study'&&healthAlarm()) m[r.id]='red';                  // the Health alarm
      else if(r.id==='grow'&&readingsDue().length) m[r.id]='red';            // channel numbers to type in
      else if(r.id==='mach'&&machAlarm()) m[r.id]='red';                     // disk nearly full, or a setup line missing
      else if(r.id==='prod'&&Object.keys(RENDER).length) m[r.id]='amber';
      else if(r.id==='mach'&&machWarn()) m[r.id]='amber';
      else if(r.id==='screen'&&SCR&&SCR.running) m[r.id]='amber';           // a comparison is rendering (#92)
      else if(r.id==='vault'&&(machAlarm()||machWarn())&&vaultFree()) m[r.id]='amber';   // space is short and cleanup would help
      else if(r.id==='cal'&&planDue().length) m[r.id]='amber';              // a red pin: an idea to start now (#91)
      else if(busy.has(r.id)) m[r.id]='amber';                               // an agent just saved its work here
      else m[r.id]=lit.has(r.id)?'green':'off';
    });
    return m;
  }
  function litRooms(){
    const s=new Set(), vs=DATA.videos||[], needs=DATA.home.videos||[];
    if(vs.length||DATA.home.ideas_total||allIdeas().length)s.add('gm');
    vs.forEach(v=>s.add(roomOf(v)));
    if(needs.length){s.add('ceo');s.add('legal');}
    if(needs.some(v=>v.items.some(i=>i.kind==='upload')))s.add('copy');
    if(allIdeas().some(i=>['next','new','maybe'].includes(i.status)))s.add('meet');
    if(DATA.garden&&DATA.garden.plants.length)s.add('garden');
    if(SCR&&(SCR.made.length||SCR.running))s.add('screen');
    if(Object.keys(RENDER).length||vs.some(v=>v.rendering)){s.add('prod');s.add('mach');}   // this PC is doing the work
    if(machAlarm()||machWarn())s.add('mach');
    if(vaultFree())s.add('vault');                                         // leftovers to clean up
    if(planItems().some(i=>i.kind!=='challenge'))s.add('cal');            // something on the board
    if(healthAlarm()||studyFresh())s.add('study');
    if(readingsDue().length||readingFresh())s.add('grow');
    staff.forEach(p=>{if(p.real||p.busy)s.add(p.room);});
    return s;
  }

  function applyReal(){
    syncClips();
    const renders=renderMap(),needs=DATA.home.videos||[],finals=[];
    needs.forEach(v=>v.items.forEach(i=>{if(i.kind==='upload')finals.push(v.name)}));
    const waiting=needs.reduce((a,v)=>a+v.items.length,0);
    const set=(name,text)=>{const p=staff.find(x=>x.name===name);if(p){p.real=text;if(p.state==='work')p.doing=jobOf(p);}};
    set('Director',waiting?`Checking what is waiting on you: ${waiting} thing${waiting===1?'':'s'} across ${needs.length} video${needs.length===1?'':'s'}`:'All clear: nothing is waiting on you right now');
    set('Review lead',waiting?`Collecting the stops and notes waiting on you: ${waiting} thing${waiting===1?'':'s'}`:null);
    const rl=Object.entries(renders);
    set('Render lead',rl.length?rl.map(([n,t])=>n+': '+t).join(' · '):null);
    set('Upload lead',finals.length?`Final ready to upload: ${finals.join(', ')}`:null);
    growthReal();
    // the voice aligner's lost words (timings.json "guessed", runs of 3+): placed over the speech, need your ears
    const timing=[];needs.forEach(v=>v.items.forEach(i=>{if(i.kind==='timing')timing.push([v.name,i])}));
    set('Timing checker',timing.length?'Caption words placed by guess, please listen: '+timing.map(([n,i])=>{
      const w=i.words||[],c=i.count||w.length;
      return `${n} (${w.length>3?`"${w.slice(0,3).join(' ')}..."`:`"${w.join(' ')}"`}, ${c} word${c===1?'':'s'})`;}).join(' · '):null);
    reactToChanges();
    const d=staff.find(x=>x.name==='Director');
    if(d&&mode==='work'&&d.state!=='walk'&&d.state!=='talk'&&d.state!=='stay'){
      const t=directorTarget(),rid=t?t.room:'gm';
      if(d.where!==rid) d.wait=Math.min(d.wait,0.2);
    }
  }

  const whoEl=$('#stuWho');
  let lastWho='';
  function vrow(v,note,go){
    return `<a class="stu-vrow" href="#${esc(v.name)}${go?`?go=${encodeURIComponent(go)}`:''}" data-stu-act="${esc(v.name)}"${go?` data-stu-go="${esc(go)}"`:''} title="Deal with it here in the office (Ctrl-click to open the video page)">${v.thumb?`<img src="${esc(v.thumb)}" alt="">`:'<span class="ph">VID</span>'}<div><b>${esc(v.title||v.name)}</b><small>${esc(note||'')}</small></div></a>`;
  }
  // a row about a real video opens the action card instead of leaving the office (modifier-click still navigates)
  function wireActLinks(root){
    root.querySelectorAll('[data-stu-act]').forEach(a=>a.onclick=e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.button) return;
      e.preventDefault();
      openActions(a.dataset.stuAct,a.dataset.stuGo||'');
    });
  }
  function showWho(p){
    if(!whoEl)return;
    const r=RM[p.room],where=RM[p.where],target=!p.isClip&&p.real?staffTarget(p):null;
    const also=p.agent?agentRooms(p.agent).filter(t=>t!==r.title):[];
    const agentHtml=p.agent?`<p class="role" style="margin:6px 0 0">A real agent (<code>.claude/agents/${esc(p.agent)}.md</code>)${p.model?`, runs on <b>${esc(p.model)}</b>`:''}. ${esc(p.job)}${also.length?` Also has a desk in: ${esc(also.join(', '))}.`:''}</p>`+
      (p.busy?`<p class="role" style="margin:6px 0 0"><b style="color:var(--accent)">Busy:</b> <code>${esc(p.busy.file)}</code> changed ${esc(agoWords(Date.now()/1000-p.busy.at))}. The spinner stays for ${Math.round(BUSY_FOR/60)} minutes after its last save.</p>`
        :WORK_DESK[p.agent]?`<p class="role" style="margin:6px 0 0;color:var(--dim)">Not busy: none of its files changed in the last ${Math.round(BUSY_FOR/60)} minutes.</p>`
        :`<p class="role" style="margin:6px 0 0;color:var(--dim)">It only reads and reports, so it never shows busy.</p>`):'';
    const html=`<h3>${esc(p.name)}</h3><div class="role">${esc(r.title)} &middot; ${esc(p.role)}${p.real?' &middot; <span class="tag" style="margin-left:0;background:var(--accent-soft);color:var(--accent)">real work</span>':''}</div>
     <div class="doing">${esc(p.doing)}${p.where!==p.room&&p.state!=='walk'?` <span style="color:var(--dim)">(now in ${esc(where.title)})</span>`:''}</div>
     ${agentHtml}
     ${target?`<p class="role" style="margin:8px 0 0"><a href="#${esc(target.name)}?go=${encodeURIComponent(target.go)}">Open what's waiting for you &rarr;</a></p>`:''}
     ${!p.isClip&&p.real&&p.page?`<p class="role" style="margin:8px 0 0"><a href="${esc(p.page)}">${esc(p.pageText||'Open the Channel page to type them in')} &rarr;</a></p>`:''}`;
    if(html!==lastWho){whoEl.innerHTML=html;lastWho=html;}
  }
  // every unlock, earned or not, grouped by what it's for: locked ones dimmed with "3 of 5" and what's left.
  // progress.py ladder(); folded shut so the shelf and the wall stay on top.
  const SERIES={ship:'Videos out',streak:'The weekly streak',sets:'Different sets',cast:'Different characters cast',clean:'Plans that passed check the first time',
    scripts:'Clean scripts',kits:'Kits tried',challenges:'Weekly challenges',retention:'Retention (day 7)',upkeep:'Numbers in on time',tidy:'Tidying up',start:'First steps',themes:'Dashboard themes'};
  function nextList(nx){
    const groups=[];(nx.all||[]).forEach(x=>{let g=groups.find(g=>g.k===x.series); if(!g) groups.push(g={k:x.series,items:[]}); g.items.push(x)});
    const row=x=>`<div class="stu-ul${x.earned?'':' locked'}" title="${esc(x.piece?'Becomes '+x.piece:'A celebration, no piece')}">${x.earned?'&#10003;':'&middot;'} ${esc(x.what)}${x.earned?'':
      ` <span class="n">${x.need>1?`${x.have} of ${x.need}: `:''}${esc(x.left)}</span>`}${x.piece?` <small>&rarr; ${esc(x.piece)}</small>`:''}</div>`;
    return `<details class="doing stu-next"><summary><b>Everything to earn</b> <span style="color:var(--dim)">${nx.earned} of ${nx.total}</span></summary>
      ${(nx.closest||[]).length?`<div style="margin-top:6px">Closest: ${nx.closest.map(x=>esc(x.left)).join('; ')}.</div>`:''}
      ${groups.map(g=>`<div class="stu-ug"><b>${esc(SERIES[g.k]||g.k)}</b> <span style="color:var(--dim)">${g.items.filter(x=>x.earned).length} of ${g.items.length}</span>${g.items.map(row).join('')}</div>`).join('')}</details>`;
  }
  function showRoom(r){
    if(!whoEl)return;
    lastWho='';
    const note=v=>{const bits=[stageLabel(v)];if(v.rendering)bits.push('rendering');if(v.open_notes)bits.push(v.open_notes+' open note'+(v.open_notes===1?'':'s'));return bits.join(' · ')};
    const here=DATA.videos.filter(v=>roomOf(v)===r.id);
    let rows=here.map(v=>vrow(v,note(v),v.rendering?'render':null)).join('');
    let extra='';
    if(r.id==='ceo'){
      const needs=DATA.home.videos||[],waiting=needs.reduce((a,v)=>a+v.items.length,0),items=[];
      needs.forEach(v=>v.items.forEach(i=>items.push([v,i])));
      rows=items.map(([v,i])=>vrow(v,i.text,i.kind)).join('');
      extra=waiting?`<p class="role" style="margin:10px 0 0">${waiting} thing${waiting===1?'':'s'} across ${needs.length} video${needs.length===1?'':'s'}. <a href="#">Open Home</a> to see them all.</p>`
        :`<p class="role" style="margin:10px 0 0">Nothing is waiting on you right now.</p>`;
      const tr=(REWARDS&&REWARDS.trophies)||[];
      if(gameOn()) extra+=`<div class="doing"><b>Trophy shelf</b><div style="margin-top:6px">${tr.length?tr.map(t=>`${esc(t.metal)}, ${esc(t.about||'')}: ${esc(t.what)}`).join('<br>')
        :'Empty for now: each kind of milestone (videos out, the weekly streak, sets, cast, clean checks, kits) puts a trophy here.'}</div></div>`;
      const cs=(REWARDS&&REWARDS.certificates)||[];
      if(gameOn()&&WALLS.next) extra+=nextList(WALLS.next);
      if(gameOn()&&cs.length) extra+=`<div class="doing"><b>Certificate wall</b> <span style="color:var(--dim)">${cs.filter(c=>c.done).length} of ${cs.length}</span><div style="margin-top:6px">${cs.map(c=>`${c.done?'&#10003;':'&middot;'} ${esc(c.what)}`).join('<br>')}</div></div>`;
    }else if(r.id==='gm'){
      const renders=Object.keys(renderMap()).length,needs=(DATA.home.videos||[]).length;
      rows='';
      extra=`<div class="doing"><b>Today</b><div style="margin-top:6px">${DATA.videos.length} video${DATA.videos.length===1?'':'s'} on disk &middot; ${renders} rendering &middot; ${needs} waiting on you &middot; ${DATA.home.ideas_total||0} ideas saved.</div></div>`;
      const team=AGENTS.list;
      const sk=gameOn()&&WALLS.streak, wk=sk&&sk.weeks;
      if(wk&&wk.length){const n=k=>wk.filter(w=>w.mark===k).length;
        extra+=`<div class="doing"><b>Streak calendar</b><div style="margin-top:6px">The last ${wk.length} weeks on the wall, oldest top left:
          ${n('out')} with a video out (green), ${n('break')} planned break${n('break')===1?'':'s'} (the beach umbrella), ${n('free')} kept by the month's free week (yellow)${n('missed')?`, ${n('missed')} that ended a streak (red)`:''}.
          This week is circled${sk.shipped_this_week?' and already has a video out':': nothing out yet'}. Streak now <b>${sk.current}</b> week${sk.current===1?'':'s'}, longest ${sk.longest}.
          Plan a break on <a href="#">Home</a>.</div></div>`;}
      if(team) extra+=`<div class="doing"><b>The team</b><div style="margin-top:6px">${team.length} real agent${team.length===1?'':'s'} in <code>.claude/agents/</code>, in grey shirts: ${team.map(a=>{const b=staff.find(p=>p.agent===a.name&&p.busy);return `${b?'<b>':''}${esc(a.name)}${b?'</b>':''} <span style="color:var(--dim)">(${esc(a.model||'?')}; ${esc(agentRooms(a.name).join(', ')||'no desk yet')}${b?`; <span style="color:var(--accent)">busy: ${esc(b.busy.what)}${b.busy.video?' for '+esc(b.busy.video):''}</span>`:''})</span>`;}).join(', ')}.${AGENTS.extra.length?` <b style="color:var(--warn)">No desk yet:</b> ${esc(AGENTS.extra.map(a=>a.name).join(', '))}; give them one in <code>STAFF_DEF</code> in <code>tools/dash/studio.js</code>.`:''}</div></div>`;
    }else if(r.id==='garden'){
      const G=DATA.garden,n=s=>G?G.plants.filter(p=>p.stage===s).length:0;
      extra=G?`<div class="doing"><b>The beds</b><div style="margin-top:6px">A plant for every idea you keep, and it grows as the idea moves along:
        ${n('seed')} seed${n('seed')===1?'':'s'} (new), ${n('bud')?`${n('bud')} bud${n('bud')===1?'':'s'} (new and through its pitch card), `:''}${n('pot')} in pots (maybe), ${n('sprout')} sprout${n('sprout')===1?'':'s'} (next) and ${n('bloom')} bloom${n('bloom')===1?'':'s'} (used for a video; they stay).
        ${G.more?`${G.more} older one${G.more===1?' is':'s are'} on the "+${G.more}" sign. `:''}<a href="#@ideas/dropped">The compost heap</a> holds the ${G.compost} dropped idea${G.compost===1?'':'s'}.
        Hover a plant for its idea; click it to open it. <a href="#@ideas/all">Open the ideas page</a>.</div></div>`
        :'<p class="role" style="margin:10px 0 0">No ideas yet. <a href="#@ideas/all">Open the ideas page</a>.</p>';
    }else if(r.id==='screen'){
      const C=SCR||{made:[],total:0};
      rows=C.made.map((m,k)=>`<a class="stu-vrow" href="${esc(screenHref(m))}">${m.still_url?`<img src="${esc(m.still_url)}" alt="">`:'<span class="ph">A|B</span>'}<div><b>${esc(m.a)} vs ${esc(m.b)}</b><small>${esc(m.name)} &middot; ${esc(beatWords(m))}${m.seconds!=null?' &middot; '+esc(m.seconds)+' s':''}${m.made?' &middot; '+esc(m.made):''}${k?'':' &middot; on the screens'}</small></div></a>`).join('');
      extra=(C.running?`<div class="doing"><b>The projector is running</b><div style="margin-top:6px">${esc(C.running.label)} for <a href="#${esc(C.running.name)}?go=render">${esc(C.running.name)}</a>. It shows up on the screens when it's done.</div></div>`:'')+
        (C.total?`<p class="role" style="margin:10px 0 0">The newest comparison plays on the two screens: look A on the left, B on the right, the same beats with the voice under them on its video's page.${C.total>C.made.length?` ${C.total} in all; the ${C.made.length} newest are listed.`:''} Hover a screen for which look it is; click it to open the comparison.</p>`
        :`<p class="role" style="margin:10px 0 0">No comparisons yet${C.poster?`, so the screens show ${esc(C.poster.name)}'s poster`:''}. To make one, open a video's <b>Beats</b> tab and use <b>Compare two looks</b> under Tools: pick a few beats and two looks (a camera, an animation style, a grade). Or ask the assistant for <code>python make_video.py compare &lt;name&gt; --beats 2-4</code>.</p>`);
    }else if(r.id==='meet'){
      const ideas=wallIdeas(),c=DATA.home.idea_counts||{};
      rows=ideas.map(i=>`<a class="stu-vrow" href="#@ideas/all" data-stu-idea="${i.id}"><span class="ph">IDEA</span><div><b>#${i.id} ${esc(i.title)}</b><small>${esc(i.rule||ISTL[i.status]||i.status)}</small></div></a>`).join('');
      extra=`<p class="role" style="margin:10px 0 0">${c.next||0} next &middot; ${c.new||0} new &middot; ${c.maybe||0} maybe &middot; ${DATA.home.ideas_total||0} in all. <a href="#@ideas/all">Open the ideas page</a>.</p>`;
      const np=newestPitch();
      if(np) extra+=`<div class="doing"><b>Newest pitch</b> (pinned by the whiteboard)<div style="margin-top:6px"><a href="#@ideas/all" data-stu-idea="${np.id}">#${np.id} ${esc(np.title)}</a> <span style="color:var(--dim)">(${esc(np.status)}${np.created?', saved '+esc(np.created):''})</span></div></div>`;
      const ch=gameOn()&&WALLS.challenges, cc=ch&&ch.current;
      if(cc) extra+=`<div class="doing"><b>Challenge board</b><div style="margin-top:6px">This week (${esc(cc.level)}): <b>${esc(cc.text)}</b>${cc.done?` &#10003; done with ${esc(cc.video)}`:''}. ${esc(cc.how)}</div>
        ${(ch.history||[]).filter(h=>h.done).length?`<div style="margin-top:6px;color:var(--dim)">Filed: ${(ch.history||[]).filter(h=>h.done).slice(-5).map(h=>`${esc(h.week)} ${esc(h.text)}`).join('; ')}.</div>`:''}
        <div style="margin-top:6px;color:var(--dim)">${ch.done||0} done so far. Swap it on <a href="#">Home</a>.</div></div>`;
    }else if(r.id==='legal'){
      const items=[];(DATA.home.videos||[]).forEach(v=>v.items.filter(i=>['notes','approve','check','timing','stalled'].includes(i.kind)).forEach(i=>items.push([v,i])));
      rows=items.map(([v,i])=>vrow(v,i.text,i.kind)).join('');
      const open=openNotes();
      extra=`<p class="role" style="margin:10px 0 0">The whiteboard counts open review notes: ${open?`<b>${open}</b> right now`:'none right now (the green tick)'}. Approvals and notes live on each video's page. <a href="#">Open Home</a> for the full list.</p>`;
    }else if(r.id==='sound'){                   // the Timing checker's work: voices with caption words placed by guess
      const items=[];(DATA.home.videos||[]).forEach(v=>v.items.filter(i=>i.kind==='timing').forEach(i=>items.push([v,i])));
      rows=items.map(([v,i])=>vrow(v,i.text,'timing')).join('')+rows;
      extra=items.length?`<p class="role" style="margin:10px 0 0">The voice aligner couldn't find these words, so they were laid over the speech. Only you can hear if the captions land.</p>`:'';
    }else if(r.id==='arch'){
      const up=DATA.videos.filter(v=>v.uploaded).sort((a,b)=>(b.changed||0)-(a.changed||0));
      rows=up.slice(0,ARCH_CAP).map(v=>vrow(v,'uploaded'+(v.status?' · '+v.status:''))).join('');
      const filed=up.length-here.length;
      extra=`<p class="role" style="margin:10px 0 0">${up.length} video${up.length===1?'':'s'} uploaded in all; the newest ${here.length} stand here`+
        (filed>0?`, and ${filed} older one${filed===1?'':'s'} are filed away.`:'.')+` Each book on the shelves is one upload, oldest first. <a href="#@history">Open History</a>.</p>`;
    }else if(r.id==='grow'){
      const titled=DATA.videos.filter(v=>v.title);
      rows=titled.slice(0,6).map(v=>vrow(v,'title in the ledger')).join('');
      const st=WALLS.stayed||[],due=readingsDue();
      extra=(due.length?`<div class="doing"><b style="color:var(--bad)">Numbers to type in</b><div style="margin-top:6px">${due.length} video${due.length===1?'':'s'}: ${esc(dueWords(due))}. Day 2 is the early reading (views and stayed); day 7 the settled one with retention, the only one records count. <a href="#@channel">Open Channel</a>.</div></div>`
        :readingFresh()?`<p class="role" style="margin:10px 0 0">Lit because channel numbers came in on ${esc(WALLS.lastReading)}.</p>`:'')+
        (st.length?`<div class="doing"><b>On the TV</b><div style="margin-top:6px">How long viewers stayed, newest last: ${st.map(v=>`${esc(v.name)} ${Math.round(v.stayed)}%`).join(' &middot; ')}. Green dots stayed 50% or more. <a href="#@channel">Open Channel</a>.</div></div>`:'')+
        `<p class="role" style="margin:10px 0 0">${titled.length} video${titled.length===1?'':'s'} with a title in the ledger. <a href="#@history">Open History</a>.</p>`+
        (gameOn()&&(WALLS.records||[]).length?`<div class="doing"><b>Records</b><div style="margin-top:6px">${WALLS.records.map(r=>`${esc(r.text.replace(/^./,c=>c.toUpperCase()))}${r.counts?'':` <span style="color:var(--dim)">(needs a second video to compare)</span>`}`).join('<br>')}</div>
          <div style="margin-top:6px;color:var(--dim)">Retention only counts day-7 readings; ties go to whoever got there first. A new record is celebrated once.</div></div>`:'');
    }else if(r.id==='copy'){
      rows=here.map(v=>vrow(v,'final ready · '+(v.title?'title set':'no title yet'),'upload')).join('');
      extra=`<p class="role" style="margin:10px 0 0">Uploads are yours: the dashboard only prepares the thumbnail and ledger row. <a href="#@history">Open History</a>.</p>`;
    }else if(r.id==='prod'){
      const js=Object.entries(RENDER);
      if(js.length) extra+=`<div class="doing"><b>Rendering right now</b>${js.map(([n,p])=>{
        const secs=renderStartedSecs(p);
        return `<div style="margin-top:6px"><a href="#${esc(n)}?go=${p.stalled?'stalled':'render'}">${esc(n)}</a> &mdash; ${renderPct(p)}% &middot; ${esc(p.phase||'rendering')}${p.stalled?' &middot; no new frames for '+Math.round((p.quiet||0)/60)+' min':''}${secs!=null?' &middot; '+agoText(secs):''}</div>`;
      }).join('')}</div>`;
    }else if(r.id==='mach'){
      const M=WALLS.machine,d=machDisk(),s=(M&&M.sizes)||null,items=machSetup();
      rows='';
      extra=!M?`<p class="role" style="margin:10px 0 0">Asking this PC how it's doing...</p>`:
        `<div class="doing"><b${d.level==='low'?' style="color:var(--bad)"':d.level==='tight'?' style="color:var(--warn)"':''}>Disk gauge</b><div style="margin-top:6px">
          <b>${gbText(d.free)}</b> free of ${gbText(d.total)}${d.level==='low'?`: under ${gbText(d.low)}, so a long render may run out of space. <a href="#@history">Clean up finished videos on History</a>.`
          :d.level==='tight'?`: under ${gbText(d.tight)}, getting low. A finished video keeps 4-7 GB of leftovers; <a href="#@history">History</a> cleans them up.`:'.'}
          ${s?`<br>On the gauge: video folders <b style="color:#f08a24">${gbText(s.clips)}</b>, pre-production <b style="color:#d65aa0">${gbText(s.project)}</b>, <code>bounce/out</code> <b style="color:#3f8efc">${gbText(s.out)}</b>, and everything else on the drive in grey.`
            :'<br>Adding up the folder sizes...'}</div></div>
        <div class="doing"><b>The machines</b><div style="margin-top:6px">${items&&items.length?items.map(i=>`${i.level==='ok'?'&#10003;':i.level==='missing'?'<b style="color:var(--bad)">&#10007;</b>':'&middot;'} ${esc(i.text)}${i.level!=='ok'&&i.fix?` <span style="color:var(--dim)">(${esc(i.fix)})</span>`:''}`).join('<br>')
          :M.setup_running?'Checking what is installed (setup_check.py)...':'Not checked yet.'}
          ${M.setup_at?`<div style="margin-top:6px;color:var(--dim)">Checked ${esc(agoWords(Date.now()/1000-M.setup_at))}; it checks again once a day, or now on <a href="#@health">Health</a>.</div>`:''}</div></div>
        <p class="role" style="margin:10px 0 0">The server racks' lights blink fast while Blender renders.</p>`;
    }else if(r.id==='cal'){
      rows='';
      const it=planItems().sort((a,b)=>a.date.localeCompare(b.date)||a.kind.localeCompare(b.kind));
      if(!PLAN) extra=`<p class="role" style="margin:10px 0 0">Pinning up the board...</p>`;
      else if(!it.length) extra=`<div class="doing"><b>Nothing coming up</b><div style="margin-top:6px">The board is empty for the next three months: no uploads scheduled and no ideas saved for a date.
        Save an idea for a date or a season on the <a href="#@ideas/all">Ideas page</a> (a Halloween one, say), or schedule an upload on a finished video's Upload tab.</div></div>`;
      else extra=`<div class="doing"><b>On the board</b>${it.map(i=>`<div style="margin-top:6px"><span style="color:${PLAN_PIN[planPin(i)]}">&#9679;</span> <b>${esc(dayWords(i.kind==='break'?i.monday:i.date))}</b>: <a href="${esc(planHref(i))}" data-plan-go="${esc(planKey(i))}">${esc(planText(i))}</a></div>`).join('')}</div>
        <p class="role" style="margin:10px 0 0">This month and the next two, today ringed in red. Blue pins are uploads scheduled in the ledger, yellow ones ideas saved for a date (red once it's time to start them: three weeks before, unless the idea says otherwise)${gameOn()?', sandy weeks are planned breaks and the green pin is this week\'s challenge':''}. The flip calendar on the table counts the days to the next one. Hover a pin for what it is; click it to open it.</p>`;
    }else if(r.id==='vault'){
      const b=vaultBoxes();rows='';
      if(!b) extra=`<p class="role" style="margin:10px 0 0">Counting the boxes: adding up every video's folder (it runs in the background, every 10 minutes)...</p>`;
      else{
        const f=vaultFree(),can=b.filter(vaultCan),taped=b.filter(vaultTaped);
        const top=[...b].sort((p,q)=>(vaultCan(q)?q.leftovers:0)-(vaultCan(p)?p.leftovers:0)||q.size-p.size).slice(0,8);
        rows=top.map(v=>{const vd=(DATA.videos||[]).find(x=>x.name===v.name),why=vaultWhy(v);
          return `<div class="stu-vrow">${vd&&vd.thumb?`<img src="${esc(vd.thumb)}" alt="">`:'<span class="ph">BOX</span>'}<div><b>${esc(v.name)}</b><small>${esc(gbText(v.size))} on disk &middot; ${esc(why)}</small></div>
            ${vaultCan(v)?`<button class="sm ghost" data-vault-clean="${esc(v.name)}" style="margin-left:auto;flex:none">Clean up</button>`:''}</div>`;}).join('');
        const M=WALLS.machine;
        extra=`<div class="doing"><b>On the sign</b><div style="margin-top:6px">${b.length} video${b.length===1?'':'s'}, <b>${gbText(vaultTotal())}</b> on disk; cleanup would free <b${f?' style="color:var(--accent)"':''}>${gbText(f)}</b> from ${can.length} finished video${can.length===1?'':'s'}.
          ${taped.length?` ${taped.length} box${taped.length===1?' is':'es are'} taped shut while ${taped.length===1?'it renders':'they render'}.`:''}
          ${M&&M.sizes_at?`<div style="margin-top:6px;color:var(--dim)">Weighed ${esc(agoWords(Date.now()/1000-M.sizes_at))}; again every 10 minutes.</div>`:''}</div></div>
          <p class="role" style="margin:10px 0 0">The biggest boxes sit on the bottom shelves. A glowing box has ${gbText(VAULT_GLOW)} or more of render leftovers: every frame as a full-size picture, which a new render makes again. Cleanup keeps out.mp4, the script, plan, voice, timings, storyboard sheets and notes. Hover a box for its numbers; click it to clean it up (it asks first). <a href="#@history">History</a> cleans up all of them at once.</p>`;
      }
    }else if(r.id==='rndc'){
      extra=`<p class="role" style="margin:10px 0 0">A new character is built here only when a script needs one (see CHARACTERS.md).</p>`;
    }else if(r.id==='study'){
      if(healthAlarm()) extra=`<div class="doing"><b style="color:var(--bad)">Alarm</b><div style="margin-top:6px">${esc(healthWords().replace(/^./,c=>c.toUpperCase()))}. <a href="#@health">Open Health</a>.</div></div>`;
      const tr=WALLS.traps;
      if(!healthAlarm()&&studyFresh()) extra+=`<p class="role" style="margin:10px 0 0">Lit because the traps log changed ${esc(agoWords(Date.now()/1000-WALLS.trapsAt))}: lessons are being written down. It goes quiet a day later.</p>`;
      if(tr&&tr.length){const all=tr.reduce((n,s)=>n+s.count,0),big=tr.reduce((a,s)=>s.count>a.count?s:a);
        extra+=`<p class="role" style="margin:10px 0 0">The binders on the shelf are the ${tr.length} sections of the traps log, ${all} traps in all; the tallest is ${esc(big.title)} (${big.count}). <a href="#@notes">Open Notes</a>.</p>`;}
      extra+=`<p class="role" style="margin:10px 0 0">Traps go in <code>my-notes/staging-issues.md</code> and the rules in <code>bounce/STORY_PIPELINE.md</code>.</p>`;
    }
    setHTML(whoEl,`<h3>${esc(r.title)}</h3><div class="role">${esc(r.lead)}</div>
     <div class="doing"><b>What this team does</b><ul style="margin:6px 0 0;padding-left:18px">${r.job.map(j=>`<li>${esc(j)}</li>`).join('')}</ul></div>
     ${rows?`<div class="doing"><b>In this room right now</b>${rows}</div>`:''}
     ${extra}
     ${r.out.length?`<p class="role" style="margin:10px 0 0">Files: ${r.out.map(o=>`<code>${esc(o)}</code>`).join(' ')}</p>`:''}`);
    whoEl.querySelectorAll('[data-stu-idea]').forEach(a=>a.onclick=e=>{e.preventDefault();S.ideaJump=+a.dataset.stuIdea;location.hash='#@ideas/all';});
    whoEl.querySelectorAll('[data-plan-go]').forEach(a=>a.onclick=e=>{const i=planItems().find(x=>planKey(x)===a.dataset.planGo);if(!i)return;e.preventDefault();planGo(i);});
    whoEl.querySelectorAll('[data-vault-clean]').forEach(b=>b.onclick=()=>{const v=(vaultBoxes()||[]).find(x=>x.name===b.dataset.vaultClean);if(v)vaultClean(v,b);});
    wireActLinks(whoEl);
  }

  /* ---------------- the action card: the stops a video is waiting on, done from here ---------------- */
  const R2S={preprod:'preprod',voice:'voice',cast:'cast',sets:'sets',storyboard:'board',final:'final'};
  let actName=null,actD=null,actBusy=null,actMsg='',actSeq=0,actGo='';
  function closeActions(){actName=null;actD=null;actMsg='';actGo='';actSeq++;}
  function actHtml(d){
    const name=actName,v=(DATA.videos||[]).find(x=>x.name===name)||{};
    const head=`<h3>${esc(v.title||(d&&d.title)||name)}</h3>`;
    const msg=actMsg?`<p class="stu-msg ${/^Could not/.test(actMsg)?'bad':actBusy?'':'good'}">${esc(actMsg)}</p>`:'';
    if(!d) return head+`<div class="role">${esc(name)}</div>
      <p class="role" style="margin:8px 0 0">Could not read this video right now.</p>
      <p class="stu-links"><a href="#${esc(name)}">Open its page &rarr;</a></p>`;
    const appr=(d.review&&d.review.approved)||{};
    const st={};(d.stages||[]).forEach(s=>{st[s.key]=s.done});
    // only the stops at the video's level (#41, d.stops); an older server: every stop that's ready
    const waiting=d.stops?d.stops.filter(s=>s.waiting).map(s=>[s.stage,s.label])
      :(d.review_stages||[]).filter(s=>st[R2S[s[0]]]&&!appr[s[0]]);
    const notes=((d.review&&d.review.notes)||[]).filter(n=>(n.status||'open')==='open');
    const guessRun=((d.timing&&d.timing.guessed)||[]).filter(g=>g.run>=3);   // the Timing checker's runs
    const prog=RENDER[name],running=!!(prog&&(prog.active||prog.stalled));
    const busyElsewhere=Object.keys(RENDER).some(n=>n!==name);
    const staged=!!(d.beats&&d.beats.beats&&d.beats.beats.length);
    const btn=(act,label,ghost)=>`<button class="${ghost?'ghost ':''}sm" data-sact="${esc(act)}"${actBusy?' disabled':''}>${actBusy===act?'Working...':esc(label)}</button>`;
    let acts='';
    waiting.forEach(([k,label])=>{acts+=btn('approve:'+k,'Approve: '+label);});
    if(running) acts+=btn('stop','Stop the render',1);
    else if(d.can_preview&&!busyElsewhere) acts+=btn('preview','Make a new preview',1);
    if(staged) acts+=btn('check','Run check',1);
    const nope=[];
    if(!waiting.length&&!notes.length) nope.push('No stop is waiting for your OK.');
    if(!staged) nope.push('Nothing to check yet: staging is not done.');
    if(!d.can_preview&&!running) nope.push('A preview needs the script, voice and staging first.');
    else if(busyElsewhere&&!running) nope.push('Another video is rendering, so a preview has to wait.');
    const where=RM[roomOf(d)]||RM.arch;
    return head+`<div class="role">${esc(name)} &middot; ${esc(stageLabel(d))} &middot; ${esc(where.title)}</div>
      ${running?`<div class="doing"><b>Rendering</b> &mdash; ${renderPct(prog)}% &middot; ${esc(prog.phase||'rendering')}${prog.stalled?' &middot; no new frames for '+Math.max(1,Math.round((prog.quiet||0)/60))+' min':''}</div>`:''}
      ${notes.length?`<div class="doing"><b>${notes.length} open note${notes.length===1?'':'s'}</b><div style="margin-top:5px;color:var(--dim)">${esc(notes[0].text.slice(0,120))}${notes.length>1?' …and '+(notes.length-1)+' more':''}</div></div>`:''}
      ${guessRun.length?`<div class="doing"><b>${guessRun.length} caption word${guessRun.length===1?'':'s'} placed by guess</b><div style="margin-top:5px;color:var(--dim)">"${esc(guessRun.slice(0,8).map(g=>g.word).join(' '))}${guessRun.length>8?' …':''}"${guessRun[0].at!=null?' from '+guessRun[0].at.toFixed(1)+' s':''}. Listen and check the captions: <a href="#${esc(name)}?go=timing">open them</a>.</div></div>`:''}
      <div class="stu-acts">${acts}${acts?'':''}${nope.length?`<small class="nope">${esc(nope.join(' '))}</small>`:''}</div>
      ${msg}
      <p class="stu-links">${actGo?`<a href="#${esc(name)}?go=${encodeURIComponent(actGo)}">Go to what is waiting &rarr;</a>`:''}<a href="#${esc(name)}">Open the full video page &rarr;</a>${notes.length?`<a href="#${esc(name)}?go=notes">See the notes</a>`:''}${staged?`<a href="#${esc(name)}?go=check">See the last check</a>`:''}</p>`;
  }
  async function drawActions(cached){
    if(!whoEl||!actName) return;
    const name=actName,seq=++actSeq;
    let d=actD;
    if(!cached){
      d=null;
      try{const r=await fetch('/api/video/'+encodeURIComponent(name)); if(r.ok) d=await r.json();}catch(e){}
      if(seq!==actSeq||actName!==name||!stuAlive) return;
      actD=d;
    }
    setHTML(whoEl,actHtml(d));
    whoEl.querySelectorAll('[data-sact]').forEach(b=>b.onclick=()=>runAct(b.dataset.sact));
  }
  async function openActions(name,go){
    if(!whoEl) return;
    sel=null;selRoom=null;lastWho='';kbHit=null;
    actName=name;actD=null;actBusy=null;actMsg='';actGo=go||'';
    whoEl.innerHTML=`<h3>${esc(name)}</h3><p class="role" style="margin:6px 0 0">Reading this video...</p>`;
    const b=whoEl.getBoundingClientRect();              // on a phone the card sits under the office
    if(b.top<0||b.top>innerHeight-80) whoEl.scrollIntoView({behavior:smooth(),block:'center'});
    if(paused)draw();
    await drawActions();
  }
  async function runAct(a){
    if(actBusy||!actName) return;
    const name=actName;
    const hdr={'X-Dashboard':'1'};
    let url,body=null,done='';
    if(a.indexOf('approve:')===0){
      url='/api/review/'+encodeURIComponent(name);body={action:'approve',stage:a.slice(8)};done='Approved. Thank you!';
    }else if(a==='check'){
      url='/api/check/'+encodeURIComponent(name);done='check is running. Its report lands on the video page.';
    }else if(a==='preview'){
      if(!confirm('Start a whole preview render of '+name+'?\n\nThat takes a while, and only one render runs at a time.')) return;
      url='/api/render/'+encodeURIComponent(name);body={kind:'preview'};done='Preview render started.';
    }else if(a==='stop'){
      if(!confirm('Stop the render that is running on '+name+'?')) return;
      url='/api/render-stop';done='Render stopped.';
    }else return;
    actBusy=a;actMsg='Working...';await drawActions(true);
    let res=null,err='';
    try{
      const r=await fetch(url,{method:'POST',headers:body?{...hdr,'Content-Type':'application/json'}:hdr,
                               body:body?JSON.stringify(body):undefined});
      if(!r.ok) err=(await r.text())||('the server said '+r.status);
      else{try{res=await r.json()}catch(e){res={}}}
    }catch(e){err='the server did not answer';}
    actBusy=null;
    actMsg=err?('Could not do that: '+err):(res&&res.error)?('Could not do that: '+res.error):done;
    await load();
    if(actName===name) await drawActions();
  }

  function renderBox(){
    const box=$('#stuRender'); if(!box) return;
    const entries=Object.entries(RENDER).filter(([n,p])=>p&&(p.active||p.stalled||(p.job&&p.job.running)));
    if(!entries.length||OFFLINE){box.hidden=true;box.innerHTML='';return}
    box.hidden=false;
    setHTML(box,entries.map(([n,p])=>{
      const pct=renderPct(p),secs=renderStartedSecs(p),job=p.job&&p.job.running?p.job:null;
      const phase=p.phase||(job&&job.label)||'rendering';
      const left=p.seconds_left!=null&&!p.stalled?` &middot; about ${dur(p.seconds_left)} left`:'';
      return `<a class="stu-rrow ${p.stalled?'stalled':''}" href="#${esc(n)}?go=${p.stalled?'stalled':'render'}" style="text-decoration:none;color:inherit">
        <b>${esc(n)}</b><span class="pct">${pct}%</span>
        <div class="stu-rbar"><i style="width:${pct}%"></i></div>
        <small>${esc(phase)}${p.kind?` (${esc(p.kind)})`:''} &middot; ${secs!=null?esc(agoText(secs)):(job?'just started':'starting')}${left}${p.stalled?` &middot; <b style="color:var(--bad)">no new frames for ${Math.max(1,Math.round((p.quiet||0)/60))} min</b>`:''}${p.beats?` &middot; ${p.beats_done||0} / ${p.beats} beats`:''}</small>
      </a>`;
    }).join(''));
  }
  function renderMobile(){
    const box=$('#stuMobile'); if(!box) return;
    const needs=DATA.home.videos||[],vids=DATA.videos||[],ideas=DATA.home.ideas||[];
    let h='';
    if(needs.length){
      h+='<div class="stu-mob-h">Waiting on you</div>';
      needs.forEach(v=>v.items.forEach(i=>{
        h+=`<a class="stu-mob-row" href="#${esc(v.name)}?go=${encodeURIComponent(i.kind||'review')}" data-stu-act="${esc(v.name)}" data-stu-go="${esc(i.kind||'review')}"><span>${esc(v.title||v.name)} &middot; ${esc(i.text)}</span><small>Fix here</small></a>`;
      }));
    }
    if(Object.keys(RENDER).length){
      h+='<div class="stu-mob-h">Rendering now</div>';
      Object.entries(RENDER).forEach(([n,p])=>{
        h+=`<a class="stu-mob-row" href="#${esc(n)}?go=${p.stalled?'stalled':'render'}"><span>${esc(n)} &middot; ${renderPct(p)}%</span><small>${esc(p.phase||'rendering')}</small></a>`;
      });
    }
    if(vids.length){
      h+=`<details class="stu-mob-all" data-stu-mob="all"${(S.stuMobOpen||{}).all?' open':''}><summary class="stu-mob-h">All videos <span class="n">${vids.length}</span></summary>`;
      vids.forEach(v=>{
        const r=RM[roomOf(v)]||RM.arch;
        h+=`<a class="stu-mob-row" href="#${esc(v.name)}"><span>${esc(v.title||v.name)}</span><small>${esc(r.n)}${v.uploaded?' &middot; uploaded':v.rendering?' &middot; rendering':''}</small></a>`;
      });
      h+='</details>';
    }
    if(ideas.length){
      h+='<div class="stu-mob-h">Ideas up next</div>';
      ideas.forEach(i=>{h+=`<a class="stu-mob-row" href="#@ideas/all" data-stu-mob-idea="${i.id}"><span>#${i.id} ${esc(i.title)}</span><small>Idea</small></a>`});
    }
    if(!h) h='<p class="note" style="margin:8px 2px">Nothing in the works right now.</p>';
    h+=roomsText();
    setHTML(box,h);
    box.querySelectorAll('details[data-stu-mob]').forEach(d=>d.ontoggle=()=>{S.stuMobOpen=S.stuMobOpen||{};S.stuMobOpen[d.dataset.stuMob]=d.open;});
    box.querySelectorAll('[data-stu-mob-idea]').forEach(a=>a.onclick=e=>{e.preventDefault();S.ideaJump=+a.dataset.stuMobIdea;location.hash='#@ideas/all';});
    box.querySelectorAll('[data-stu-mob-room]').forEach(b=>b.onclick=()=>{const r=RM[b.dataset.stuMobRoom];if(!r)return;
      closeActions();sel=null;selRoom=r;lastWho='';showRoom(r);zoomTo(r);if(paused)draw();tellWho();
      if(whoEl) whoEl.scrollIntoView({behavior:smooth(),block:'nearest'});});
    wireActLinks(box);
  }
  // The office in words (#25), for a screen reader or anyone who'd rather read it: each floor's rooms with their
  // lamp, who works there and which videos are in it, then the Golden Lantern rewards (only with gamify on), "new"
  // written out. The same list as the phone's; List view shows it on a big screen.
  const LAMP_WORD={green:'working',amber:'busy',red:'waiting on you',off:'quiet'};
  function roomsText(){
    const st=statusMap(),open=S.stuMobOpen||{},vids=DATA.videos||[],lant=new Map();
    if(gameOn()&&REWARDS) (REWARDS.lanterns||[]).forEach(l=>{if(l&&l.room)lant.set(l.room,l)});
    const isNew=x=>x&&x.new?' <b class="stu-new">new</b>':'';
    let h='<h2 class="stu-mob-h">The rooms</h2>';
    FLOORS.forEach((F,i)=>{
      const rs=ROOMS.filter(r=>r.fl===i),red=rs.filter(r=>st[r.id]==='red').length,k='fl'+F.k;
      h+=`<details class="stu-mob-all" data-stu-mob="${k}"${open[k]?' open':''}><summary class="stu-mob-h">${esc(F.n)} <span class="n">${rs.length} rooms${red?`, ${red} waiting on you`:''}</span></summary><ul class="stu-rooms">`;
      rs.forEach(r=>{
        const ppl=staff.filter(p=>p.room===r.id).map(p=>esc(p.name)+(p.agent?' (agent)':'')+(p.home?' (gone home)':''));
        const vs=vids.filter(v=>roomOf(v)===r.id).map(v=>esc(v.title||v.name));
        const l=lant.get(r.id);
        h+=`<li><button type="button" class="stu-mob-row" data-stu-mob-room="${r.id}"><span>${esc(r.title)}</span><small><i class="stu-lamp ${({green:'g',amber:'a',red:'r'})[st[r.id]]||'o'}" aria-hidden="true"></i> ${LAMP_WORD[st[r.id]]||'quiet'}</small></button>
          <p>${ppl.length?`People: ${ppl.join(', ')}.`:'Nobody works here.'}${vs.length?` Videos: ${vs.join(', ')}.`:''}${l?` Golden lantern: ${esc(l.what||'')}${isNew(l)}.`:''}</p></li>`;
      });
      h+='</ul></details>';
    });
    if(gameOn()&&REWARDS){
      const R=REWARDS,items=[];
      (R.trophies||[]).forEach(t=>items.push(`${esc(t.metal?t.metal[0].toUpperCase()+t.metal.slice(1):'')} trophy${t.about?', '+esc(t.about):''}: ${esc(t.what||'')}${isNew(t)}`));
      (R.certificates||[]).filter(c=>c.done).forEach(c=>items.push(`Certificate: ${esc(c.what||'')}${isNew(c)}`));
      if(R.plaque) items.push(`${R.plaque.gold?'Gold plaque':'Plaque'} in Growth: ${esc(R.plaque.what||'')}${isNew(R.plaque)}`);
      (R.medals||[]).forEach(m=>items.push(`${esc(m.metal||'')} medal, ${esc(m.hook||'')} hooks${m.what?': '+esc(m.what):''}${isNew(m)}`));
      lant.forEach((l,id)=>items.push(`Golden lantern, ${esc(RM[id]?RM[id].title:id)}: ${esc(l.what||'')}${isNew(l)}`));
      h+=`<details class="stu-mob-all" data-stu-mob="rw"${open.rw?' open':''}><summary class="stu-mob-h">Golden Lantern rewards <span class="n">${items.length}</span></summary>${items.length?`<ul class="stu-rooms">${items.map(x=>`<li><p>${x}</p></li>`).join('')}</ul>`:'<p class="note" style="margin:4px 2px">None yet: your office shelf fills up as you go.</p>'}</details>`;
    }
    return h;
  }
  // #stuWho is the card under the office; the canvas rewrites it as the picked person goes about their day and on
  // each refresh, so it isn't a live region. tellWho() reads its heading and first line out once, through #stuSay,
  // when you pick something (a click, the arrow keys or Enter, the list).
  function tellWho(){
    const say=$('#stuSay'); if(!say||!whoEl) return;
    const h=whoEl.querySelector('h3'),r=whoEl.querySelector('.role');
    const t=[h&&h.textContent,r&&r.textContent].filter(Boolean).map(s=>s.replace(/\s+/g,' ').trim()).join('. ');
    if(t) say.textContent=t;
  }
  function renderPanels(){
    floorUi();
    const needs=DATA.home.videos||[],renders=renderMap();
    const waiting=needs.reduce((a,v)=>a+v.items.length,0),next=(DATA.home.ideas||[]).length;
    const live=$('#stuLive');
    if(live){
      live.classList.toggle('idle',!waiting&&!Object.keys(renders).length);
      setHTML(live,`<span class="dot"></span><span>${Object.keys(renders).length?`<b>Rendering:</b> ${esc(Object.keys(renders).join(', '))}`:waiting?`<b>${waiting} thing${waiting===1?'':'s'}</b> waiting on you across ${needs.length} video${needs.length===1?'':'s'}`:'<b>All clear.</b> Nothing is waiting on you right now.'}${next?` &middot; <b>${next}</b> idea${next===1?'':'s'} up next`:''}</span>`);
    }
    const box=$('#stuNeeds');
    if(box){
      setHTML(box,needs.length?needs.map(v=>`<div class="stu-need"><a href="#${esc(v.name)}">${esc(v.title||v.name)}</a>${v.items.map(i=>`<a class="it" href="#${esc(v.name)}?go=${encodeURIComponent(i.kind||'review')}" data-stu-act="${esc(v.name)}" data-stu-go="${esc(i.kind||'review')}" title="Deal with it here in the office (Ctrl-click to open the video page)">${ic(STU_ICON[i.kind]||'alert',13)}<span>${esc(i.text)}</span></a>`).join('')}</div>`).join(''):'<p class="note" style="margin:0">Nothing is waiting on you right now.</p>');
      wireActLinks(box);
    }
    const nEl=$('#stuNeedsN'); if(nEl) nEl.textContent=waiting?String(waiting):'';   // the count, still there when it's folded
    const log=$('#stuLog');
    if(log){
      const lines=[],shown=new Set(archShown());let filed=0;
      Object.entries(renders).forEach(([n,t])=>lines.push([n,t]));
      DATA.videos.slice().sort((a,b)=>(b.changed||0)-(a.changed||0)).forEach(v=>{
        const name=v.title||v.name;
        if(v.rendering) return;
        // like the Archive room, the log only names the 6 latest uploads; older ones are counted at the end
        if(v.uploaded){if(shown.has(v.name))lines.push([name,'uploaded']);else filed++;}
        else{
          const r=RM[roomOf(v)];
          lines.push([name,'in '+r.n+(v.open_notes?` · ${v.open_notes} open note${v.open_notes===1?'':'s'}`:'')]);
        }
      });
      (DATA.home.ideas||[]).forEach(i=>lines.push(['Idea #'+i.id,'marked next: '+i.title]));
      const top=lines.slice(0,filed?11:12);
      if(filed) top.push([`${filed} older upload${filed===1?'':'s'}`,'filed away']);
      setHTML(log,top.length?top.map(([n,t])=>`<li><b>${esc(n)}</b><span>${esc(t)}</span></li>`).join(''):'<li>Quiet right now.</li>');
    }
    const flow=$('#stuFlow');
    if(flow){
      const countFor=(rid,key)=>{
        if(rid==='meet') return (DATA.home.ideas||[]).length;
        return DATA.videos.filter(v=>{
          if(v.uploaded) return false;
          const all=(v.stages||[]).every(s=>s.done);
          if(key) return !all&&(v.stages||[]).find(s=>!s.done)?.key===key;
          return roomOf(v)===rid;
        }).length;
      };
      setHTML(flow,STEPS.map(([label,rid,key],i)=>{
        const n=countFor(rid,key);
        return `${i?'<span class="arw">&rarr;</span>':''}<button data-stu-room="${rid}">${esc(label)}${n?` <b>${n}</b>`:''}</button>`;
      }).join(''));
      flow.querySelectorAll('[data-stu-room]').forEach(b=>b.onclick=()=>{const r=RM[b.dataset.stuRoom];if(r){closeActions();sel=null;selRoom=r;lastWho='';showRoom(r);tellWho();}});
    }
    const rules=$('#stuRules');
    if(rules) setHTML(rules,RULES.map(t=>`<li>${t}</li>`).join(''));
    const today=$('#stuToday');
    if(today){
      const onDisk=(DATA.videos||[]).length,rend=Object.keys(RENDER).length,ideas=DATA.home.ideas_total||0;
      setHTML(today,`<b>Today at the studio</b><span>${onDisk} video${onDisk===1?'':'s'} on disk</span><span>&middot; ${rend} rendering</span><span>&middot; ${waiting} waiting on you</span><span>&middot; ${ideas} idea${ideas===1?'':'s'} saved</span>`);
    }
    if(sel) showWho(sel);
    if(selRoom) showRoom(selRoom);
    renderBox();
    renderMobile();
  }

  async function loadProgress(){
    const names=new Set();
    (DATA.videos||[]).forEach(v=>{if(v.rendering) names.add(v.name);});
    (DATA.home.videos||[]).forEach(v=>{if((v.items||[]).some(i=>i.kind==='render'||i.kind==='stalled')) names.add(v.name);});
    Object.keys(RENDER).forEach(n=>names.add(n));
    const next={};
    await Promise.all([...names].map(async n=>{
      try{
        const r=await fetch('/api/progress/'+encodeURIComponent(n));
        if(!r.ok) return;
        const p=await r.json();
        if(p&&(p.active||p.stalled||(p.job&&p.job.running))) next[n]=p;
      }catch(e){}
    }));
    RENDER=next;
  }
  // The Health page's picture check (GET /api/health, about half a second), read once a minute: when it finds a new
  // problem in a finished video, or a plan.json it can't read, a red light turns in the Study (studio_look.js).
  let HEALTH=null,healthAt=0;
  const healthAlarm=()=>!!HEALTH&&(HEALTH.status==='new'||HEALTH.status==='broken');
  const healthWords=()=>!HEALTH?'':HEALTH.status==='broken'?`${(HEALTH.broken||[]).length} plan.json can't be read`
    :`the picture check found ${HEALTH.new} new problem${HEALTH.new===1?'':'s'} in finished videos`;
  async function loadHealth(){
    if(Date.now()-healthAt<60000) return;
    healthAt=Date.now();
    try{
      const r=await fetch('/api/health'); if(!r.ok) return;
      const h=await r.json(),was=healthAlarm();
      HEALTH=h&&h.picture||null;
      if(healthAlarm()&&!was) said('Director',`Alarm in the Study: ${healthWords()}. See the Health page.`);
      else if(!healthAlarm()&&was) said('Director','The Study alarm is off: the picture check is clean again.');
      if(selRoom&&selRoom.id==='study') showRoom(selRoom);
    }catch(e){}
  }
  // The Screening room (#92): every video's comparisons from #81 (GET /api/screening, every load: it only lists
  // <video>/compare/*.json), the one rendering now, and with none, the newest video's poster for the screens.
  let SCR=null,scrSeen=null;
  const beatWords=m=>{const b=m.beats||[];return b.length===1?'beat '+b[0]:b.length?`beats ${b[0]}-${b[b.length-1]}`:'';};
  const screenHref=m=>`#${encodeURIComponent(m.name)}?go=${encodeURIComponent('looks:'+m.id)}`;
  async function loadScreening(){
    let s;try{const r=await fetch('/api/screening');if(!r.ok)return;s=await r.json();}catch(e){return;}
    if(!s||!Array.isArray(s.made)) return;
    const was=SCR;SCR=s;
    const top=s.made[0],key=top?top.name+'/'+top.id:'';
    if(was){                                        // Office chatter: the projector starting, a new one on the screens
      if(s.running&&!was.running) said('Projectionist',`Projector on: ${s.running.label} for ${s.running.name}.`);
      if(key&&key!==scrSeen) said('Projectionist',`New on the screens: ${top.a} vs ${top.b}, ${top.name} ${beatWords(top)}.`);
    }
    scrSeen=key;
    if(selRoom&&selRoom.id==='screen') showRoom(selRoom);
  }
  // The Planning office (#91): what's coming (GET /api/planning, every load), by day. Breaks and the challenge are
  // the game layer's, so they're only on the board while it's on. planDays() = {'YYYY-MM-DD': [item, ...]}; a break
  // covers its whole week, the challenge sits on today.
  let PLAN=null,planSeen=null;
  const ymd=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
  const pdate=s=>{const [y,m,d]=String(s).split('-').map(Number);return new Date(y,m-1,d);};
  const planItems=()=>{
    const it=((PLAN&&PLAN.items)||[]).filter(i=>gameOn()||i.kind!=='break');
    const cc=gameOn()&&WALLS.challenges&&WALLS.challenges.current;
    if(PLAN&&cc&&!cc.done) it.push({kind:'challenge',date:PLAN.today,text:cc.text,level:cc.level,how:cc.how});
    return it;
  };
  function planDays(){
    const out={};
    planItems().forEach(i=>{
      const days=i.kind==='break'?Array.from({length:7},(_,k)=>{const d=pdate(i.monday);d.setDate(d.getDate()+k);return ymd(d);}):[i.date];
      days.forEach(d=>(out[d]=out[d]||[]).push(i));
    });
    return out;
  }
  const planDue=()=>planItems().filter(i=>i.kind==='idea'&&i.due);
  const planNext=()=>planItems().filter(i=>i.kind!=='challenge').sort((a,b)=>a.date.localeCompare(b.date))[0]||null;
  const dayWords=s=>{const d=pdate(s);return d.toLocaleDateString(undefined,{weekday:'short',month:'short',day:'numeric'});};
  function planText(i){                              // one line per pin: what it is and when
    if(i.kind==='upload') return `${i.name} is scheduled to go out on ${dayWords(i.date)}`;
    if(i.kind==='idea') return `Idea #${i.id} ${i.title} is for ${i.label}, ${i.when}${i.due?': start it now':''}`;
    if(i.kind==='break') return `A planned break, the week of ${dayWords(i.monday)}`;
    return `This week's challenge (${i.level}): ${i.text}`;
  }
  async function loadPlanning(){
    let s;try{const r=await fetch('/api/planning');if(!r.ok)return;s=await r.json();}catch(e){return;}
    if(!s||!Array.isArray(s.items)) return;
    PLAN=s;
    const due=planDue().map(i=>i.id).join(',');
    if(planSeen!==null&&due&&due!==planSeen){const i=planDue()[0];said('Planner',`Red pin on the board: ${planText(i)}.`);}
    planSeen=due;
    if(selRoom&&selRoom.id==='cal') showRoom(selRoom);
  }
  // Real numbers on the walls, read once a minute: the Study's binders are the sections of staging-issues.md (taller =
  // more traps), and the Growth TV plots how long viewers stayed in the last 8 videos with channel numbers. The
  // Archive's books (uploads) and the Review whiteboard (open notes) come from the video list every load.
  // The same minute's reads also say when the Study and Growth are at work: the Study when a trap went into the log in
  // the last day (or red while the Health alarm is on), Growth when channel numbers are due (red, and the Growth
  // lead holds the "!": progress.py readings_due) or one was typed in the last two days.
  let WALLS={traps:null,stayed:null,trapsAt:0,due:null,lastReading:null,challenges:null},wallsAt=0;
  // the Machine room's data (GET /api/machine), read with the walls; drawn by machineRoom()
  const MACH_NAMES=[[/^python \d/i,'Python'],[/packages/i,'Python packages'],[/ffmpeg/i,'FFmpeg'],[/blender/i,'Blender'],
    [/^voice/i,'Voice'],[/api key/i,'Roblox API key'],[/roblox/i,'Roblox']];
  const machName=t=>{for(const [re,n] of MACH_NAMES) if(re.test(t)) return n; return String(t).split(/[\s(:]/)[0];};
  const machSetup=()=>{const M=WALLS.machine;return M&&Array.isArray(M.setup)?M.setup:null;};
  const machMissing=()=>(machSetup()||[]).filter(i=>i.level==='missing');
  const machDisk=()=>WALLS.machine&&WALLS.machine.disk||null;
  const machAlarm=()=>{const d=machDisk();return !!(d&&d.level==='low')||machMissing().length>0;};
  const machWarn=()=>{const d=machDisk();return !!(d&&d.level==='tight');};
  const gbText=b=>b>=1e12?(b/1e12).toFixed(1)+' TB':b>=1e9?Math.round(b/1e9)+' GB':Math.max(0,Math.round(b/1e6))+' MB';
  // the Storage vault (#90): GET /api/machine `vault`, one box per video {name, size, leftovers, finished,
  // rendering}; null until the first background walk is done. A box is taped shut while its video renders (the
  // server's cleanup.is_rendering, or a render this page knows about); only a finished, untaped box with leftovers
  // can be cleaned up, the same rule as History's Clean up button.
  const vaultBoxes=()=>{const M=WALLS.machine;return M&&Array.isArray(M.vault)?M.vault:null;};
  const vaultTaped=v=>!!(v.rendering||RENDER[v.name]);
  const vaultCan=v=>v.finished&&v.leftovers>0&&!vaultTaped(v);
  const vaultTotal=()=>(vaultBoxes()||[]).reduce((a,v)=>a+v.size,0);
  const vaultFree=()=>(vaultBoxes()||[]).filter(vaultCan).reduce((a,v)=>a+v.leftovers,0);
  const VAULT_GLOW=1e9;                                  // a box glows from 1 GB that cleanup would free
  const studyFresh=()=>!!WALLS.trapsAt&&Date.now()/1000-WALLS.trapsAt<86400;
  const readingsDue=()=>WALLS.due||[];
  const readingFresh=()=>{if(!WALLS.lastReading)return false;const d=new Date(WALLS.lastReading+'T00:00:00');return Date.now()-d<3*86400000;};
  const dueWords=d=>d.slice(0,4).map(x=>`${x.name} day ${x.day}`).join(', ')+(d.length>4?`, and ${d.length-4} more`:'');
  function growthReal(){
    const d=readingsDue(),p=staff.find(x=>x.name==='Growth lead'); if(!p) return;
    p.real=d.length?`Channel numbers to type in: ${d.length} video${d.length===1?'':'s'} (${dueWords(d)})`:null;
    p.page=d.length?'#@channel':null;
    if(p.state==='work') p.doing=jobOf(p);
  }
  // what's wrong in the Machine room, in words (the keeper's line, the chatter and the room panel)
  function machWords(){
    const d=machDisk(),bits=[];
    if(d&&d.level==='low') bits.push(`only ${gbText(d.free)} free on the disk`);
    machMissing().forEach(i=>bits.push(`${machName(i.text)} is missing`));
    if(!bits.length&&d&&d.level==='tight') bits.push(`${gbText(d.free)} free on the disk, getting low`);
    return bits.join('; ');
  }
  function machineReal(){
    const p=staff.find(x=>x.name==='Machine keeper'); if(!p) return;
    const w=machWords();
    p.real=w?w.replace(/^./,c=>c.toUpperCase())+(machDisk()&&machDisk().level!=='ok'?': clean up finished videos on History':''):null;
    p.page=w?(machMissing().length?'#@health':'#@history'):null;
    p.pageText=machMissing().length?'Open the Health page to see how to fix it':'Open History to clean up';
    if(p.state==='work') p.doing=jobOf(p);
  }
  function trapSections(text){
    const out=[];let cur=null;
    String(text||'').split('\n').forEach(l=>{
      if(l.startsWith('## ')){cur={title:l.slice(3).trim(),count:0};out.push(cur);}
      else if(cur&&l.startsWith('- ')) cur.count++;
    });
    return out.filter(s=>s.count);
  }
  async function loadWalls(){
    if(Date.now()-wallsAt<60000) return;
    wallsAt=Date.now();
    const get=async u=>{try{const r=await fetch(u);return r.ok?await r.json():null}catch(e){return null}};
    const [n,c,pg,mc]=await Promise.all([get('/api/notes'),get('/api/channel'),get('/api/progress-summary'),get('/api/machine')]);
    if(mc){const was=machAlarm();WALLS.machine=mc;machineReal();
      if(machAlarm()&&!was) said('Machine keeper',`Trouble in the Machine room: ${machWords()}.`);}
    if(pg) WALLS.streak=pg.streak||null;                      // the Control room's wall calendar
    const f=n&&(n.files||[]).find(f=>f.key==='traps');
    if(f){WALLS.traps=trapSections(f.text);WALLS.trapsAt=+f.mtime||0;}
    if(pg&&pg.readings){WALLS.due=Array.isArray(pg.readings.due)?pg.readings.due:[];WALLS.lastReading=pg.readings.last||null;}
    if(pg&&pg.rewards){applyRewards(pg);renderMobile();}            // the list's rewards too
    if(pg) WALLS.challenges=pg.challenges||null;              // the Ideas room's challenge board
    if(pg){WALLS.next=pg.next||null; WALLS.records=(pg.records&&pg.records.list)||[];}   // the office list and the Growth records
    growthReal();
    if(c&&Array.isArray(c.videos)) WALLS.stayed=c.videos.filter(v=>v.latest&&typeof v.latest.stayed==='number')
      .sort((a,b)=>String(a.date||'').localeCompare(String(b.date||''))).slice(-8)
      .map(v=>({name:v.name,stayed:v.latest.stayed}));
    if(selRoom&&['study','grow','ceo','gm','mach','vault','cal'].includes(selRoom.id)) showRoom(selRoom);
    if(sel) showWho(sel);
  }
  // Golden Lantern: progress.py's rewards fill the trophy shelf in your office, the lanterns by the
  // doors and the Growth plaque. Unlocks not celebrated yet (new) get a banner over the office listing them, a
  // sparkle on their pieces, a line in Office chatter and a chime (settings "unlock_sound", off by default; not the
  // Studio's Sound button). They only go to /api/progress-seen when you close the banner, so a celebration nobody
  // saw comes back next time. The banner takes focus (Nice! is focused, Esc closes it) and gives it back after.
  // With the gamify switch off there are no pieces and no banner; unlocks wait, unseen, for it to come back on.
  // window.STUDIO_REWARDS (a preview, see studio_look.js) wins over the real ones.
  let REWARDS=null;const cheered=new Set();
  const PIECE_OF=id=>!REWARDS?'':id.startsWith('theme_')?'a theme in Settings':id.startsWith('start_')?'a certificate on your wall':id.startsWith('record_')?'the Records in Growth':(REWARDS.lanterns||[]).some(l=>l.ids.includes(id))?'a lantern':
    REWARDS.plaque&&REWARDS.plaque.ids.includes(id)?'the plaque':(REWARDS.medals||[]).some(m=>m.ids.includes(id))?'a hook medal in Growth':(REWARDS.trophies||[]).some(t=>t.ids.includes(id))?'a trophy':'';
  function applyRewards(pg){
    if(!gameOn()){REWARDS=null;if(!window.STUDIO_REWARDS) LOOKS.forEach(L=>L.setRewards(null));return;}
    REWARDS=pg.rewards;
    if(!window.STUDIO_REWARDS) LOOKS.forEach(L=>L.setRewards(REWARDS));   // each floor hangs its own rooms' pieces
    const fresh=(pg.unlocks||[]).filter(u=>u.new&&!cheered.has(u.id));
    if(!fresh.length) return;
    fresh.forEach(u=>cheered.add(u.id));
    celebrate(fresh);
  }
  let cheerLater=null;                                           // waits while the Studio guide covers the office
  function celebrate(fresh){
    const box=$('#stuCheer'); if(!box) return;
    const gd=$('#stuGuide'); if(gd&&!gd.hidden){cheerLater=fresh;return;}
    LOOKS.forEach(L=>L.sparkleFor(10*60000));                    // twinkles while the banner is up
    const words=fresh.slice(0,3).map(u=>u.what).join('; ')+(fresh.length>3?`; and ${fresh.length-3} more`:'');
    said('Director',`Golden Lantern! New in the office: ${words}.`);
    say(`${fresh.length} new Golden Lantern reward${fresh.length===1?'':'s'}!`);
    const SHOW=8,list=fresh.slice(0,SHOW).map(u=>{const p=PIECE_OF(u.id);return `<li>${esc(u.what)}${p?` <small>&rarr; ${p}</small>`:''}</li>`;}).join('');
    const back=document.activeElement;
    const theme=fresh.filter(u=>u.id.startsWith('theme_')).pop();   // the newest earned theme gets a Try it button
    box.innerHTML=`<div class="card"><div class="lamp" aria-hidden="true"></div><div>
      <b id="stuCheerHead" role="status">Golden Lantern: ${fresh.length} new reward${fresh.length===1?'':'s'}!</b>
      <ul>${list}${fresh.length>SHOW?`<li><small>and ${fresh.length-SHOW} more</small></li>`:''}</ul>
      <p>The sparkling pieces are new: trophies on your office shelf, certificates on its wall, lanterns by the doors, the plaque in Growth. Hover one to see what it was for.</p>
      ${theme?`<p>New dashboard theme: <b>${esc(theme.what.replace(/^the | dashboard theme$/g,''))}</b>. It's in Settings &gt; Appearance whenever you want it.</p>`:''}
      <div class="row"><button class="sm" id="stuCheerOk" aria-describedby="stuCheerHead">Nice!</button>${theme?`<button class="ghost sm" id="stuCheerTry">Try it</button>`:''}<button class="ghost sm" id="stuCheerShow">Show my shelf</button></div></div></div>`;
    box.hidden=false;
    if(chimeOn()){ensureAudio();[784,988,1175,1568].forEach((f,i)=>setTimeout(()=>blip(f,.18,.035,'sine',true),i*110));}
    const esc_=e=>{
      if(!document.contains(box)){document.removeEventListener('keydown',esc_,true);return;}   // left the Studio
      if(e.key==='Escape'&&!box.hidden){e.preventDefault();e.stopPropagation();done();}};
    const done=()=>{
      document.removeEventListener('keydown',esc_,true);
      box.hidden=true;box.innerHTML='';LOOKS.forEach(L=>L.sparkleFor(20000));
      fetch('/api/progress-seen',{method:'POST',headers:{'X-Dashboard':'1','Content-Type':'application/json'},
        body:JSON.stringify({ids:fresh.map(u=>u.id)})}).catch(()=>{});
      (back&&back!==document.body&&document.contains(back)?back:cv).focus();
    };
    document.addEventListener('keydown',esc_,true);           // capture: before the canvas's own Esc (zoom out)
    $('#stuCheerOk').onclick=done;
    if(theme) $('#stuCheerTry').onclick=async()=>{                // wear it now and save it, like Settings > Appearance
      const t=theme.id.slice(6),was=[document.body.dataset.pref,document.body.dataset.look];
      document.body.dataset.pref=t;document.body.dataset.look=t;
      let r;try{r=await (await fetch('/api/settings',{method:'POST',headers:{'X-Dashboard':'1','Content-Type':'application/json'},
        body:JSON.stringify({theme:t})})).json();}catch(e){r={error:'the dashboard server didn\'t answer'};}
      if(r&&r.error){[document.body.dataset.pref,document.body.dataset.look]=was;say(r.error);return;}
      done();};
    $('#stuCheerOk').focus({preventScroll:true});
    $('#stuCheerShow').onclick=()=>{done();const r=RM.ceo;if(r){closeActions();sel=null;selRoom=r;showRoom(r);zoomTo(r);if(paused)draw();}};
  }
  const uploadedOldestFirst=()=>(DATA.videos||[]).filter(v=>v.uploaded).sort((a,b)=>(a.changed||0)-(b.changed||0));
  const openNotes=()=>(DATA.videos||[]).reduce((n,v)=>n+(v.open_notes||0),0);
  // 3x5 pixel digits for the whiteboard
  const DIGITS=['111101101101111','010110010010111','111001111100111','111001111001111','101101111001001',
                '111100111001111','111100111101111','111001010010010','111101111101111','111101111001111'];
  function digits(n,x,y,c){String(n).split('').forEach((d,i)=>{const m=DIGITS[+d];
    for(let k=0;k<15;k++)if(m[k]==='1')P(x+i*4+k%3,y+Math.floor(k/3),1,1,c);});}
  // The office stays invisible (#stuCv, studio.css) until the first load is in and the night shift has run, so it never
  // shows half-built: everyone at their desks at night, then leaving, and the lanterns popping in. Revealed at once if
  // the server is down (the power cut sign needs the office behind it) or after 4 s, so it can't stay hidden.
  // It also waits for the first loadWalls (the progress summary): the lanterns, trophies, certificates, plaque and
  // wall calendar all come from it, and would pop in after the reveal. load() starts that fetch together with the
  // main data, so the wait is the slower of the two, not the two one after the other.
  let revealed=false,wallsIn=false,wallsFirst=null;
  const reveal=()=>{if(revealed)return;revealed=true;cv.classList.add('ready');const o=$('#stuOpening');if(o)o.classList.add('done');};   // the "Opening the office..." sign (studio.css) fades out as the office fades in
  const revealPaused=()=>{if(paused&&!revealed&&prevSnap&&wallsIn){draw();reveal();}};   // paused: the loop isn't running, so reveal from load()
  setTimeout(reveal,4000);
  let loading=false;
  async function load(){
    if(loading) return;
    loading=true;
    if(!wallsFirst){wallsFirst=loadWalls();wallsFirst.finally(()=>{wallsIn=true;revealPaused();});}   // the first time: together with the data below
    const prevOffline=OFFLINE;
    let ok=true;
    try{
      const [vr,hr,ir]=await Promise.all([fetch('/api/videos'),fetch('/api/home'),fetch('/api/ideas')]);
      if(!vr.ok||!hr.ok||!ir.ok) throw new Error('server');
      const [vs,h,id]=await Promise.all([vr.json(),hr.json(),ir.json()]);
      if(!Array.isArray(vs)||!h||!Array.isArray(h.videos)) throw new Error('bad data');
      DATA={videos:vs,home:{videos:h.videos,ideas:Array.isArray(h.ideas)?h.ideas:[],idea_counts:h.idea_counts||{},ideas_total:h.ideas_total||0},
            ideas:Array.isArray(id&&id.ideas)?id.ideas:[],garden:id&&id.garden&&Array.isArray(id.garden.plants)?id.garden:null};
    }catch(e){ok=false;}
    if(ok) await loadProgress();
    loading=false;
    if(!stuAlive) return;
    const pw=$('#stuPower');
    if(!ok){
      OFFLINE=true; RENDER={};
      if(pw) pw.hidden=false;
      hideTip();
      reveal();
      const live=$('#stuLive'); if(live){live.classList.add('idle');live.innerHTML='<span class="dot"></span><span><b>Power cut.</b> The dashboard server is not answering. Trying again...</span>';}
      const notice=$('#stuNotice'); if(notice) notice.textContent='Director: the lights went out. Trying to reconnect...';
      const box=$('#stuRender'); if(box){box.hidden=true;box.innerHTML='';}
      return;
    }
    OFFLINE=false;
    loadHealth();loadWalls();loadWork();loadScreening();loadPlanning();
    if(pw) pw.hidden=true;
    if(prevOffline){const notice=$('#stuNotice'); if(notice) notice.textContent='Director: power is back. Back to work!';}
    applyReal(); renderPanels();
    if(paused){draw();revealPaused();}
  }

  /* ---------------- paths ---------------- */
  const corsOf=r=>FLOORS[r.fl].cors;
  function doorOut(r,ci){
    const C=corsOf(r);
    if(ci===r.row) return [{x:r.dx,y:r.y+r.h-6},{x:r.dx,y:C[ci]}];
    return [{x:r.dx,y:r.y+8},{x:r.dx,y:C[ci]}];
  }
  function corridorFor(r,otherRow){
    if(r.row===otherRow) return r.row>0?r.row-1:0;
    return r.row<otherRow?r.row:r.row-1;
  }
  // Between floors: out of the room to the lift ({ride}: step in), then {jump} puts you in the lift on the other
  // floor (update() moves you there at once and sets p.fl), and on to the room from there.
  function toLift(A,from){
    const F=FLOORS[A.fl],ci=corridorFor(A,F.lc+1),pts=[{x:A.dx,y:from.y},...doorOut(A,ci),{x:HALL_X,y:F.cors[ci]}];
    if(ci!==F.lc) pts.push({x:HALL_X,y:F.cors[F.lc]});
    pts.push({x:F.lift.x,y:F.lift.y,ride:true});
    return pts;
  }
  function fromLift(fl,B,to){                      // B = the room (or null: just out of the lift, to the hall)
    const F=FLOORS[fl],pts=[{x:F.lift.x,y:F.lift.y,fl,jump:true},{x:HALL_X,y:F.cors[F.lc]}];
    if(!B) return pts;
    const ci=corridorFor(B,F.lc+1),o=doorOut(B,ci);
    if(ci!==F.lc) pts.push({x:HALL_X,y:F.cors[ci]});
    pts.push(o[1],o[0],{x:B.dx,y:to.y},to);
    return pts;
  }
  function route(from,fromRoom,toRoom,to){
    const A=RM[fromRoom],B=RM[toRoom];
    if(A===B) return [{x:A.dx,y:from.y},{x:A.dx,y:to.y},to];
    if(A.fl!==B.fl) return [...toLift(A,from),...fromLift(B.fl,B,to)];
    const C=corsOf(A),ca=corridorFor(A,B.row),cb=corridorFor(B,A.row);
    const a=doorOut(A,ca),b=doorOut(B,cb);
    const pts=[{x:A.dx,y:from.y},...a];
    if(ca!==cb) pts.push({x:HALL_X,y:C[ca]},{x:HALL_X,y:C[cb]});
    pts.push(b[1],b[0],{x:B.dx,y:to.y},to);
    return pts;
  }
  function spotIn(r,k){
    if(r.id==='meet'){
      if(k===0) return {x:r.dx,y:r.y+46};             // below the whiteboard, not in front of it
      // around the pitch table: the row just behind it fills first, then the two in front, then one more behind
      // (only for the all-hands); all below the top wall, so its boards stay clear to hover
      const j=k-1,cols=11,row=Math.floor(j/cols),ys=[64,98,110,52];
      return {x:r.x+12+(j%cols)*((r.w-24)/(cols-1)),y:r.y+ys[row%4]+(row>=4?6:0)};
    }
    if(r.id==='study'){                            // around the meeting table: 5 behind it, 5 in front, one at each end
      const j=k%12;
      return j<10?{x:r.x+26+(j%5)*13,y:r.y+(j<5?48:76)}:{x:j===10?r.x+20:r.x+84,y:r.y+64};
    }
    if(r.id==='mach') return {x:r.x+44+rnd()*(r.w-80),y:r.y+56+rnd()*16};    // clear of the racks and the machines
    const y0=r.row===0?r.y+46:r.y+52;
    return {x:r.x+14+rnd()*(r.w-28),y:y0+rnd()*16};
  }

  /* ---------------- behaviour (the cartoon) ---------------- */
  let mode='work',speed=1,paused=false,actx=null,soundOn=false,sndClock=0;
  const AUTO=[
   ['idea',''],
   ['leads','A review pass is done. The team leads share what needs fixing.'],
   ['study','New entry in the staging-issues log. The leads read it together.'],
   ['idea',''],
   ['leads','The sets lab brought new pictures. The leads compare them with the script.'],
   ['study','The house rules in STORY_PIPELINE.md changed. A quick study session.'],
   ['leads','Check found a problem. The leads find the cause, fix it, then run check again.'],
   ['idea',''],
   ['leads','A render came out with a blocked shot. The leads decide what to re-render.'],
   ['leads','A line does not match its picture. The script goes back one step.'],
   ['meeting','An idea is approved. A new video starts, so everyone hears the plan once.'],
  ];
  let autoK=0,nextAuto=35,endAt=null,callAt=0,why='',idea=null;
  const notice=$('#stuNotice');
  function say(t){if(notice)notice.textContent='Director: '+t;}
  function schedule(){
    if(idea){
      const {m,q}=idea;
      if(!m.talk&&!m.meet&&T-idea.at>2||T-idea.at>30){
        idea=null;
        why=`${q.name} liked ${m.name}'s idea. The leads share it and the Director checks.`;
        logComm(`${q.name} → team leads: new idea shared (from ${m.name})`);
        say(why); setMode('leads'); endAt=null; callAt=T;
      }
    }else if(mode==='work'&&T>=nextAuto&&(homeCount()>0||offHours())){
      nextAuto=T+30;                                 // the night shift: no meetings until the team is back
    }else if(mode==='work'&&T>=nextAuto){
      const a=AUTO[autoK++%AUTO.length];
      if(a[0]==='idea'){
        const cands=staff.filter(p=>!p.lead&&!p.sub&&p.state==='work'&&p.where===p.room&&!p.talk&&staff.some(q=>q.room===p.room&&q.lead&&q.where===q.room&&q.state==='work'&&!q.talk));
        if(!cands.length){nextAuto=T+5;return;}
        const m=pick(cands),q=staff.find(x=>x.room===m.room&&x.lead);
        m.meet={q,topic:'a new idea'}; idea={m,q,at:T};
        go(m,m.room,{x:q.seat.x+(q.seat.x<RM[m.room].dx?9:-9),y:q.seat.y+1},`heading to ${q.name} to pitch a new idea`,'talk');
        say(`${m.name} has a new idea for ${q.name}. The lead listens first.`);
        nextAuto=T+9999; return;
      }
      why=a[1]; say(why); setMode(a[0]); endAt=null; callAt=T;
    }else if(mode!=='work'&&endAt===null){
      const want=staff.filter(p=>p.after==='stay'||p.state==='stay');
      const inRoom=want.filter(p=>p.state==='stay'),late=want.filter(p=>p.state!=='stay');
      const what=mode==='meeting'?'all-hands':mode==='leads'?'leads meeting':'study session';
      if(!late.length){say(`Everyone is here (${inRoom.length}/${want.length}). The ${what} starts! `+why);endAt=T+22;}
      else if(T-callAt>30){
        say(`${late.map(p=>p.name).join(', ')} are still walking over. We start now and send them the notes.`);
        late.forEach(p=>logComm(`Director → ${p.name}: ${what} notes (late arrival)`)); endAt=T+22;
      }else if(notice) notice.textContent=`Director: ${what} starting. Here ${inRoom.length}/${want.length} · still coming: ${late.slice(0,4).map(p=>p.name).join(', ')}${late.length>4?' +'+(late.length-4):''}`;
    }else if(mode!=='work'&&T>=endAt){
      logComm(mode==='leads'?'Director → team leads: all checked, pass the result on':'Director → everyone: meeting notes shared');
      say(mode==='meeting'?'Meeting over! Back to your desks.':mode==='leads'?'Leads meeting over! Pass the result to your team.':'Study over! Share what you learned.');
      setMode('work'); endAt=null; nextAuto=T+45+rnd()*40;
    }
  }
  /* ---------------- the night shift (#21) ---------------- */
  // From about 9 pm on the office's clock (LOOK.phase().hour, so window.STUDIO_HOUR previews it) people go home one
  // by one: out through their room's door and off the left end of the ground floor's first corridor (the lift first,
  // from upstairs or the basement). They come back between 7 and
  // 8:30 am. Staying: you, anyone holding real work (the yellow !) or a busy agent (the blue spinner), so nothing
  // waiting on you is hidden; if something comes up at night, its person comes back in. A desk whose person is home
  // is dark, and clicking it says who sits there and when they're back. Opening the Studio at night starts with them
  // already gone; meetings wait for the morning.
  const EC=0, EXIT={x:-10,y:CORS[EC]};               // out at the left end of the ground floor's first corridor
  const leaveAt=p=>21+(hashStr(p.name||'')%48)/60,backAt=p=>7+(hashStr((p.name||'')+'am')%90)/60;
  const atNight=(p,h)=>h>=leaveAt(p)||h<backAt(p);
  const staysLate=p=>p.room==='ceo'||!!p.real||!!p.busy;
  const hhmm=h=>{const m=Math.round(h*60);return `${Math.floor(m/60)}:${String(m%60).padStart(2,'0')}`;};
  function exitPts(r,from){                        // from a spot in room r to outside, through the hall
    const G=FLOORS[GF];
    if(r.fl!==GF){                                 // another floor: down (or up) in the lift first
      const pts=[...toLift(r,from),...fromLift(GF,null)];
      if(G.lc!==EC) pts.push({x:HALL_X,y:CORS[EC]});
      pts.push({...EXIT});
      return pts;
    }
    const ci=corridorFor(r,r.row),pts=[{x:r.dx,y:from.y},...doorOut(r,ci),{x:HALL_X,y:CORS[ci]}];
    if(ci!==EC) pts.push({x:HALL_X,y:CORS[EC]});
    pts.push({...EXIT});
    return pts;
  }
  function entryPts(r,seat){                       // the way in from outside to a seat (exitPts backwards)
    if(r.fl!==GF){
      const G=FLOORS[GF],pts=[{x:HALL_X,y:CORS[EC]}];
      if(G.lc!==EC) pts.push({x:HALL_X,y:CORS[G.lc]});
      pts.push({x:G.lift.x,y:G.lift.y,ride:true},...fromLift(r.fl,r,seat));
      return pts;
    }
    return [...exitPts(r,seat).reverse().slice(1),{...seat}];
  }
  let shiftClock=0,shiftFirst=true,nightSaid=false;
  const homeCount=()=>staff.filter(p=>p.home||p.after==='home').length;
  const offHours=()=>{const h=LOOK.phase().hour;return h>=21||h<8.5;};   // from the first to leave to the last back
  function nightShift(dt){
    if(!prevSnap) return;                            // not before the first load says who holds real work (applyReal); the 1 s timer waits too, so the first check comes right after the load
    shiftClock-=dt; if(shiftClock>0) return; shiftClock=1;
    const h=LOOK.phase().hour,first=shiftFirst; shiftFirst=false;
    staff.forEach(p=>{
      const night=atNight(p,h)&&!staysLate(p);
      if(night&&!p.home&&p.after!=='home'){
        if(first){goneHome(p);Object.assign(p,{x:EXIT.x,y:EXIT.y,fl:0});nightSaid=true;return;}
        if(mode!=='work'||p.state==='walk'||p.state==='talk'||p.state==='stay') return;   // after what they're doing
        p.path=exitPts(RM[walkFrom(p,p.where)]||RM[p.room],{x:p.x,y:p.y}); p.state='walk'; p.after='home';
        p.doing='heading home for the night';
        if(!nightSaid){nightSaid=true;logComm('Office: the team is heading home for the night. Anyone with something waiting on you stays.');}
      }else if(!night&&p.home){
        p.home=false; Object.assign(p,{x:EXIT.x,y:EXIT.y,fl:0}); p.where=p.room;
        p.path=entryPts(RM[p.room],p.seat); p.state='walk'; p.after='work';
        p.doing=p.real?'called in: something is waiting on you':'coming in for the day';
        if(p.real) logComm(`${p.name}: on my way in. Something is waiting on you.`);
        else if(nightSaid&&h<12){nightSaid=false;logComm('Office: good morning! The team is coming in.');}
      }
    });
  }
  function goneHome(p){
    p.home=true;p.state='home';p.where=p.room;p.path=[];p.after=null;
    p.doing=`Gone home for the night, back about ${hhmm(backAt(p))}`;
    if(sel===p){sel=null;}
  }
  function go(p,roomId,spot,doing,after){
    p.path=route({x:p.x,y:p.y},walkFrom(p,p.where),roomId,spot);
    p.where=roomId; p.state='walk'; p.doing=doing; p.after=after;
  }
  const COLLAB={
   gm:[['plan','the next video direction'],['rvc','the new cast sheet'],['rvv','the check results'],['legal','what is waiting on you'],['copy','the upload checklist']],
   legal:[['copy','the upload rules'],['script','a line that is hard to show'],['gm','the review results']],
   arch:[['gm','the ledger and notes'],['rvv','last time\'s staging traps']],
   plan:[['script','the new idea and script direction'],['grow','what titles worked'],['rndc','which character the story needs']],
   script:[['plan','the running time'],['sound','line length and voice speed'],['rvv','a line the camera cannot show'],['legal','a line to check']],
   rndv:[['prod','a new move'],['rndc','a character rig'],['rvv','an odd move']],
   rndc:[['rvc','a new character sheet'],['copy','whether a character looks too close to one that exists'],['rndv','how a joint should move'],['gm','the reference pictures']],
   prod:[['sound','scene length and the voice'],['rvv','the storyboard sheets'],['rndv','a shot that came out odd'],['rndc','a character face']],
   sound:[['prod','when the sound lands'],['script','how a line is said']],
   rvc:[['rndc','what to fix'],['copy','the review result'],['prod','how a character looks in a shot']],
   rvv:[['prod','the shots to fix'],['script','a hard line'],['gm','the second check']],
   copy:[['legal','the rules'],['rndc','a name or look that is too close'],['grow','the title and thumbnail wording']],
   grow:[['plan','a popular theme'],['prod','a shot for the thumbnail'],['copy','the thumbnail wording']],
  };
  // Office chatter: a line is "Who: what they said". The part before the first ": " is shown in bold, with
  // the time at the end. Lines come from talks and meetings, from desk chatter (ambient) and from reactions to
  // real changes in your videos (reactToChanges).
  let commsN=0,lastComm='';
  const commsEl=$('#stuComms'),COMMS_CAP=24,SAY_FOR=3.5;
  function logComm(t){
    if(!commsEl||t===lastComm)return;
    lastComm=t; commsN++;
    if(commsN===1) commsEl.innerHTML='';
    const i=t.indexOf(': '),li=document.createElement('li');
    const b=document.createElement('b'),s=document.createElement('span'),tm=document.createElement('small');
    b.textContent=i>0?t.slice(0,i):t; s.textContent=i>0?t.slice(i+2):'';
    const d=new Date(); tm.textContent=d.getHours()+':'+String(d.getMinutes()).padStart(2,'0');
    tm.style.cssText='margin-left:auto;color:var(--faint)';
    li.append(b,s,tm); commsEl.prepend(li);
    while(commsEl.children.length>COMMS_CAP) commsEl.lastChild.remove();
  }
  function said(who,line){                      // a name, or the worker itself (an agent with two desks)
    const p=typeof who==='string'?staff.find(x=>x.name===who):who;
    if(p) p.say=T+SAY_FOR;
    logComm(`${p?p.name:who}: ${line}`);
  }
  // desk chatter, one pool per room. A function makes a line from the real data, or returns null to skip.
  const HERE=p=>{const c=clips.find(c=>c.room===p.room&&c.state!=='walk');return c?`Looking over ${c.name} now.`:null;};
  const WAITING=()=>{const n=(DATA.home.videos||[]).reduce((a,v)=>a+v.items.length,0);return n?`${n} thing${n===1?'':'s'} waiting on the boss. No rush.`:'Nothing is waiting on the boss. Nice.';};
  const CHAT={
   gm:[WAITING,'Remember: every stop waits for the boss.','Who has the latest plan.json?','Quick check: is anything stuck on me?'],
   legal:[WAITING,'Marking that note as done.','This stop is ready for the boss.','Sending it back for a re-check after the fix.'],
   arch:[()=>{const n=(DATA.videos||[]).filter(v=>v.uploaded).length;return n?`${n} video${n===1?'':'s'} uploaded so far.`:null;},'The ledger is up to date.','Filing the old scripts.'],
   plan:[()=>{const n=(DATA.home.ideas||[]).length;return n?`${n} idea${n===1?'':'s'} marked next. Which one first?`:null;},HERE,'What is the rule, in one sentence?','The hook has to land in the first second.','Does the ending pay off the rule?'],
   script:[HERE,'Can we say that in five words?','That line has nothing to show.','Every line needs something the camera can see.','Trimming it under 150 seconds.'],
   sound:[HERE,'Mic check, one two.','The voice is louder than the music. Good.','Re-timing that beat.'],
   rvc:[HERE,'Nobody is hidden on the cast sheet.','Hands look right this time.','Is that face too small?'],
   rndv:['The new set needs a door.','Checking assets/models before building anything.','Smoother on the landing, please.'],
   rndc:['New outfit fitted.','That face reads well at phone size.','Only a new character if the script needs one.'],
   rvv:[HERE,'Is that the back of a head?','Two people overlap there. Moving one.','Storyboard sheet printed.'],
   prod:[()=>{const e=Object.entries(RENDER)[0];return e?`${e[0]} is at ${renderPct(e[1])}%.`:null;},HERE,'Preview first, then the final.','Only re-render the beats that changed.','Frames look clean.'],
   copy:[HERE,'The thumbnail needs bigger text.','The upload checklist is ready.'],
   grow:['Titles that tell the truth.','That title is clickbait. Try again.','Which thumbnail got the most clicks?'],
   vault:[()=>{const f=vaultFree();return f?`Cleanup would free ${gbText(f)} down here.`:null;},
     ()=>{const b=vaultBoxes();if(!b||!b.length)return null;const v=b.reduce((a,x)=>x.size>a.size?x:a);return `${v.name} is the biggest box, ${gbText(v.size)}.`;},
     ()=>{const t=(vaultBoxes()||[]).filter(vaultTaped);return t.length?`${t[0].name} stays taped shut until it finishes.`:null;},
     'Every frame as a full-size picture. No wonder the boxes are heavy.','Mind the hand truck.'],
   cal:[()=>{const i=planNext();return i?`Next on the board: ${planText(i)}.`:null;},
     ()=>{const i=planDue()[0];return i?`That red pin means start it now: ${i.title}.`:null;},
     ()=>planItems().length?null:'Nothing on the board yet. Anyone saving an idea for Halloween?',
     'Moving that pin to next week.','Three months ahead, no more. Plans change.'],
  };
  const CHAT_ANY=['Coffee, anyone?','Back in five.','Nice work, team.','Has anyone seen my stapler?','Is it lunch yet?'];
  const REPLIES=['Got it, thanks.','On it.','Let me check and get back to you.','Good catch.','Write that down for the Study.','Makes sense.'];
  let nextChat=6;
  function ambient(){
    if(mode!=='work'||OFFLINE||T<nextChat) return;
    nextChat=T+7+rnd()*8;
    const cands=staff.filter(p=>p.room!=='ceo'&&p.state==='work'&&p.where===p.room&&!p.talk);
    if(!cands.length) return;
    const p=pick(cands),pool=[...(CHAT[p.room]||[]),...(rnd()<.25?CHAT_ANY:[])];
    let line=null;
    for(let k=0;k<4&&!line;k++){const c=pick(pool);line=typeof c==='function'?c(p):c;}
    if(line) said(p.name,line);
  }
  // reactions to what really changed between two loads (the first load only sets the starting point)
  let prevSnap=null;
  function snapshot(){
    const needs=new Map();
    (DATA.home.videos||[]).forEach(v=>v.items.forEach(i=>needs.set(v.name+'|'+i.kind+'|'+i.text,[v,i])));
    return {needs,renders:new Map(Object.entries(RENDER).map(([n,p])=>[n,!!(p&&p.stalled)])),
      ups:new Set((DATA.videos||[]).filter(v=>v.uploaded).map(v=>v.name)),ideas:DATA.home.ideas_total||0,
      rooms:new Map((DATA.videos||[]).map(v=>[v.name,roomOf(v)]))};
  }
  function reactToChanges(){
    const now=snapshot(),was=prevSnap; prevSnap=now;
    if(!was) return;
    now.needs.forEach(([v,i],k)=>{if(!was.needs.has(k))said('Review lead',`${v.name}: ${i.text}. Over to you, boss.`);});
    was.needs.forEach(([v,i],k)=>{if(!now.needs.has(k)&&i.kind==='approve')said('Director',`Thanks for the OK on ${v.name}!`);});
    now.renders.forEach((st,n)=>{
      const w=was.renders.get(n);
      if(w===undefined) said('Render lead',`The belt is running: ${n} is rendering.`);
      else if(st&&!w) said('Render lead',`${n} stopped making frames. Can someone look?`);
      else if(!st&&w) said('Render lead',`${n} is moving again.`);
    });
    was.renders.forEach((st,n)=>{if(now.renders.has(n))return;
      said('Render lead',`${n} is off the belt.`);
      if(!st){LOOKS[RM.prod.fl].celebrate('prod','bell',T);ding([1319,1047],.5);}});   // a stalled one that went away isn't a win
    const up=[...now.ups].filter(n=>!was.ups.has(n));
    up.forEach(n=>said('Archivist',`Filed ${n} in the Archive. Nice one!`));
    if(up.length) cheer();
    if(now.ideas>was.ideas){const d=now.ideas-was.ideas;said((staff.find(p=>p.room==='plan'&&p.crew&&p.crew.name==='Pitch writer')||{}).name||'Pitch writer',`${d} new idea${d===1?'':'s'} on the wall.`);}
    now.rooms.forEach((rid,n)=>{
      const w=was.rooms.get(n);
      if(!w||w===rid||!RM[rid]||!RM[w]) return;
      const lead=staff.find(p=>p.room===rid&&p.lead);
      if(lead) said(lead.name,`${n} just came over from ${RM[w].n}. Welcome!`);
    });
  }
  // A video marked uploaded (#21): confetti in the Archive, and everyone not walking or talking hops for a moment.
  // Reduced motion: no confetti and no hopping, just the Office chatter line.
  const CHEER_FOR=2.6;
  function cheer(){
    LOOKS[RM.arch.fl].celebrate('arch','confetti',T);
    staff.forEach(p=>{if(p.state!=='walk'&&p.state!=='talk')p.cheer=T+CHEER_FOR;});
    ding([523,659,784,1047],.2);
  }
  // a few notes, only with the Studio's Sound on
  function ding(notes,gap){
    if(!soundOn||!actx) return;
    notes.forEach((f,i)=>setTimeout(()=>blip(f,.35,.03,'sine'),i*gap*1000));
  }
  function collab(p){
    const opts=(COLLAB[p.room]||[]).map(([rid,topic])=>[rid,topic,
      staff.filter(q=>q.room===rid&&q.where===rid&&q.state==='work'&&!q.talk&&q!==p)]).filter(o=>o[2].length);
    if(!opts.length)return false;
    const [rid,topic,cands]=pick(opts),q=pick(cands);
    const side=q.seat.x<RM[rid].dx?9:-9;
    p.meet={q,topic};
    go(p,rid,{x:q.seat.x+side,y:q.seat.y+1},`heading to ${q.name} about ${topic}`,'talk');
    return true;
  }
  function endTalk(p){
    const q=p.talk; p.talk=null; p.meet=null;
    if(q){q.talk=null;q.state='work';q.wait=3+rnd()*6;q.doing=jobOf(q);}
  }
  function think(p){
    if(mode!=='work'||p.home||p.after==='home')return;
    if(p.name==='Director'){
      const t=directorTarget(),rid=t?t.room:'gm';
      if(p.where!==rid){
        const r=RM[rid],spot=rid==='gm'?{...p.seat}:spotIn(r,98);
        go(p,rid,spot,t?`heading to ${r.title} to check ${t.v.title||t.v.name}`:'heading back to Control','director');
        return;
      }
      p.state='work';p.wait=4+rnd()*5;
      p.doing=t?`Watching ${t.v.title||t.v.name} at ${stageLabel(t.v)} in ${RM[rid].title}`:jobOf(p);
      return;
    }
    if(p.where!==p.room){go(p,p.room,{...p.seat},'heading back to my desk','work');return;}
    if(p.room==='ceo'||rnd()<(p.busy ? .9 : p.real ? .6 : .4)){p.state='work';p.wait=6+rnd()*9;p.doing=jobOf(p);return;}
    if(rnd()<.6&&collab(p))return;
    const u=rnd();
    let target,doing;
    if(u<.25&&p.room!=='gm'){target='gm';doing='heading to Control to report';}
    else if(u<.5){target='arch';doing='heading to the Archive to read the notes';}
    else if(u<.65){target='study';doing='heading to Study to read';}
    else{const o=pick(ROOMS.filter(r=>r.row>0&&r.id!==p.room));target=o.id;doing=`heading to ${o.n} to compare notes`;}
    if(target===p.room){p.wait=4;return;}
    go(p,target,spotIn(RM[target],99),doing,'visit');
  }
  function setMode(m){
    mode=m;
    staff.forEach(p=>{if(p.state==='talk'){p.state='work';p.wait=1+rnd()*2;}p.talk=null;p.meet=null;});
    if(m==='work'){staff.forEach(p=>{if(p.home||p.after==='home')return;if(p.state!=='walk'){p.state='visit';p.wait=rnd()*2;}else p.after='visit';});return;}
    const roomId=m==='study'?'study':'meet';
    const director=staff.find(p=>p.role==='Director');
    const inToday=p=>!p.home&&p.after!=='home';       // the night shift: whoever went home misses it
    let who=(m==='meeting'?staff.filter(p=>p.room!=='ceo'):staff.filter(p=>p.lead&&(m==='leads'||p.role!=='Director'))).filter(inToday);
    let k=0;
    if(m!=='study'&&inToday(director)) who=[director,...who.filter(p=>p!==director)];
    const inGroup=new Set(who); if(m==='study'&&inToday(director)) inGroup.add(director);
    staff.forEach(p=>{
      if(!inToday(p)) return;
      if(!inGroup.has(p)&&p.where!==p.room) go(p,p.room,{...p.seat},'heading back to my desk','work');
      else if(!inGroup.has(p)&&p.state==='stay'){p.state='work';p.doing=jobOf(p);}
    });
    if(m==='study'&&inToday(director)) go(director,'study',{x:RM.study.x+100,y:RM.study.y+64},'heading to the study session','stay');   // at the table's head
    who.forEach(p=>go(p,roomId,spotIn(RM[roomId],k++),m==='meeting'?'heading to the all-hands':m==='leads'?'heading to the leads meeting':'heading to the study session','stay'));
  }
  function arrive(p){
    if(p.after==='home'){goneHome(p);return;}
    if(p.after==='director'){
      p.state='work';p.face='down';p.wait=5+rnd()*6;
      const t=directorTarget();
      p.doing=t?`Watching ${t.v.title||t.v.name} at ${stageLabel(t.v)} in ${RM[t.room].title}`:'Watching the office from Control';
      return;
    }
    if(p.after==='talk'){
      const m=p.meet,q=m&&m.q;
      if(q&&mode==='work'&&q.where===q.room&&q.state==='work'&&!q.talk){
        p.state=q.state='talk';p.talk=q;q.talk=p;p.host=true;q.host=false;
        p.wait=6+rnd()*5;p.face=q.x>p.x?'right':'left';q.face=p.x>q.x?'right':'left';
        p.doing=`talking with ${q.name}: ${m.topic}`;q.doing=`talking with ${p.name}: ${m.topic}`;
        logComm(`${p.name} → ${q.name}: ${m.topic}`);
      }else{
        p.state='visit';p.wait=2+rnd()*2;p.face='down';
        p.doing=`${q?q.name:'They'} were away, so I left a note: ${m?m.topic:''}`;
        if(m)logComm(`${p.name}: left ${q?q.name:'the room'} a note about ${m.topic}`);
        p.meet=null;
      }
      return;
    }
    p.state=p.after;p.face='down';p.wait=5+rnd()*6;
    if(p.state==='stay') p.doing=mode==='meeting'?(p.role==='Director'?'Running the all-hands: the new video plan':'All-hands: hearing the plan')
      :mode==='leads'?(p.role==='Director'?'Leads meeting: checking what the leads shared':'Leads meeting: sharing what my team found')
      :(p.role==='Director'?'Study session: what makes a short hold':'Study session: how the best shorts hook');
    else if(p.state==='visit') p.doing=p.doing.replace(/^heading to /,'at ');
    else p.doing=jobOf(p);
  }
  // The lift: you step in on one floor and out on the other at once (a cut, so reduced motion needs nothing more).
  // The doors on both floors open for a moment (liftOpen), and the one you can see dings.
  const liftT=FLOORS.map(()=>-9);
  function ride(p,t){
    const from=p.fl??GF;
    p.x=t.x;p.y=t.y;p.fl=t.fl;p.path.shift();p.face='down';
    liftT[from]=liftT[t.fl]=T;
    if(t.fl===VIEW||from===VIEW) blip(880,.08,.02,'sine');
    if(sel===p&&t.fl!==VIEW) say(`${p.name} took the lift to the ${FLOORS[t.fl].n.toLowerCase()}.`);
  }
  const liftOpen=fl=>T-liftT[fl]<.9||[...staff,...clips].some(p=>!p.home&&(p.fl??GF)===fl&&Math.hypot(p.x-FLOORS[fl].lift.x,p.y-FLOORS[fl].lift.y)<12);
  // Finish the route in one tick, keeping lift changes and the usual arrival effects.
  function skipWalk(p,onArrival){
    while(p.path.length){
      const t=p.path[0];
      if(t.jump) ride(p,t);
      else{p.x=t.x;p.y=t.y;p.path.shift();}
    }
    onArrival(p);
  }
  function update(dt){
    clips.forEach(p=>{
      if(p.state!=='walk') return;
      if(REDUCED) return skipWalk(p,arriveClip);
      const t=p.path[0];
      if(!t){arriveClip(p);return;}
      if(t.jump){ride(p,t);return;}
      const dx=t.x-p.x,dy=t.y-p.y,d=Math.hypot(dx,dy),v=34*dt;
      if(d<=v){p.x=t.x;p.y=t.y;p.path.shift();}
      else{p.x+=dx/d*v;p.y+=dy/d*v;}
      if(d>.01)p.face=Math.abs(dx)>Math.abs(dy)?(dx>0?'right':'left'):(dy>0?'down':'up');
      p.step+=dt*8;
    });
    nightShift(dt);
    staff.forEach(p=>{
      if(p.home) return;
      if(p.state==='walk'){
        if(REDUCED) return skipWalk(p,arrive);
        const t=p.path[0];
        if(!t){arrive(p);return;}
        if(t.jump){ride(p,t);return;}
        const dx=t.x-p.x,dy=t.y-p.y,d=Math.hypot(dx,dy),v=(p.after==='stay'?40:28)*dt;
        if(d<=v){p.x=t.x;p.y=t.y;p.path.shift();}
        else{p.x+=dx/d*v;p.y+=dy/d*v;}
        if(d>.01)p.face=Math.abs(dx)>Math.abs(dy)?(dx>0?'right':'left'):(dy>0?'down':'up');
        p.step+=dt*8;
        return;
      }
      if(p.state==='stay')return;
      if(p.state==='talk'){
        if(!p.host)return;
        p.wait-=dt;
        if(p.wait<=0){
          const q=p.talk;                  // the other one answers before they both go back to work
          if(q&&rnd()<.6){q.say=T+SAY_FOR;logComm(`${q.name} → ${p.name}: ${pick(REPLIES)}`);}
          endTalk(p);p.state='visit';think(p);
        }
        return;
      }
      p.wait-=dt;
      if(p.wait<=0)think(p);
    });
  }

  /* ---------------- drawing ---------------- */
  // Floors and walls (with their doors) are drawn by studio_look.js.
  function desk(d,on){
    LOOK.shadow(d.x+1,d.y+14,d.w);
    P(d.x,d.y+6,d.w,7,'#8b5a2b');P(d.x,d.y+6,d.w,1,'#a9743c');P(d.x,d.y+12,d.w,2,'#6b4320');
    const mw=d.big?10:8,mx=d.x+d.w/2-mw/2;
    P(mx-1,d.y-1,mw+2,8,'#2b2f36');
    P(mx,d.y,mw,6,on?(Math.floor(T*2+d.x)%7?'#7fd0ff':'#c4ecff'):'#1d2b3a');
    if(on)P(mx+1,d.y+1+Math.floor(T*3+d.x)%4,mw-3,1,'#e8f7ff');
    P(d.x+d.w/2-1,d.y+7,2,1,'#2b2f36');
    LOOK.mug(d,on,T);
  }
  function plant(x,y){
    const s=LOOK.plantSway(x,T);
    P(x-4,y+5,9,2,'rgba(0,0,0,.18)');
    P(x-3,y,6,5,'#b5653a');P(x-3,y,6,1,'#cf7c4c');P(x-4,y-6,8,6,'#3f9a4a');P(x-2+s,y-8,4,3,'#58b85e');P(x-4+s,y-6,1,2,'#58b85e');
  }
  function clockFace(x,y){
    const d=new Date(),h=d.getHours()%12,m=d.getMinutes();
    P(x-4,y-4,9,9,'#3a2f28');P(x-3,y-3,7,7,'#f7f1e3');P(x,y,1,1,'#3a2f28');
    const ha=(h+m/60)/12*Math.PI*2-Math.PI/2,ma=m/60*Math.PI*2-Math.PI/2;
    for(let i=1;i<=2;i++)P(Math.round(x+Math.cos(ha)*i),Math.round(y+Math.sin(ha)*i),1,1,'#3a2f28');
    for(let i=1;i<=3;i++)P(Math.round(x+Math.cos(ma)*i),Math.round(y+Math.sin(ma)*i),1,1,'#e8604c');
  }
  function statusLights(lit){
    const st=statusMap(lit),col={green:'#6ee36e',amber:'#ffc247',red:'#ff6b5e',off:'#4a4f58'};
    ROOMS.filter(onView).forEach(r=>{
      const s=st[r.id],x=r.x+r.w-9,y=r.y+1;
      const blink=s==='red'&&!REDUCED&&Math.floor(T*2)%2===0;
      P(x-1,y-1,5,5,'rgba(0,0,0,.45)');
      P(x,y,3,3,blink?col.off:col[s]);
      if(s!=='off'&&!blink) P(x+1,y+1,1,1,'rgba(255,255,255,.7)');
    });
  }
  // The delivery cart does a loop in the ground floor's first corridor that follows the pipeline. It goes right along the
  // top doors (Ideas, Pre-pro, Script, Voice), drops down to the other lane at Cast, then goes left along the
  // bottom doors (Sets, Staging) and back up to Ideas. It stops at each door to pick up that team's work: the
  // box tape turns that team's colour. Its position comes only from T, so pausing and the speed button
  // just work, and it never jumps.
  const CART=(()=>{
    const cy=CORS[0],top=cy+2,bot=cy+8,SPEED=14,STOP=1.8;   // the ground floor's corridor between the two rows
    const stops=[['meet',top],['plan',top],['script',top],['sound',top],['rvc',bot],['rndv',bot],['rvv',bot]]
      .map(([id,y])=>({id,x:RM[id].dx,y}));
    const legs=[];let t=0;
    stops.forEach((s,i)=>{
      const n=stops[(i+1)%stops.length],d=Math.hypot(n.x-s.x,n.y-s.y);
      legs.push({s,n,t0:t,stopEnd:t+STOP,end:t+STOP+d/SPEED});
      t+=STOP+d/SPEED;
    });
    return {legs,total:t};
  })();
  function cart(){
    const tt=REDUCED?CART.legs[0].stopEnd-.1:T%CART.total;
    const L=CART.legs.find(l=>tt<l.end)||CART.legs[CART.legs.length-1];
    let cx,by,dir,hop=0,tape;
    if(tt<L.stopEnd){                     // parked at a door: load up, and the tape turns this team's colour
      const k=(tt-L.t0)/(L.stopEnd-L.t0);
      cx=L.s.x;by=L.s.y;
      const prev=CART.legs[(CART.legs.indexOf(L)+CART.legs.length-1)%CART.legs.length];
      tape=TC[(k<.5?prev.s:L.s).id];
      hop=!REDUCED&&k>.25&&k<.75&&Math.floor(T*6)%2?1:0;
      dir=L.n.x>=L.s.x?1:-1;
    }else{
      const k=(tt-L.stopEnd)/(L.end-L.stopEnd);
      cx=L.s.x+(L.n.x-L.s.x)*k;by=L.s.y+(L.n.y-L.s.y)*k;
      tape=TC[L.s.id];
      dir=L.n.x>L.s.x?1:L.n.x<L.s.x?-1:(L.s.y<L.n.y?1:-1);
    }
    const x=Math.round(cx-6);by=Math.round(by);
    const hx=dir>0?x-2:x+12;              // the push handle trails behind the way it is going
    P(hx,by-8,2,4,'#59616e');P(dir>0?hx:hx-1,by-9,3,1,'#8b95a5');
    P(x,by-5,12,5,'#6b4320');P(x+1,by-6,10,1,'#8b5a2b');
    P(x+2,by-9-hop,8,3,'#c9975a');P(x+3,by-8-hop,6,1,'#e3b878');P(x+5,by-9-hop,2,3,tape);
    const spin=REDUCED?0:Math.floor(cx/2)%2;  // the wheels tick round as it rolls
    P(x+2,by,3,2,'#242932');P(x+8,by,3,2,'#242932');
    P(x+3+spin,by,1,1,'#59616e');P(x+9+spin,by,1,1,'#59616e');
  }
  function furniture(r){
    const {x,y,w,h}=r;
    if(r.id==='ceo'){
      P(x+w-12,y+16,3,38,'#e0c06a');P(x+w-10,y+14,7,5,'#ffd23f');
      P(r.dx-46,y+60,92,16,'#b8902f');P(r.dx-44,y+62,88,12,'#c9a443');plant(x+12,y+30);
    }
    if(r.id==='gm'){
      P(x+8,y+62,16,10,'#2b2f36');P(x+10,y+64,12,6,'#4b6a8a');plant(x+w-10,y+28);
      P(x+8,y+14,28,9,'#f3ede0');P(x+12,y+17,14,1,'#e8604c');P(x+12,y+20,10,1,'#3f8efc');
      clockFace(x+w-22,y+20);
    }
    if(r.id==='legal'){
      for(let i=0;i<4;i++)P(x+6+i*6,y+14,5,12,['#8a63d2','#c9c4b8','#5b4a7a','#e0b040'][i]);
      // the whiteboard counts the open review notes across every video (a green tick when there are none)
      P(x+42,y+14,40,12,'#f7f3ea');P(x+42,y+25,40,1,'#9aa3ad');
      const open=openNotes();
      if(!open){P(x+46,y+19,1,1,'#2e9e4f');P(x+47,y+20,1,1,'#2e9e4f');P(x+48,y+21,1,1,'#2e9e4f');for(let i=0;i<4;i++)P(x+49+i,y+20-i,1,1,'#2e9e4f');
        P(x+56,y+18,20,1,'#c9c4b8');P(x+56,y+21,14,1,'#c9c4b8');}
      else{
        digits(Math.min(99,open),x+45,y+17,'#c0392b');
        for(let i=0;i<Math.min(open,15);i++){const gx=x+55+Math.floor(i/5)*9+(i%5)*1.5;
          if(i%5===4)for(let k=0;k<7;k++)P(gx-5+k,y+22-Math.floor(k*.7),1,1,'#8a63d2');else P(gx,y+17,1,6,'#8a63d2');}
      }
      plant(x+w-10,y+28);
    }
    if(r.id==='meet'){
      P(r.dx-24,y+14,48,12,'#f8f8f4');P(r.dx-20,y+17,24,2,'#e8604c');P(r.dx-20,y+21,32,2,'#3f8efc');
      P(r.dx-24,y+26,48,1,'#9aa3ad');
      ideaWalls(r);
      // the challenge board: this week's card pinned up on the whiteboard (yellow, green once done),
      // and a tab under the board for every challenge done so far
      const ch=gameOn()&&WALLS.challenges;
      if(ch&&ch.current){
        const c=ch.current,cx=r.dx+13,cy=y+15;
        P(cx,cy,9,9,c.done?'#9ad48a':'#ffe27a');P(cx,cy+8,9,1,c.done?'#6fae5f':'#d9b84e');P(cx+4,cy,1,1,'#c0392b');
        if(c.done){P(cx+2,cy+5,1,1,'#2e7d32');P(cx+3,cy+6,1,1,'#2e7d32');for(let i=0;i<3;i++)P(cx+4+i,cy+5-i,1,1,'#2e7d32');}
        else{P(cx+2,cy+3,5,1,'#8a7a3a');P(cx+2,cy+5,4,1,'#8a7a3a');}
      }
      if(ch) for(let i=0;i<Math.min(12,ch.done||0);i++) P(r.dx-23+i*4,y+27,3,2,['#e8604c','#3f8efc','#20b39a','#e0b040'][i%4]);
    }
    if(r.id==='study'){
      P(x+8,y+14,44,14,'#f8f8f4');P(x+12,y+17,22,2,'#e8604c');P(x+12,y+22,16,2,'#3f8efc');
      P(x+w-9,y+24,3,42,'#c94f3d');P(x+w-14,y+24,3,42,'#e0b040');plant(x+w-12,y+h-12);
    }
    if(r.id==='arch'){
      // one book per uploaded video, oldest first; the empty slots fill up as you upload
      const up=uploadedOldestFirst();let k=0;
      const shelf=(sx,sy,sw)=>{                    // one shelf; its books are the next uploads in line
        P(sx,sy,sw,13,'#7a5a3a');P(sx,sy+11,sw,2,'#5a3f26');
        for(let j=0,per=Math.floor((sw-6)/5.5);j<per;j++,k++){
          const v=up[k],bx=sx+2+j*5.5;
          if(!v){P(bx,sy+10,4,1,'#6b4d31');continue;}
          const hh=hashStr(v.name),bh=7+hh%3,col=['#e8604c','#3f8efc','#20b39a','#e0b040','#d65aa0','#8a63d2'][hh%6];
          P(bx,sy+11-bh,4,bh,col);P(bx,sy+11-bh,4,1,light(col,.3));P(bx+1,sy+13-bh,2,1,light(col,.5));
        }
      };
      for(let i=0;i<3;i++) shelf(x+6,y+12+i*18,w-12);
      [x+6,x+w-48].forEach(bx=>{P(bx-1,y+h-38,44,34,'#5a3f26');shelf(bx+1,y+h-36,40);shelf(bx+1,y+h-20,40);});
    }
    if(r.floor==='lab'&&r.id!=='rndv'){             // the Sets lab has a pegboard instead (studio_look.js)
      P(x+6,y+12,w-12,9,'#c7d3d1');
      const n=4,gap=(w-36)/(n-1);
      for(let i=0;i<n;i++)P(x+10+Math.round(i*gap),y+13,16,6,'#7fd0ff');
    }
    if(r.floor==='check'){P(x+w-16,y+9,10,7,'#f2b134');P(x+w-14,y+10,3,5,'#e8604c');P(x+w-10,y+10,3,5,'#3f8efc');}
    if(['rvv','grow','plan','script','sound','copy','rvc','rndv','rndc'].includes(r.id))plant(x+w-10,y+h-12);
    if(r.id==='sound'){P(x+18,y+h-30,34,14,'#2b2f36');P(x+21,y+h-27,28,2,'#7fd0ff');P(x+21,y+h-23,20,2,'#3f8efc');P(x+21,y+h-19,24,2,'#e8604c');}
    if(r.id==='copy'){P(x+20,y+h-28,22,14,'#b8902f');P(x+22,y+h-26,18,10,'#d8b26a');P(x+24,y+h-24,14,1,'#8b6b3a');}
    if(r.id==='grow'){
      // the TV: how long viewers stayed in the last 8 videos with channel numbers (oldest left, newest blinking)
      P(x+17,y+12,36,15,'#2b2f36');P(x+18,y+13,34,12,'#0f1c24');P(x+33,y+27,4,2,'#2b2f36');
      const st=WALLS.stayed;
      if(st&&st.length){
        for(let i=x+19;i<x+51;i+=3)P(i,y+19,1,1,'#2a4250');           // the 50% line
        const pts=st.map((v,i)=>[x+20+(st.length>1?Math.round(i*30/(st.length-1)):15),y+23-Math.round(Math.max(0,Math.min(100,v.stayed))/100*9)]);
        pts.forEach(([px,py],i)=>{
          if(i){const [qx,qy]=pts[i-1];for(let s=0;s<=8;s++)P(Math.round(qx+(px-qx)*s/8),Math.round(qy+(py-qy)*s/8),1,1,'#4f8fb0');}
        });
        pts.forEach(([px,py],i)=>{const last=i===pts.length-1;
          if(!last||REDUCED||Math.floor(T*2)%2) P(px-1,py-1,2,2,st[i].stayed>=50?'#8bc34a':'#ffc247');});
      }else for(let i=0;i<14;i++)P(x+19+((i*7+Math.floor(T*8))%32),y+14+((i*5+Math.floor(T*6))%10),1,1,'#3c5260');  // no signal yet
      const cx=x+w-44,cy=y+h-36;
      P(cx,cy,20,10,'#8b5a2b');P(cx+1,cy,20,1,'#a9743c');
      P(cx+3,cy-8,7,9,'#2b2f36');P(cx+4,cy-7,5,5,'#5a3a22');P(cx+5,cy-5,3,2,'#7fd0ff');
      P(cx+13,cy-4,4,4,'#f7f1e3');P(cx+14,cy-3,2,2,'#5a3a22');
    }
    if(r.id==='prod') renderFloor(r);
    if(r.id==='mach') machineRoom(r);
    if(r.id==='garden') gardenRoom(r);
    if(r.id==='screen') screeningRoom(r);
    if(r.id==='vault') vaultRoom(r);
    if(r.id==='cal') calRoom(r);
    if(r.id==='gm'&&gameOn()) streakCalendar(r);
    roomProps(r);
    LOOKS[r.fl].identity(r,litRooms().has(r.id),T,Object.values(RENDER).some(p=>p&&!p.stalled));
  }
  /* ---------------- room props: 2-3 things per room so no room is just desks and a plant ----------------
   * They sit on the walls, in corners that have no desk, or flat on the floor (rugs), so people can still walk
   * every path and stand in every meeting spot. PROP_SPOTS lists the props that stand on the floor:
   * findClipSpot keeps video characters away from them.
   */
  const PROP_SPOTS={
    sound:[{x:-40,y:88}],meet:[{x:40,y:78},{x:67,y:78},{x:94,y:78}],rvc:[{x:100,y:100}],rndv:[{x:-30,y:92}],rndc:[{x:-26,y:92}],rvv:[{x:-30,y:94}],
    copy:[{x:90,y:98}],grow:[{x:35,y:98},{x:112,y:90}],
    ceo:[{x:32,y:96},{x:-24,y:96}],gm:[{x:37,y:92},{x:-20,y:98}],legal:[{x:30,y:94},{x:-20,y:98}],
    study:[{x:122,y:74},{x:34,y:98},{x:52,y:58}],arch:[{x:26,y:92},{x:-26,y:92},{x:64,y:104}],
  };
  const propSpots=r=>(PROP_SPOTS[r.id]||[]).map(s=>({x:s.x<0?r.x+r.w+s.x:r.x+s.x,y:r.y+s.y}));
  function rug(x,y,w,h,c){
    // a light border band and woven stripes, so it reads as a rug and not a hole in the floor
    P(x,y,w,h,dark(c,.15));P(x+1,y+1,w-2,h-2,c);P(x+3,y+3,w-6,h-6,light(c,.3));P(x+4,y+4,w-8,h-8,c);
    for(let j=y+7;j<y+h-6;j+=5)P(x+6,j,w-12,1,light(c,.18));
    for(let i=x+1;i<x+w-1;i+=2){P(i,y-1,1,1,light(c,.45));P(i,y+h,1,1,light(c,.45));}
  }
  function cabinet(x,y){P(x,y,10,16,'#8b95a5');P(x,y,10,1,'#b8c0c8');for(let i=0;i<3;i++){P(x+1,y+2+i*5,8,4,'#6b7480');P(x+4,y+3+i*5,2,1,'#d6dbe0');}}
  function roomProps(r){
    const {x,y,w,h}=r,lit=litRooms().has(r.id),spin=lit&&!REDUCED;
    if(r.id==='study'){
      rug(x+12,y+36,76,46,'#c98a52');
      P(x+58,y+10,36,12,'#6b4320');P(x+58,y+21,36,1,'#4a2f1d');
      const tr=WALLS.traps;
      if(tr&&tr.length){                          // one binder per section of staging-issues.md; taller = more traps in it
        const top=Math.max(...tr.map(s=>s.count)),n=Math.min(tr.length,11),bw=Math.min(5,Math.max(2,Math.floor(34/n)-1));   // n*(bw+1) <= 34
        tr.slice(0,n).forEach((s,i)=>{const bh=3+Math.round(7*s.count/top),bx=x+59+i*(bw+1),col=['#e8604c','#3f8efc','#e0b040','#20b39a','#8a63d2','#c94f3d'][i%6];
          P(bx,y+21-bh,bw,bh,col);P(bx,y+21-bh,bw,1,light(col,.35));if(bh>5)P(bx,y+18-Math.floor(bh/2),bw,1,'#f3ede0');});
      }else{
        P(x+58,y+15,36,1,'#4a2f1d');
        for(let i=0;i<13;i++)P(x+59+i*2.6,y+11+(i%3===0?1:0),2,4-(i%3===0?1:0),['#e8604c','#3f8efc','#e0b040','#20b39a','#f3ede0'][i%5]);
        for(let i=0;i<13;i++)P(x+59+i*2.6,y+16,2,5,['#8a63d2','#e0b040','#c94f3d','#3f8efc'][i%4]);
      }
      P(x+6,y+56,5,1,'#3a2f28');P(x+8,y+57,1,20,'#3a2f28');P(x+5,y+77,7,2,'#3a2f28');P(x+5,y+51,7,5,'#ffd23f');P(x+6,y+52,5,3,'#fff3b0');
    }
    if(r.id==='meet'){                              // the rug in the middle, and the pitch table on it
      rug(x+20,y+58,95,48,'#c9a36a');
      const tx=x+32,ty=y+70;
      P(tx+2,ty+16,68,2,'rgba(0,0,0,.2)');P(tx,ty,72,16,'#6b4320');P(tx+1,ty+1,70,2,'#8b5a2b');
      P(tx+3,ty+16,2,3,'#4a2f1d');P(tx+67,ty+16,2,3,'#4a2f1d');
      P(tx+6,ty+5,9,7,'#fbf8f0');P(tx+8,ty+7,5,1,'#9aa3ad');P(tx+8,ty+9,4,1,'#9aa3ad');          // a script
      P(tx+20,ty+6,5,5,'#ffe27a');P(tx+27,ty+4,5,5,'#7fd0ff');P(tx+24,ty+10,5,5,'#d8a7ff');       // sticky notes
      P(tx+40,ty+4,14,9,'#2b2f36');P(tx+41,ty+5,12,6,lit?'#3f8efc':'#1a1f27');P(tx+39,ty+12,16,2,'#59616e');   // a laptop
      P(tx+60,ty+6,4,5,'#f3ede0');P(tx+64,ty+7,1,2,'#f3ede0');P(tx+61,ty+5,2,1,'#5a3a22');      // a mug
    }
    if(r.id==='plan'){
      P(x+50,y+10,58,12,'#5c4632');P(x+51,y+11,56,10,'#c9a36a');
      const cards=[[x+53,y+12],[x+60,y+15],[x+67,y+12],[x+74,y+16],[x+81,y+12],[x+88,y+15],[x+95,y+12],[x+101,y+16]];
      cards.forEach(([cx,cy],i)=>{P(cx,cy,6,4,'#fbf8f0');P(cx+1,cy+1,4,1,'#9aa3ad');P(cx+2,cy,1,1,'#e8604c');
        if(i){const [px,py]=cards[i-1];P(Math.min(px,cx)+3,Math.round((py+cy)/2),Math.abs(cx-px),1,'rgba(232,96,76,.7)');}});
      rug(x+44,y+58,47,30,'#7a8fb8');
      cabinet(x+5,y+60);
    }
    if(r.id==='script'){
      P(x+50,y+10,58,12,'#6b4320');P(x+50,y+15,58,1,'#4a2f1d');
      for(let i=0;i<14;i++){P(x+51+i*4,y+11,3,4,['#3f8efc','#f3ede0','#e8604c','#e0b040'][i%4]);P(x+51+i*4,y+16,3,5,['#f3ede0','#20b39a','#3f8efc'][i%3]);}
      P(x+46,y+97,7,8,'#59616e');P(x+46,y+97,7,1,'#8b95a5');P(x+47,y+95,3,3,'#fbf8f0');P(x+50,y+94,2,2,'#e9e4d8');
      P(x+41,y+103,2,2,'#fbf8f0');P(x+55,y+101,3,2,'#e9e4d8');
    }
    if(r.id==='sound'){
      const onAir=clips.some(c=>c.room==='sound')&&(REDUCED||Math.floor(T*1.5)%4!==0);
      P(x+50,y+11,16,7,'#2b2f36');P(x+51,y+12,14,5,onAir?'#e8604c':'#4a2420');P(x+53,y+14,10,1,onAir?'#ffd0c8':'#6b3a34');
      P(x+70,y+9,42,13,'#2b2f36');
      for(let j=0;j<3;j++)for(let i=0;i<10;i++)P(x+71+i*4,y+10+j*4,3,3,(i+j)%2?'#3c4350':'#4b5563');
      const mx=x+w-40,my=y+88;
      P(mx-4,my,9,2,'#2b2f36');P(mx,my-18,1,18,'#59616e');P(mx-2,my-24,5,7,'#2b2f36');P(mx-1,my-23,3,5,'#8b95a5');
      P(mx+4,my-24,1,7,'rgba(230,230,240,.6)');
    }
    if(r.id==='rvc'){
      P(x+50,y+11,58,1,'#8b95a5');P(x+50,y+11,1,4,'#8b95a5');P(x+107,y+11,1,4,'#8b95a5');
      ['#e8604c','#3f8efc','#ffcf5a','#a9e58a','#d8a7ff','#ff9a76','#79d6d0'].forEach((c,i)=>{
        const hx=x+53+i*8;P(hx+2,y+12,1,2,'#59616e');P(hx,y+14,6,2,c);P(hx+1,y+16,4,6,c);P(hx+1,y+16,4,1,dark(c,.2));});
      P(x+w-8,y+56,5,30,'#8b95a5');P(x+w-7,y+57,3,28,'#bfe6ff');P(x+w-6,y+59,1,10,'#f0fbff');
      P(x+96,y+98,9,3,'#6b4320');P(x+97,y+101,1,4,'#4a2f1d');P(x+103,y+101,1,4,'#4a2f1d');
    }
    if(r.id==='rndv'){
      const tx=x+w-30,ty=y+92;
      P(tx-13,ty-6,26,8,'#8b5a2b');P(tx-13,ty+1,26,2,'#6b4320');P(tx-11,ty+3,2,4,'#4a2f1d');P(tx+9,ty+3,2,4,'#4a2f1d');
      const f=spin?Math.floor(T*2)%2:0;
      P(tx-6,ty-7,12,2,'#59616e');
      P(tx-4,ty-14,8,7,f?'#e8d5b0':'#f3e3c0');P(tx-5,ty-17,10,3,'#c94f3d');P(tx-3,ty-19,6,2,'#c94f3d');
      P(f?tx-3:tx+1,ty-12,2,2,'#7fd0ff');P(tx-1,ty-10,2,3,'#6b4320');
      [['#e8604c',0],['#3f8efc',5],['#ffcf5a',10]].forEach(([c,o])=>{P(x+w-48+o,y+100,4,5,'#c9c4b8');P(x+w-48+o,y+100,4,2,c);});
    }
    if(r.id==='rndc'){
      const px=x+w-26,py=y+94;
      P(px-8,py-3,16,5,'#c9c4b8');P(px-8,py+2,16,1,'#8b95a5');
      P(px-1,py-10,3,7,'#4a5563');P(px+2,py-10,1,7,'#4a5563');P(px-2,py-18,6,8,'#20b39a');
      P(px-9,py-18,7,2,'#20b39a');P(px+4,py-18,7,2,'#20b39a');P(px-1,py-24,5,6,'#f4cfae');P(px,py-22,1,1,'#2b2622');P(px+2,py-22,1,1,'#2b2622');
      P(x+w-52,y+98,12,8,'#8b5a2b');P(x+w-52,y+98,12,1,'#a9743c');
      ['#f4cfae','#d9a27a','#c98d64'].forEach((c,i)=>P(x+w-51+i*4,y+95,3,3,c));
    }
    if(r.id==='rvv'){
      P(x+50,y+10,58,12,'#5c4632');
      for(let i=0;i<4;i++){const sx=x+52+i*14;P(sx,y+11,12,10,'#fbf8f0');P(sx+1,y+12,10,5,'#bfe6ff');P(sx+1,y+17,10,3,'#c8e6a0');P(sx+3+i%3*2,y+13,2,4,'#e8604c');}
      const cx=x+w-30,cy=y+96;
      P(cx-12,cy+2,5,1,'#ffcf5a');P(cx-10,cy,1,5,'#ffcf5a');
      P(cx,cy-12,1,14,'#3a2f28');P(cx-4,cy+2,1,3,'#3a2f28');P(cx+4,cy+2,1,3,'#3a2f28');P(cx-4,cy+1,9,1,'#3a2f28');
      P(cx-4,cy-18,9,6,'#2b2f36');P(cx-7,cy-17,3,4,'#59616e');P(cx+2,cy-17,2,2,spin&&Math.floor(T*2)%2?'#ff6b5e':'#7a2e25');
    }
    if(r.id==='copy'){
      const ready=(DATA.home.videos||[]).filter(v=>v.items.some(i=>i.kind==='upload')).length;
      P(x+74,y+9,42,14,'#2b2f36');P(x+75,y+10,40,12,lit?'#16324a':'#1a1f27');   // right of the door
      P(x+78,y+13,5,2,'#ffcf5a');P(x+79,y+12,3,1,'#ffcf5a');P(x+80,y+15,1,4,'#ffcf5a');
      for(let i=0;i<Math.min(ready,4);i++)P(x+86+i*7,y+12,5,8,'#ffdf9e');
      if(!ready)P(x+86,y+15,26,2,'#2f4a62');
      P(x+46,y+90,10,8,'#c9975a');P(x+46,y+90,10,1,'#e3b878');P(x+50,y+90,2,8,'#ecd3a1');
      P(x+70,y+84,40,4,'#8b5a2b');P(x+72,y+88,1,3,'#4a2f1d');P(x+107,y+88,1,3,'#4a2f1d');
      P(x+86,y+82,5,3,'#f3ede0');P(x+87,y+81,3,1,'#5a3a22');
      P(x+66,y+95,48,6,'#5b4a7a');P(x+66,y+101,48,4,'#3f3356');P(x+63,y+93,4,12,'#3f3356');P(x+113,y+93,4,12,'#3f3356');
      P(x+75,y+96,1,4,'#4a3d66');P(x+90,y+96,1,4,'#4a3d66');P(x+105,y+96,1,4,'#4a3d66');
    }
    if(r.id==='grow'){
      P(x+100,y+19,35,2,'#7a5a3a');P(x+100,y+21,35,1,'#5a3f26');                 // right of the door
      [[x+103,'#ffd23f'],[x+114,'#c9c4b8'],[x+125,'#cd8a4a']].forEach(([tx,c])=>{P(tx,y+12,7,4,c);P(tx-1,y+12,1,2,c);P(tx+7,y+12,1,2,c);P(tx+2,y+16,3,1,c);P(tx+1,y+17,5,2,dark(c,.3));P(tx+2,y+13,1,2,light(c,.5));});
      rug(x+16,y+86,46,22,'#4f7a9a');                // a rug under the beanbags
      [[x+22,'#e8604c'],[x+40,'#3f8efc']].forEach(([bx,c])=>{P(bx+2,y+103,12,2,'rgba(0,0,0,.2)');P(bx+2,y+92,10,1,c);P(bx+1,y+93,12,9,c);P(bx,y+95,14,6,c);P(bx+2,y+102,10,1,dark(c,.25));P(bx+3,y+94,5,3,light(c,.3));});
    }
    officeProps(r,lit);
  }
  // The offices upstairs (#71) are 180 x 112, so each gets more: things on the top wall and in the bottom
  // corners, away from the desks, the doors and the middle where people stand.
  function bookcase(bx,by,bw,rows,seed){           // a wooden case with rows of books
    P(bx,by,bw,rows*8+2,'#5a3f26');
    for(let r=0;r<rows;r++){const sy=by+1+r*8;P(bx+1,sy,bw-2,7,'#7a5a3a');
      for(let i=0;i<Math.floor((bw-3)/3);i++){const hh=(seed*31+r*17+i*7)%11;if(hh===0)continue;
        P(bx+2+i*3,sy+7-(4+hh%3),2,4+hh%3,['#e8604c','#3f8efc','#20b39a','#e0b040','#f3ede0','#8a63d2'][hh%6]);}
      P(bx+1,sy+6,bw-2,1,'#4a2f1d');}
  }
  function sofa(sx,sy,sw,c){                        // against the bottom wall, seat facing up
    P(sx+1,sy+13,sw,2,'rgba(0,0,0,.18)');
    P(sx,sy+4,sw,10,dark(c,.25));P(sx+2,sy+6,sw-4,6,c);P(sx+2,sy+6,sw-4,1,light(c,.3));
    P(sx,sy,3,14,dark(c,.35));P(sx+sw-3,sy,3,14,dark(c,.35));
    for(let i=1;i<Math.round(sw/14);i++)P(sx+Math.round(i*sw/Math.round(sw/14)),sy+6,1,5,dark(c,.15));
  }
  function screens(sx,sy,n,on){                     // a row of wall screens with little bar charts
    for(let i=0;i<n;i++){const kx=sx+i*16;P(kx,sy,14,10,'#2b2f36');P(kx+1,sy+1,12,8,on?'#16324a':'#1a1f27');
      if(on)for(let j=0;j<4;j++){const bh=1+((i*5+j*3+Math.floor(T*(REDUCED?0:.5)))%6);P(kx+2+j*3,sy+8-bh,2,bh,['#7fd0ff','#8bc34a','#ffcf5a','#e8604c'][(i+j)%4]);}}
  }
  function officeProps(r,lit){
    const {x,y,w,h}=r;
    if(r.id==='ceo'){
      bookcase(x+108,y+8,46,2,1);                                             // right of the trophy shelf
      sofa(x+10,y+h-20,44,'#7a4a8a');
      P(x+18,y+h-34,28,8,'#6b4320');P(x+19,y+h-34,26,1,'#8b5a2b');P(x+21,y+h-26,1,3,'#4a2f1d');P(x+42,y+h-26,1,3,'#4a2f1d');
      P(x+26,y+h-36,5,3,'#f3ede0');P(x+34,y+h-37,4,4,'#e8604c');           // a cup and a magazine on the table
      const gx=x+w-26,gy=y+h-24;                                              // a globe on a stand
      P(gx-1,gy+14,8,2,'#3a2f28');P(gx+2,gy+9,2,5,'#6b4320');P(gx-1,gy,8,9,'#3f8efc');P(gx,gy+2,3,3,'#58b85e');P(gx+4,gy+5,2,2,'#58b85e');P(gx+1,gy+1,2,1,light('#3f8efc',.4));
    }
    if(r.id==='gm'){
      screens(x+98,y+9,3,lit);                                                // the wall of screens
      const tx=x+16,ty=y+h-26;                                                // a meeting table with four chairs
      P(tx+4,ty-4,7,4,'#3a3f4a');P(tx+30,ty-4,7,4,'#3a3f4a');P(tx+4,ty+11,7,4,'#3a3f4a');P(tx+30,ty+11,7,4,'#3a3f4a');
      P(tx,ty,42,10,'#6b4320');P(tx+1,ty+1,40,1,'#8b5a2b');P(tx+8,ty+3,8,5,'#f3ede0');P(tx+24,ty+4,6,4,'#bfe6ff');
      cabinet(x+w-16,y+h-22);cabinet(x+w-28,y+h-22);
    }
    if(r.id==='legal'){
      P(x+98,y+9,52,16,'#a9743c');P(x+99,y+10,50,14,'#c9975a');             // a corkboard of pinned notes
      for(let i=0;i<7;i++){const nx=x+101+i*7,ny=y+11+(i%2)*5;P(nx,ny,6,6,['#fbf8f0','#ffe27a','#bfe6ff','#ffd0c8'][i%4]);P(nx+1,ny+2,4,1,'#9aa3ad');P(nx+2,ny,1,1,'#c0392b');}
      const dx2=x+12,dy=y+h-22;                                               // the in and out trays, and the stamp
      P(dx2,dy,36,10,'#6b4320');P(dx2+1,dy,34,1,'#8b5a2b');
      P(dx2+3,dy-4,10,4,'#59616e');P(dx2+4,dy-5,8,1,'#fbf8f0');P(dx2+16,dy-3,10,3,'#59616e');P(dx2+17,dy-4,8,1,'#fbf8f0');
      P(dx2+29,dy-5,3,5,'#3a2f28');P(dx2+28,dy-1,5,1,'#8a63d2');
      cabinet(x+w-16,y+h-22);cabinet(x+w-28,y+h-22);
    }
    if(r.id==='study'){
      bookcase(x+100,y+8,46,2,3);                                             // more books along the top wall
      const mt=x+26,my=y+52;                                                  // the meeting table, on the rug
      P(mt+2,my+12,48,2,'rgba(0,0,0,.18)');P(mt,my,52,12,'#6b4320');P(mt+1,my+1,50,1,'#8b5a2b');P(mt+3,my+12,2,2,'#4a2f1d');P(mt+47,my+12,2,2,'#4a2f1d');
      P(mt+8,my+4,8,5,'#f3ede0');P(mt+12,my+4,1,5,'#c9c4b8');P(mt+24,my+3,6,6,'#3f8efc');P(mt+38,my+4,7,4,'#ffe27a');
      rug(x+102,y+60,46,30,'#5f7f5a');                                        // a reading corner: rug, armchair, lamp
      P(x+114,y+66,16,14,'#8a4a32');P(x+116,y+68,12,8,'#a95c3e');P(x+114,y+66,16,3,'#6e3a28');
      P(x+136,y+70,8,6,'#6b4320');P(x+139,y+62,2,8,'#3a2f28');P(x+136,y+58,8,5,lit?'#ffd23f':'#c9a443');
      const tx=x+14,ty=y+h-18;                                                // a side table with open books
      P(tx,ty,40,8,'#6b4320');P(tx+1,ty,38,1,'#8b5a2b');
      P(tx+6,ty+1,10,5,'#f3ede0');P(tx+11,ty+1,1,5,'#c9c4b8');P(tx+22,ty+2,8,4,'#e8604c');
    }
    if(r.id==='arch'){
      const lx=x+w-14,ly=y+12;                                                // the rolling ladder on the long shelves
      P(lx,ly,1,50,'#a9743c');P(lx+5,ly,1,50,'#a9743c');for(let j=ly+4;j<ly+50;j+=6)P(lx,j,6,1,'#c9975a');
      P(x+56,y+h-14,16,10,'#c9975a');P(x+56,y+h-14,16,1,'#e3b878');P(x+63,y+h-14,2,10,'#ecd3a1');   // a box to file
    }
    if(r.id==='grow'){
      P(x+139,y+9,22,18,'#f7f3ea');P(x+139,y+26,22,1,'#9aa3ad');             // the growth chart, going up
      for(let i=0;i<4;i++)P(x+141+i*4,y+22-i*3,3,2,'#20b39a');P(x+156,y+11,3,3,'#20b39a');
      const cx=x+104,cy=y+h-16;                                               // a ring light and a camera on a tripod
      P(cx-1,cy-22,9,9,'#2b2f36');P(cx+1,cy-20,5,5,lit?'#fff3b0':'#59616e');P(cx+3,cy-13,1,13,'#59616e');P(cx,cy,7,1,'#59616e');
      P(cx+14,cy-14,8,5,'#2b2f36');P(cx+20,cy-13,3,3,'#3f8efc');P(cx+17,cy-9,1,9,'#59616e');P(cx+14,cy,8,1,'#59616e');
    }
  }
  // The idea garden (#58): two raised beds of 3 x 4 either side of a path from the door, a plant in each idea's spot
  // (slot 0-11 the left bed, 12-23 the right, from ideas.garden()), the compost heap for the dropped ones and a
  // "+N" sign for the older ideas that don't fit. Plants are hit-tested from gardenRects.
  let gardenRects=[];
  const gardenSpot=(r,s)=>{const b=s<12?0:1,k=s%12;return {x:r.x+(b?112:20)+(k%3)*24,y:r.y+40+Math.floor(k/3)*22};};
  const BLOOMS=['#e8604c','#ffcf5a','#d8a7ff','#ff9a76','#7fd0ff','#f3ede0'];
  function plantArt(p,x,y){
    const soil='#6b4a2e',leaf='#58b85e',dk='#3f9a4a',sw=REDUCED?0:Math.round(Math.sin(T*1.3+p.id)*.6);
    if(p.when&&p.when.state!=='past'){                                // saved for a date (#80): a calendar tag on a
      const due=p.when.state==='due';                                  // stake, red once it's due
      P(x+6,y-8,1,7,'#8b5a2b');P(x+4,y-12,5,5,'#f3ede0');P(x+4,y-12,5,2,due?'#e8604c':'#7fa8d0');
      if(due&&!REDUCED&&Math.floor(T*2)%2)P(x+5,y-9,3,1,'#e8604c');}
    if(p.stage==='pot'){P(x-4,y-6,9,1,'#cf7c4c');P(x-3,y-5,7,5,'#b5653a');P(x-2,y-5,5,1,soil);P(x,y-6,1,1,'#8a6a3a');return;}
    P(x-4,y-2,9,2,soil);P(x-3,y-3,7,1,'#7d5836');
    if(p.stage==='seed'){P(x,y-4,1,1,'#c9a36a');return;}
    if(p.stage==='bud'){                                              // a new idea scored on its pitch card (#42):
      const hb=3+Math.round((p.score||0)/2),c=BLOOMS[p.id%BLOOMS.length];   // taller the better it scored
      P(x+sw,y-2-hb,1,hb,dk);P(x-2+sw,y-4,2,1,leaf);
      P(x-1+sw,y-4-hb,3,2,'#4f9a50');P(x+sw,y-5-hb,1,1,c);return;}
    const h=p.stage==='sprout'?5:9;
    P(x+sw,y-2-h,1,h,dk);
    P(x-2+sw,y-5,2,1,leaf);P(x+1+sw,y-6,2,1,leaf);
    if(p.stage==='sprout'){P(x-1+sw,y-8,1,1,leaf);P(x+1+sw,y-8,1,1,leaf);return;}
    P(x-3+sw,y-8,3,1,leaf);P(x+1+sw,y-9,3,1,leaf);
    const c=BLOOMS[p.id%BLOOMS.length],fx=x+sw,fy=y-13;              // the bloom
    P(fx-1,fy-2,3,1,c);P(fx-2,fy-1,5,3,c);P(fx-1,fy+2,3,1,c);P(fx,fy,1,1,'#ffd23f');P(fx-1,fy-1,1,1,light(c,.35));
  }
  function gardenRoom(r){
    const {x,y,w,h}=r,G=DATA.garden;gardenRects=[];
    P(r.dx-9,y+8,18,h-12,'#c9b48a');                                          // the path from the door
    for(let j=y+12;j<y+h-6;j+=7)P(r.dx-6+((j*5)%7),j,4,2,'#b39d72');
    [x+8,x+100].forEach(bx=>{P(bx,y+24,72,94,'#7a5a3a');P(bx+2,y+26,68,90,'#5a3d26');           // the raised beds
      for(let j=0;j<4;j++)P(bx+3,y+38+j*22,66,2,'#4a301c');});
    P(x+w-66,y+12,10,8,'#59616e');P(x+w-65,y+11,8,2,'#8b95a5');P(x+w-56,y+14,4,1,'#59616e');  // a watering can
    for(let i=0;i<3;i++){P(x+w-40+i*8,y+8,2,14,'#8b5a2b');P(x+w-41+i*8,y+20,4,2,'#59616e');}  // tools on the wall
    if(!G) return;
    G.plants.forEach(p=>{const s=gardenSpot(r,p.slot);plantArt(p,s.x,s.y);gardenRects.push({x:s.x-7,y:s.y-17,w:14,h:19,i:p});});
    const cx=x+10,cy=y+h-24,n=G.heap;                                        // the compost bin, fuller with more dropped ideas
    P(cx,cy,40,20,'#6b4320');P(cx+2,cy+2,36,17,'#3a2a1c');
    const fill=Math.round(15*n/40);
    if(fill){P(cx+2,cy+19-fill,36,fill,'#5a4026');for(let i=0;i<Math.min(n,40);i++)P(cx+3+((i*13)%33),cy+18-((i*7)%Math.max(1,fill)),2,1,['#8a6a3a','#6f9a3a','#c98a52','#4a301c'][i%4]);}
    for(let i=0;i<4;i++)P(cx+i*13,cy,2,20,'#8b5a2b');
    gardenRects.push({x:cx,y:cy,w:40,h:20,i:{id:'heap',heap:true}});
    if(G.more){const sx=x+w-30,sy=y+h-24;                                     // "+N" sign for the older ideas
      P(sx+9,sy+8,2,12,'#6b4320');P(sx,sy,20,9,'#c9975a');P(sx,sy,20,1,'#e3b878');
      P(sx+2,sy+4,3,1,'#3a2f28');P(sx+3,sy+3,1,3,'#3a2f28');digits(Math.min(99,G.more),sx+6,sy+2,'#3a2f28');
      gardenRects.push({x:sx,y:sy,w:20,h:20,i:{id:'more',more:G.more}});}
  }
  // The Screening room (#92): two tall 9:16 screens on the wall either side of the door, A on the left and B on the
  // right, showing the newest comparison (SCR.made[0]): its video plays, muted and looping, each screen drawing its
  // own half (with reduced motion, or until it loads, the still: its first frame). With none, the newest video's
  // poster on both. Three rows of red seats with an aisle face them, and the projector at the back throws a
  // flickering beam while a comparison renders. Screens and the projector are hit-tested from screenRects.
  let screenRects=[],screenVid=null;
  const SCR_LETTER={A:'010101111101101',B:'110101110101110'};
  function screenVideo(m){                          // the newest comparison's mp4, playing muted, or null
    if(REDUCED||!m||!m.url) return null;
    if(!screenVid||screenVid.dataset.src!==m.url){
      if(screenVid){screenVid.pause();screenVid.removeAttribute('src');screenVid.load();}
      const v=document.createElement('video');v.muted=true;v.loop=true;v.playsInline=true;v.preload='auto';
      v.dataset.src=m.url;v.src=m.url;screenVid=v;
    }
    if(paused||VIEW!==OF){if(!screenVid.paused)screenVid.pause();}
    else if(screenVid.paused) screenVid.play().catch(()=>{});
    return screenVid.readyState>=2&&screenVid.videoWidth?screenVid:null;
  }
  function screenStop(){if(screenVid){screenVid.pause();screenVid.removeAttribute('src');screenVid.load();screenVid=null;}}
  function screeningRoom(r){
    const {x,y,w,h}=r,C=SCR,m=C&&C.made[0],sw=36,sh=64,sy=y+12,run=!!(C&&C.running);
    screenRects=[];
    const sides=[{k:'A',sx:x+22,col:'#7fb4ff'},{k:'B',sx:x+w-22-sw,col:'#ffb36b'}];
    // the picture for both screens: the playing video, else the still, else a poster; each screen takes its half
    const vid=screenVideo(m),im=vid||(m&&thumbImg(m.still_url))||(!m&&C&&C.poster&&thumbImg(C.poster.url))||null;
    sides.forEach((s,i)=>{
      P(s.sx-3,sy-2,sw+6,sh+5,'#1c1418');P(s.sx-2,sy-1,sw+4,sh+3,'#3a2a30');           // the frame
      P(s.sx,sy,sw,sh,'#0c0a0e');
      if(im){
        const iw=vid?vid.videoWidth:im.naturalWidth,ih=vid?vid.videoHeight:im.naturalHeight;
        g.save();g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';
        if(m){const half=Math.floor((iw-6)/2);g.drawImage(im,i?iw-half:0,0,half,ih,s.sx,sy,sw,sh);}   // A's half, B's half
        else g.drawImage(im,0,0,iw,ih,s.sx,sy,sw,sh);
        g.restore();
        if(!m) P(s.sx,sy,sw,sh,'rgba(12,10,14,.35)');                                    // only a poster: dimmed
      }else for(let k=0;k<26;k++)P(s.sx+2+((k*13+(REDUCED?0:Math.floor(T*7)))%(sw-4)),sy+3+((k*29)%(sh-6)),1,1,'#2a2630');
      P(s.sx,sy,sw,1,'rgba(255,255,255,.08)');
      const lx=s.sx+sw/2-4,ly=sy+sh+5;                                                   // the A / B plate under it
      P(lx-2,ly-1,11,7,'#2b2226');P(lx-1,ly,9,5,m?s.col:'#59616e');
      const L=SCR_LETTER[s.k];for(let k=0;k<15;k++)if(L[k]==='1')P(lx+2+k%3,ly+Math.floor(k/3),1,1,'#1c1418');
      screenRects.push({x:s.sx-3,y:sy-2,w:sw+6,h:sh+14,key:'scr'+s.k,side:s.k,m});
    });
    for(let k=0;k<3;k++)P(r.dx-10,sy+6+k*18,1,8,'#3a2a30');                            // curtain folds by the door
    // three rows of seats either side of the aisle, facing the screens
    for(let row=0;row<3;row++){const ry=y+104+row*24;
      P(x+12,ry+9,w-24,2,'rgba(0,0,0,.18)');                                             // the step under the row
      for(const [a,b] of [[x+14,r.dx-12],[r.dx+12,x+w-14]])
        for(let sx=a;sx+8<=b;sx+=10){P(sx,ry,8,3,'#7a1f2e');P(sx,ry+3,8,5,'#b0303f');P(sx+1,ry+3,6,1,'#c9485a');P(sx,ry+8,1,2,'#3a2a30');P(sx+7,ry+8,1,2,'#3a2a30');}}
    // the projector on its stand at the back, its lamp lit and the beam on while a comparison renders
    const px=r.dx-7,py=y+h-30;
    P(px-3,py+8,20,10,'#3a2f28');P(px-2,py+9,18,2,'#5c4632');P(px,py+18,2,4,'#2b2226');P(px+12,py+18,2,4,'#2b2226');
    P(px,py,14,9,'#2b2f36');P(px+1,py+1,12,2,'#4b5563');P(px+2,py-4,5,5,'#59616e');P(px+8,py-4,5,5,'#59616e');   // two reels
    P(px+4,py-2,1,1,'#2b2f36');P(px+10,py-2,1,1,'#2b2f36');
    P(px+5,py-1,4,2,run?'#fff2c0':'#4b5563');                                           // the lens
    if(run){
      const fl=REDUCED?.1:.08+.04*Math.abs(Math.sin(T*23)+Math.sin(T*7.3));
      g.save();g.fillStyle=`rgba(255,242,192,${fl.toFixed(3)})`;
      sides.forEach(s=>{g.beginPath();g.moveTo(px+7,py-1);g.lineTo(s.sx,sy+sh);g.lineTo(s.sx+sw,sy+sh);g.closePath();g.fill();});
      g.restore();
      if(!REDUCED){const a=T*6;P(px+4+Math.round(Math.cos(a)*1.5),py-2+Math.round(Math.sin(a)*1.5),1,1,'#c9c4b8');
        P(px+10+Math.round(Math.cos(a+1)*1.5),py-2+Math.round(Math.sin(a+1)*1.5),1,1,'#c9c4b8');}   // the reels turn
    }
    screenRects.push({x:px-3,y:py-5,w:20,h:27,key:'proj',proj:true});
    // a popcorn stand in the corner by the door
    const cx=x+w-20,cy=y+h-26;P(cx,cy,12,14,'#e8604c');P(cx,cy+4,12,2,'#f7f1e3');P(cx+1,cy-3,10,3,'#fff2c0');
    for(let k=0;k<4;k++)P(cx+2+k*2,cy-4-(k%2),2,2,'#ffe9a8');
  }
  // The Ideas room's top wall, around the whiteboard, has three boards that all use real data.
  // On the left, "made it" photos of the latest uploads, with their real thumbnails.
  // On the right, the newest pitch pinned up (the counts live in the Idea garden now), and a wall calendar.
  const thumbCache=new Map();
  function thumbImg(src){
    if(!src) return null;
    let im=thumbCache.get(src);
    if(!im){im=new Image();im.src=src;thumbCache.set(src,im);}
    return im.complete&&im.naturalWidth?im:null;
  }
  const PITCH_PIN={next:'#ffcf5a',new:'#7fd0ff',maybe:'#d8a7ff',used:'#8bc34a',dropped:'#8a8270'};
  let pitchRect=null;
  const newestPitch=()=>allIdeas().reduce((a,i)=>!a||i.id>a.id?i:a,null);
  const pitchFresh=i=>{const d=Date.parse(i.created||'');return !isNaN(d)&&Date.now()-d<3*864e5;};
  function ideaWalls(r){
    const {x,y}=r;
    // pinned photos of the 3 latest uploads; a plain coloured photo until (or unless) the thumbnail loads
    const ups=(DATA.videos||[]).filter(v=>v.uploaded).sort((a,b)=>(b.changed||0)-(a.changed||0)).slice(0,3);
    ups.forEach((v,i)=>{
      const px=x+7+i*12,py=y+20+(i%2),h=hashStr(v.name);
      P(px+1,py+1,9,11,'rgba(0,0,0,.25)');P(px,py,9,11,'#fbf8f0');
      const im=thumbImg(v.thumb);
      if(im){g.save();g.imageSmoothingEnabled=true;g.imageSmoothingQuality='high';g.drawImage(im,px+1,py+1,7,8);g.restore();}
      else{P(px+1,py+1,7,5,CLIP_SHIRTS[h%CLIP_SHIRTS.length]);P(px+1,py+6,7,3,'#8bc34a');}
      P(px+4,py-1,2,2,'#e8604c');
    });
    // the newest pitch: the idea saved last, on a little corkboard, its pin in its status colour, a star while it's
    // under 3 days old; hover or click it like the sticky notes (pitchRect)
    const sx=r.dx+27,sy=y+13,np=newestPitch();
    P(sx,sy,22,16,'#5c4632');P(sx+1,sy+1,20,14,'#c9975a');
    pitchRect=null;
    if(np){
      const hh=hashStr(np.title||''),w1=6+hh%7,w2=4+(hh>>3)%9;
      P(sx+4,sy+4,15,10,'rgba(0,0,0,.2)');P(sx+3,sy+3,15,10,'#fbf8f0');
      P(sx+5,sy+6,w1,1,'#3f8efc');P(sx+5,sy+8,Math.min(11,w2),1,'#9aa3ad');P(sx+5,sy+10,Math.min(11,w1+2),1,'#9aa3ad');
      P(sx+10,sy+2,2,2,PITCH_PIN[np.status]||'#e8604c');
      if(pitchFresh(np)){P(sx+17,sy+1,3,1,'#ffd23f');P(sx+18,sy,1,3,'#ffd23f');}
      pitchRect={x:sx,y:sy,w:22,h:16,i:np};
    }
    // this month's calendar with today ringed in red
    const d=new Date(),first=new Date(d.getFullYear(),d.getMonth(),1).getDay(),days=new Date(d.getFullYear(),d.getMonth()+1,0).getDate();
    const kx=r.x+r.w-17,ky=y+13;
    P(kx,ky,15,16,'#fbf8f0');P(kx,ky,15,3,'#e8604c');P(kx+3,ky-1,1,2,'#3a2f28');P(kx+11,ky-1,1,2,'#3a2f28');
    for(let day=1;day<=days;day++){
      const cell=first+day-1,cx=kx+1+(cell%7)*2,cy=ky+4+Math.floor(cell/7)*2;
      P(cx,cy,1,1,day===d.getDate()?'#e8604c':day<d.getDate()?'#c9c4b8':'#59616e');
    }
  }
  // The Machine room (WALLS.machine, GET /api/machine once a minute). On the wall left of the door, the disk gauge:
  // the whole drive, used from the left (the video folders orange, pre-production pink, bounce/out blue, the rest
  // grey) and free in the dark part; its frame and light go amber under 40 GB free and blink red under 15 GB. Along
  // the bottom wall, one machine per setup_check.py line: a blue screen and a green light when it's there, amber for
  // an optional one that's missing, and a cracked screen, a red light and smoke for a missing one. The two server
  // racks on the right are in studio_look.js (they blink faster while Blender renders).
  function machineRoom(r){
    const {x,y,h}=r,d=machDisk(),blink=REDUCED||Math.floor(T*2)%2===0;
    const gx=x+7,gy=y+10,gw=48,gh=11;
    const frame=!d?'#2b2f36':d.level==='low'?(blink?'#ff6b5e':'#7a2e25'):d.level==='tight'?'#ffc247':'#3d5a73';
    P(gx-2,gy-2,gw+4,gh+4,frame);P(gx-1,gy-1,gw+2,gh+2,'#15191f');P(gx,gy,gw,gh,'#1d252e');
    if(d&&d.total){
      const px=b=>Math.max(0,Math.round(gw*b/d.total)),used=Math.min(gw,px(d.used)),s=WALLS.machine.sizes||{};
      P(gx,gy+1,used,gh-2,'#6b7480');
      let cx=gx;
      [[s.clips,'#f08a24'],[s.project,'#d65aa0'],[s.out,'#3f8efc']].forEach(([b,c])=>{     // at least a sliver if it's there
        const n=Math.min(b>0?Math.max(1,px(b)):0,gx+used-cx);
        if(n>0){P(cx,gy+1,n,gh-2,c);P(cx,gy+1,n,1,light(c,.3));cx+=n;}});
      if(used<gw&&d.level!=='ok') P(gx+used,gy+1,gw-used,gh-2,d.level==='low'&&blink?'#3a1a18':'#2a2414');
    }
    for(let i=1;i<6;i++)P(gx+Math.round(i*gw/6),gy+gh,1,1,'#4b5563');                         // tick marks
    P(gx+gw-3,gy-5,3,3,!d?'#2b2f36':d.level==='ok'?'#6ee36e':d.level==='tight'?'#ffc247':(blink?'#ff6b5e':'#4a2420'));
    // an air conditioner on the wall right of the door: its fan turns faster while it renders
    const ax=r.dx+12,ay=y+10,fast=Object.values(RENDER).some(p=>p&&!p.stalled);
    P(ax,ay,26,11,'#d6dbe0');P(ax,ay,26,1,'#f0f3f6');P(ax,ay+10,26,1,'#8b95a5');
    for(let i=0;i<4;i++)P(ax+2,ay+3+i*2,14,1,'#9aa3ad');
    const fa=REDUCED?0:Math.floor(T*(fast?10:2))%2;P(ax+18,ay+2,6,7,'#59616e');
    P(ax+20+(fa?0:1),ay+3,1,5,'#c9c4b8');P(ax+19,ay+5,4,1,'#c9c4b8');
    // the machines: one per setup line (grey ones until the first setup check is in)
    const items=machSetup(),list=items&&items.length?items:Array.from({length:5},()=>null);
    list.slice(0,7).forEach((it,i)=>{
      const mx=x+6+i*15,my=y+h-27,lvl=it?it.level:'';
      LOOK.shadow(mx,my+16,12);
      P(mx,my,12,16,lvl==='missing'?'#59616e':'#6b7480');P(mx,my,12,1,'#a3acb7');P(mx,my+15,12,1,'#3a414d');
      P(mx+2,my+3,8,5,'#1d2430');
      if(lvl==='ok'){P(mx+3,my+4,6,3,Math.floor(T*3+i)%7?'#7fd0ff':'#c4ecff');P(mx+3,my+4,6,1,'#bfe6ff');}
      else if(lvl==='optional') P(mx+3,my+4,6,3,'#4b5563');
      else if(lvl==='missing'){P(mx+3,my+4,6,3,'#2a1515');P(mx+4,my+4,1,1,'#c9c4b8');P(mx+5,my+5,1,1,'#c9c4b8');P(mx+6,my+6,1,1,'#c9c4b8');P(mx+7,my+5,1,1,'#c9c4b8');}
      for(let k=0;k<3;k++)P(mx+2,my+10+k*2,6,1,'#3a414d');
      P(mx+9,my+10,2,2,lvl==='ok'?'#6ee36e':lvl==='optional'?'#ffc247':lvl==='missing'?(blink?'#ff6b5e':'#4a2420'):'#3a414d');
      if(lvl==='missing'&&!REDUCED)for(let k=0;k<3;k++){const t=(T*.9+k/3+i*.17)%1;   // smoke
        P(mx+4+Math.round(Math.sin(t*6+k)*2),my-2-Math.round(t*12),2,2,`rgba(90,95,105,${(.7*(1-t)).toFixed(2)})`);}
    });
  }
  // The Storage vault (#90), next to the Machine room: two shelving units either side of the aisle from the door,
  // three shelves each, one cardboard box per video (vaultBoxes()), as big as the video is on disk. The biggest go
  // on the bottom shelves first, then up; what doesn't fit is counted on a "+N" crate on the floor. A box glows
  // when cleanup would free VAULT_GLOW or more from it (a gentle pulse, steady with reduced motion), is taped shut
  // while its video renders, and has its flaps open while the video isn't finished (no out.mp4 yet). The sign right
  // of the door: the GB on disk in white over the GB cleanup would free in amber. Hit-tested from vaultRects.
  let vaultRects=[];
  function vaultWhy(v){
    if(vaultTaped(v)) return 'rendering: taped shut until it finishes';
    if(!v.finished) return v.leftovers?'not finished yet (no out.mp4), so nothing is cleaned up':'not rendered yet';
    return v.leftovers?`cleanup frees ${gbText(v.leftovers)}`:'cleaned up: nothing left to free';
  }
  function vaultRoom(r){
    const {x,y,w,h}=r,B=vaultBoxes()||[];
    vaultRects=[];
    const units=[[x+8,r.dx-14],[r.dx+14,x+w-8]],planks=[y+48,y+72,y+96];
    // the shelving: uprights at both ends of each unit and three planks
    units.forEach(([a,b])=>{
      P(a-2,y+26,2,72,'#5c4a32');P(b,y+26,2,72,'#5c4a32');
      planks.forEach(py=>{P(a-2,py,b-a+4,2,'#8a6a42');P(a-2,py+2,b-a+4,1,'#4a3a26');});
    });
    // the boxes, biggest first, bottom shelves first (left unit, then right), then up
    const max=B.reduce((m,v)=>Math.max(m,v.size),1),order=[...B].sort((p,q)=>q.size-p.size);
    const slots=[[0,2],[1,2],[0,1],[1,1],[0,0],[1,0]].map(([u,s])=>({a:units[u][0],b:units[u][1],py:planks[s],cx:units[u][0]}));
    let more=0;const pulse=REDUCED?.5:.35+.25*Math.sin(T*3);
    order.forEach(v=>{
      const s=Math.sqrt(Math.max(0,v.size)/max),bw=Math.round(6+10*s),bh=Math.round(5+10*s);
      const slot=slots.find(sl=>sl.cx+bw<=sl.b);
      if(!slot){more++;return;}
      const bx=slot.cx,by=slot.py-bh;slot.cx+=bw+2;
      const glow=vaultCan(v)&&v.leftovers>=VAULT_GLOW,taped=vaultTaped(v),c=CLIP_SHIRTS[hashStr(v.name)%CLIP_SHIRTS.length];
      if(glow){g.fillStyle=`rgba(255,200,70,${pulse.toFixed(3)})`;g.fillRect(bx-2,by-2,bw+4,bh+3);}
      P(bx,by,bw,bh,'#b8864b');P(bx,by,bw,1,'#d6a866');P(bx+bw-1,by+1,1,bh-1,'#94683a');      // cardboard, lit from the top left
      P(bx+1,by+bh-3,Math.max(2,bw-4),2,c);                                                 // the video's colour on its label
      if(!v.finished){P(bx-1,by-2,3,1,'#d6a866');P(bx+bw-2,by-2,3,1,'#d6a866');}            // flaps open: not finished
      if(taped){P(bx,by+Math.floor(bh/2)-1,bw,2,'#e9dca6');P(bx+Math.floor(bw/2)-1,by,2,bh,'#e9dca6');P(bx+Math.floor(bw/2)-1,by+Math.floor(bh/2)-1,2,2,'#c0392b');}
      vaultRects.push({x:bx-1,y:by-2,w:bw+2,h:bh+2,key:'vb'+v.name+':'+v.leftovers+(taped?'t':'')+(v.finished?'f':''),v});
    });
    // what didn't fit: a crate on the floor by the right unit with "+N"
    if(more){const cx=x+w-28,cy=y+h-14;P(cx,cy,20,10,'#8a6a42');P(cx,cy,20,1,'#a88352');P(cx+1,cy+4,18,1,'#5c4a32');
      P(cx+2,cy+2,3,1,'#f3ede0');P(cx+3,cy+1,1,3,'#f3ede0');digits(Math.min(99,more),cx+7,cy+2,'#f3ede0');
      vaultRects.push({x:cx,y:cy,w:20,h:10,key:'vmore'+more,more});}
    // the sign right of the door: GB on disk over GB cleanup would free
    const sx=r.dx+12,sy=y+9,tot=Math.round(vaultTotal()/1e9),fr=Math.round(vaultFree()/1e9);
    P(sx,sy,30,15,'#2b2622');P(sx+1,sy+1,28,13,'#3a332c');
    if(B.length){digits(Math.min(999,tot),sx+3,sy+2,'#f3ede0');digits(Math.min(999,fr),sx+3,sy+8,fr?'#ffc247':'#6b7480');}
    P(sx+23,sy+3,4,4,'#b8864b');P(sx+23,sy+3,4,1,'#d6a866');                                // a little box on the sign
    vaultRects.push({x:sx,y:sy,w:30,h:15,key:'vsign'+tot+'/'+fr,sign:true});
    // a hand truck left of the door, for moving boxes
    const hx=r.dx-26,hy=y+12;P(hx,hy,2,13,'#59616e');P(hx,hy+12,7,2,'#59616e');P(hx-1,hy+13,3,3,'#2b2f36');P(hx+2,hy+3,5,8,'#b8864b');P(hx+2,hy+3,5,1,'#d6a866');
  }
  function vaultTip(s){
    if(s.sign){const b=vaultBoxes();return b?`<b>The vault's sign</b><span>${esc(gbText(vaultTotal()))} on disk in ${b.length} video${b.length===1?'':'s'} (white)</span><span>Cleanup would free ${esc(gbText(vaultFree()))} (amber)</span><span class="hint">Click for the biggest boxes</span>`
      :`<b>The vault's sign</b><span>Counting the boxes...</span>`;}
    if(s.more) return `<b>${s.more} more box${s.more===1?'':'es'}</b><span>The smallest videos, in a crate: the shelves are full</span><span class="hint">Click for the room's list</span>`;
    const v=s.v;
    return `<b>${esc(v.name)}</b><span>${esc(gbText(v.size))} on disk</span><span>${esc(vaultWhy(v))}</span><span class="hint">${vaultCan(v)?'Click to clean it up (it asks first)':'Click to open the video'}</span>`;
  }
  function vaultGo(s){
    if(s.v&&vaultCan(s.v)){vaultClean(s.v);return;}
    if(s.v){openActions(s.v.name,'');return;}
    closeActions();sel=null;selRoom=RM.vault;lastWho='';showRoom(RM.vault);zoomTo(RM.vault);if(paused)draw();
  }
  // the same clean-up as History's button: ask first, never without it, then POST /api/cleanup/<name>
  async function vaultClean(v,btn){
    if(!vaultCan(v)) return;
    const vd=(DATA.videos||[]).find(x=>x.name===v.name);
    if(!confirm(`Delete the render leftovers of "${v.name}" (${gbText(v.leftovers)})?\n\nKept: out.mp4, script, plan, voice, timings, storyboard sheets, notes.`
      +(vd&&vd.uploaded?'':"\n\nThis video isn't marked uploaded yet.")+"\n\nThis can't be undone (a new render makes them again).")) return;
    if(btn){btn.disabled=true;btn.textContent='Cleaning...';}
    let res=null;
    try{res=await (await fetch('/api/cleanup/'+encodeURIComponent(v.name),{method:'POST',headers:{'X-Dashboard':'1'}})).json();}
    catch(e){res={error:String(e)};}
    if(res.error){alert(res.error);if(btn){btn.disabled=false;btn.textContent='Clean up';}return;}
    v.size=Math.max(0,v.size-(res.freed||0));v.leftovers=0;
    said('Vault keeper',`Cleaned up ${v.name}: freed ${gbText(res.freed||0)}.`);
    wallsAt=0;loadWalls();                            // the disk gauge next door, and the vault's numbers
    if(selRoom&&selRoom.id==='vault') showRoom(selRoom);
    if(paused) draw();
  }
  // The Planning office (#91), upstairs: a corkboard with three month sheets (this month and the next two, Sunday
  // first like the Ideas room's calendar), past days greyed and today ringed in red. A day with something on it gets
  // a pin: blue for an upload scheduled in the ledger, yellow for an idea saved for that date (red once it's due: time
  // to start it), green for this week's challenge on today; a planned break shades its whole week sandy. Under the
  // board, the planning table with a flip calendar counting the days to the next pin. Hit-tested from planRects.
  let planRects=[];
  const PLAN_PIN={upload:'#3f8efc',idea:'#ffcf5a',due:'#e8604c',break:'#d9a441',challenge:'#6fbf5f'};
  const PLAN_RANK={due:0,upload:1,idea:2,challenge:3,break:4};
  const planPin=i=>i.kind==='idea'&&i.due?'due':i.kind;
  const planKey=i=>`${i.kind}:${i.name||i.id||i.week||'now'}:${i.date}`;
  const planHref=i=>i.kind==='upload'?'#'+encodeURIComponent(i.name):i.kind==='idea'?'#@ideas/all':'#';
  const planSort=a=>[...a].sort((p,q)=>PLAN_RANK[planPin(p)]-PLAN_RANK[planPin(q)]);
  function planGo(i){
    if(i.kind==='upload'){openActions(i.name,'');return;}
    if(i.kind==='idea'){if(typeof i.id==='number')S.ideaJump=i.id;location.hash='#@ideas/all';return;}
    location.hash='#';                                 // a break or the challenge: Home's This week card
  }
  const PLAN_SHEET=['#e8604c','#3f8efc','#6fbf5f'];    // the month sheets' header colours
  function calRoom(r){
    const {x,y,w,h}=r;planRects=[];
    const today=PLAN?pdate(PLAN.today):new Date(),t0=ymd(today),start=PLAN?pdate(PLAN.start):new Date(today.getFullYear(),today.getMonth(),1);
    const byDay=planDays();
    // the corkboard
    const bx=x+10,by=y+26,bw=w-20,bh=56;
    P(bx-2,by-2,bw+4,bh+4,'#5c4632');P(bx,by,bw,bh,'#c9975a');
    for(let k=0;k<40;k++)P(bx+2+((k*37)%(bw-4)),by+2+((k*17)%(bh-4)),1,1,'#b9874d');      // cork grain
    for(let mi=0;mi<3;mi++){
      const md=new Date(start.getFullYear(),start.getMonth()+mi,1),first=md.getDay(),days=new Date(md.getFullYear(),md.getMonth()+1,0).getDate();
      const sx=bx+6+mi*53,sy=by+4;
      P(sx+1,sy+1,43,47,'rgba(0,0,0,.2)');P(sx,sy,43,47,'#fbf8f0');
      P(sx,sy,43,7,PLAN_SHEET[mi]);digits(md.getMonth()+1,sx+2,sy+1,'#fbf8f0');
      P(sx+20,sy-1,2,2,'#3a2f28');                                                        // its pin
      for(let d=1;d<=days;d++){
        const cell=first+d-1,cx=sx+1+(cell%7)*6,cy=sy+9+Math.floor(cell/7)*6,key=ymd(new Date(md.getFullYear(),md.getMonth(),d));
        const its=byDay[key]||[],past=key<t0,brk=its.some(i=>i.kind==='break');
        P(cx,cy,5,5,brk?'#f2d58a':past?'#ddd5c4':cell%7===0||cell%7===6?'#ece4d4':'#f3ede0');
        const pins=planSort(its.filter(i=>i.kind!=='break'));
        if(pins.length){const c=PLAN_PIN[planPin(pins[0])];P(cx+2,cy+4,3,1,'rgba(0,0,0,.25)');P(cx+1,cy+1,3,3,c);P(cx+1,cy+1,1,1,light(c,.5));
          if(pins.length>1)P(cx+4,cy,1,1,'#3a2f28');}                                    // a dot: more than one
        else if(brk){P(cx+2,cy+1,1,3,'#8b5a2b');P(cx+1,cy+1,3,1,'#e8604c');}              // a beach umbrella
        if(key===t0){P(cx-1,cy-1,7,1,'#c0392b');P(cx-1,cy+5,7,1,'#c0392b');P(cx-1,cy,1,5,'#c0392b');P(cx+5,cy,1,5,'#c0392b');}
        if(its.length) planRects.push({x:cx-1,y:cy-1,w:7,h:7,key:'pd'+key+its.map(planKey).join(),date:key,items:planSort(its)});
      }
    }
    // the planning table, six chairs and the flip calendar: days to the next pin
    const tx=x+42,ty=y+112,tw=w-84;
    for(let k=0;k<3;k++){const cx=tx+10+k*Math.floor((tw-28)/2);P(cx,ty-7,8,5,'#59616e');P(cx,ty+21,8,5,'#59616e');}
    LOOK.shadow(tx,ty+19,tw);P(tx,ty,tw,18,'#8a6a42');P(tx,ty,tw,2,'#a88352');P(tx,ty+17,tw,1,'#5c4632');
    const nx=planNext(),n=nx?Math.max(0,Math.round((pdate(nx.date)-pdate(t0))/864e5)):null;
    const fx=r.dx-9,fy=ty+3;
    P(fx,fy,18,13,'#fbf8f0');P(fx,fy,18,3,nx?PLAN_PIN[planPin(nx)]:'#9aa3ad');P(fx+4,fy-1,1,2,'#3a2f28');P(fx+13,fy-1,1,2,'#3a2f28');
    if(n!=null){const s=String(Math.min(99,n));digits(s,fx+9-s.length*2,fy+5,'#3a2f28');}else P(fx+6,fy+7,6,1,'#9aa3ad');
    planRects.push({x:fx-1,y:fy-2,w:20,h:16,key:'pflip'+(nx?planKey(nx):'')+n,flip:true,next:nx,days:n});
    // papers on the table, and a filing cabinet in the corner
    P(tx+6,ty+5,9,7,'#f3ede0');P(tx+7,ty+7,6,1,'#9aa3ad');P(tx+tw-16,ty+6,10,7,'#fbf8f0');P(tx+tw-15,ty+8,7,1,'#3f8efc');
    const kx=x+w-24,ky=y+h-36;LOOK.shadow(kx,ky+28,16);P(kx,ky,16,28,'#6b7480');P(kx,ky,16,1,'#a3acb7');
    for(let k=0;k<3;k++){P(kx+1,ky+2+k*9,14,8,'#7c8592');P(kx+6,ky+5+k*9,4,1,'#c9c4b8');}
  }
  function planTip(s){
    if(s.flip){
      if(!s.next) return `<b>The flip calendar</b><span>Nothing coming up in the next three months</span><span class="hint">Click for the Planning office</span>`;
      return `<b>${s.days===0?'Today':s.days===1?'Tomorrow':`In ${s.days} days`}</b><span>${esc(planText(s.next))}</span><span class="hint">Click to open it</span>`;
    }
    return `<b>${esc(dayWords(s.date))}</b>${s.items.map(i=>`<span>${esc(planText(i))}</span>`).join('')}<span class="hint">Click to open ${s.items.length>1?'the first':'it'}</span>`;
  }
  function planGoRect(s){
    const i=s.flip?s.next:s.items[0];
    if(i){planGo(i);return;}
    closeActions();sel=null;selRoom=RM.cal;lastWho='';showRoom(RM.cal);zoomTo(RM.cal);if(paused)draw();
  }
  // The weekly streak as a calendar on the Control room wall (progress.py week_marks, /api/progress-summary): the
  // last 12 weeks, oldest top left, two rows of 6. Green: a video went out; a beach umbrella: a planned break;
  // yellow: the month's free week kept the streak; red: the week that ended it; this week circled in red.
  function streakCalendar(r){
    const wk=WALLS.streak&&WALLS.streak.weeks; if(!wk||!wk.length) return;
    const kx=r.x+42,ky=r.y+10,cols=6;
    P(kx,ky,32,15,'#fbf8f0');P(kx,ky,32,3,'#e8604c');P(kx+4,ky-1,1,2,'#3a2f28');P(kx+27,ky-1,1,2,'#3a2f28');
    P(kx,ky+14,32,1,'#c9c4b8');
    wk.slice(-12).forEach((w,i)=>{
      const cx=kx+2+(i%cols)*5,cy=ky+4+Math.floor(i/cols)*5;
      if(w.mark==='out'){P(cx,cy,4,4,'#6fbf5f');P(cx+1,cy+2,1,1,'#f3fbe9');P(cx+2,cy+1,1,1,'#f3fbe9');}
      else if(w.mark==='break'){P(cx,cy,4,1,'#e8604c');P(cx+1,cy+1,2,1,'#ffcf5a');P(cx+2,cy+2,1,2,'#8b5a2b');}
      else if(w.mark==='free') P(cx,cy,4,4,'#ffe27a');
      else if(w.mark==='missed'){P(cx,cy,4,4,'#f0b8b0');P(cx,cy,1,1,'#c0392b');P(cx+1,cy+1,2,2,'#c0392b');P(cx+3,cy+3,1,1,'#c0392b');}
      else if(w.mark==='open') P(cx,cy,4,4,'#f3ede0');
      else P(cx,cy,4,4,'#ebe5d8');
      if(w.now){P(cx-1,cy-1,6,1,'#c0392b');P(cx-1,cy+4,6,1,'#c0392b');P(cx-1,cy,1,4,'#c0392b');P(cx+4,cy,1,4,'#c0392b');}
    });
  }
  // The Render floor runs off the real render (RENDER). The renderer on the left eats plan pages, blank frames
  // ride the belt through the Frame checker's arch and come out as pictures, and the bin fills with the real
  // progress. The board on the wall shows the % and the beats. When a render stalls, the belt stops, the
  // lights go red and the machine smokes. While the clips are joined, a film reel spins on the bin.
  // The belt runs along the bottom wall because it has no door, so it can go all the way across.
  const BELT_ROOM_GAP=24;   // findClipSpot keeps video characters this far above the bottom wall, off the belt
  function renderFloor(r){
    const {x,y,w,h}=r;
    const list=Object.values(RENDER).filter(Boolean);
    const cur=list.find(p=>!p.stalled)||list[0]||null;
    const active=!!cur,stalled=!!(cur&&cur.stalled),moving=active&&!stalled;
    const joining=moving&&!!(cur.phase&&/join/i.test(cur.phase)),pct=active?renderPct(cur):0;
    const blink=REDUCED||Math.floor(T*2)%2===0,anim=moving&&!REDUCED;

    // film cans on a wall shelf, left of the door
    P(x+28,y+19,34,2,'#7a5a3a');P(x+28,y+21,34,1,'#5a3f26');
    for(let i=0;i<4;i++){const cx=x+30+i*8;P(cx,y+13,6,6,'#8b95a5');P(cx+1,y+14,4,4,'#59616e');P(cx+2,y+15,2,2,'#c9c4b8');}

    // the progress board
    const bx=r.dx+10,bw=x+w-19-bx,by=y+8,barW=bw-6;
    P(bx-1,by-1,bw+2,18,'#3a2f28');P(bx,by,bw,16,'#2b2f36');P(bx+1,by+1,bw-2,14,active?'#101820':'#1a1f27');
    // the text sits on top and the bar underneath, so the text can grow when the office is shown small
    P(bx+3,by+12,barW,2,'#24303c');
    if(active) P(bx+3,by+12,Math.max(1,Math.round(barW*pct/100)),2,stalled?(blink?'#ff6b5e':'#7a2e25'):'#6ee36e');
    const fs=Math.min(10,Math.max(5.5,10*TS));  // about 10 screen pixels tall, whatever size the office is shown at
    g.save();g.setTransform(1,0,0,1,0,0);g.font=FONT(fs);g.textBaseline='middle';
    const done=cur&&cur.beats?`${cur.beats_done||0}/${cur.beats}`:'';
    const tries=!active?['idle']:stalled?['STALLED']:joining?['joining clips','joining']:done?[`${pct}%  ${done} beats`,`${pct}%  ${done}`,`${pct}%`]:[`${pct}%`];
    const txt=tries.find(s=>g.measureText(s).width<=barW*KS())||tries[tries.length-1];
    g.fillStyle=!active?'#4a5563':stalled?'#ff6b5e':'#9df59d';
    g.fillText(txt,KX(bx+3),KY(by+6.5),barW*KS());
    g.restore();

    // the belt
    const fy=y+h-12,b0=x+22,b1=x+w-22,bl=b1-b0,off=anim?T*12:0;
    for(let lx=b0+6;lx<b1-4;lx+=24)P(lx,fy+6,2,3,'#59616e');
    P(b0,fy,bl,6,'#242932');P(b0,fy+5,bl,2,'#151920');
    for(let i=off%8;i<bl-2;i+=8)P(b0+i,fy+1,2,4,'#49525f');
    P(b0-1,fy,2,6,'#8b95a5');P(b1-1,fy,2,6,'#8b95a5');

    // frames on the belt: blank before the checker's arch, a little picture after it
    const ax=r.dx,SP=16,n=Math.ceil((bl+8)/SP),wrap=n*SP;
    for(let i=0;i<n;i++){
      const fx=Math.round(b0-7+((i*SP+off)%wrap));
      if(fx<b0+1||fx+7>b1-1) continue;
      P(fx,fy-5,7,5,'#23262d');
      if(!active){P(fx+1,fy-4,5,3,'#3c4656');continue;}
      if(fx+3<ax){P(fx+1,fy-4,5,3,'#9aa3ad');P(fx+2,fy-3,3,1,'#b8c0c8');continue;}
      P(fx+1,fy-4,5,2,stalled?'#ff9a8e':'#7fd0ff');P(fx+1,fy-2,5,1,stalled?'#7a2e25':'#8bc34a');
      P(fx+2+(i%3),fy-4,1,1,stalled?'#ffd0c8':'#ffcf5a');
    }

    // the Frame checker's arch, with a scan line while it runs
    P(ax-6,fy-11,2,12,'#8b95a5');P(ax+4,fy-11,2,12,'#8b95a5');P(ax-6,fy-12,12,2,'#59616e');
    P(ax-1,fy-14,2,2,!active?'#4a4f58':stalled?(blink?'#ff6b5e':'#7a2e25'):'#6ee36e');
    if(moving) P(ax-4,fy-10+(REDUCED?4:Math.floor(T*10)%9),8,1,'rgba(110,227,110,.6)');

    // the renderer: hopper, screen, lights, vents and the slot the frames come out of
    const mx=x+4,my=fy-16;
    P(mx+4,my-4,10,2,'#8b95a5');P(mx+6,my-2,6,2,'#6b7480');P(mx+14,my-5,3,5,'#59616e');
    P(mx,my,18,23,'#4b5563');P(mx,my,18,2,'#6b7480');P(mx,my+21,18,2,'#2f3640');
    P(mx+2,my+4,10,6,'#1d2430');
    if(active) P(mx+3,my+5,8,4,stalled?(blink?'#ff6b5e':'#3a1a18'):(Math.floor(T*6)%5?'#7fd0ff':'#c4ecff'));
    if(anim) P(mx+3,my+5+Math.floor(T*8)%4,8,1,'#e8f7ff');
    P(mx+14,my+4,2,2,moving&&blink?'#6ee36e':'#2d4a2d');
    P(mx+14,my+7,2,2,moving?'#ffc247':'#4a3d20');
    P(mx+14,my+10,2,2,stalled&&blink?'#ff6b5e':'#4a2420');
    for(let i=0;i<3;i++)P(mx+3,my+13+i*2,12,1,'#363d47');
    P(mx+16,fy-6,2,7,'#151920');
    if(anim){                                    // a plan page dropping into the hopper
      const k=(T*.8)%1;
      if(k<.6){const py=my-12+Math.round(k/.6*8);P(mx+6,py,5,6,'#f7f3ea');P(mx+7,py+2,3,1,'#9aa3ad');P(mx+7,py+4,2,1,'#9aa3ad');}
    }
    if(active&&!REDUCED)for(let i=0;i<3;i++){    // steam while it works, dark smoke when it stalls
      const k=(T*.6+i/3)%1,s=k<.5?2:3;
      P(mx+15-Math.round(k*3),my-7-Math.round(k*12),s,s,stalled?`rgba(60,64,72,${(1-k).toFixed(2)})`:`rgba(235,238,242,${(.8*(1-k)).toFixed(2)})`);
    }

    // the bin fills with finished frames as the render gets further
    const kx=x+w-21,ky=fy-8,fill=Math.round(13*pct/100);
    P(kx,ky,17,15,'#6b4320');P(kx+1,ky+1,15,13,'#3a2a1a');
    for(let j=0;j<fill;j++)P(kx+1,ky+13-j,15,1,['#8bc34a','#7fd0ff','#23262d'][j%3]);
    P(kx,ky,17,1,'#a9743c');P(kx,ky+5,17,1,'#8b5a2b');P(kx,ky+10,17,1,'#8b5a2b');
    if(joining){                                 // a film reel spins while the clips become one video
      const cx=kx+8,cy=ky-6,a=REDUCED?0:T*4;
      P(cx-3,cy-4,7,9,'#8b95a5');P(cx-4,cy-3,9,7,'#8b95a5');P(cx-1,cy-1,3,3,'#23262d');
      for(let k=0;k<3;k++){const t=a+k*2.094;P(Math.round(cx+Math.cos(t)*2.6),Math.round(cy+Math.sin(t)*2.6),2,2,'#4b5563');}
      P(cx+4,cy+1,1,6,'#23262d');
    }
  }
  let T=0,sel=null,selRoom=null,tipHit=null,tipDesk=null,ideaRects=[],kbIdx=-1,kbHit=null;
  function hairDraw(x,hy,p,dir){
    const hair=p.hair,style=p.style||'short',back=dir==='up',profile=dir==='right';
    if(style==='short'){
      if(back)P(x,hy-1,10,8,hair);
      else if(profile){P(x-1,hy-1,9,2,hair);P(x-1,hy+1,2,4,hair);P(x+6,hy+1,1,1,hair);}
      else{P(x,hy-1,10,3,hair);P(x,hy+1,1,3,hair);P(x+9,hy+1,1,3,hair);}
    }else if(style==='bob'){
      if(back)P(x-1,hy-2,12,10,hair);
      else if(profile){P(x-1,hy-2,11,4,hair);P(x-1,hy+2,3,6,hair);P(x+9,hy+2,1,3,hair);}
      else{P(x-1,hy-2,12,4,hair);P(x,hy+2,1,6,hair);P(x+9,hy+2,1,6,hair);}
    }else if(style==='long'){
      if(back)P(x-1,hy-2,12,13,hair);
      else if(profile){P(x-1,hy-2,11,4,hair);P(x-2,hy+2,4,8,hair);P(x+9,hy+2,1,4,hair);}
      else{P(x-1,hy-2,12,4,hair);P(x-1,hy+2,2,8,hair);P(x+9,hy+2,2,8,hair);}
    }else if(style==='bun'){
      if(back){P(x,hy-1,10,8,hair);P(x+3,hy-5,4,4,hair);}
      else if(profile){P(x,hy-1,10,3,hair);P(x,hy+1,2,5,hair);P(x-2,hy-5,4,4,hair);}
      else{P(x,hy-1,10,3,hair);P(x,hy+1,1,3,hair);P(x+9,hy+1,1,3,hair);P(x+3,hy-5,4,4,hair);}
    }else if(style==='curly'){
      if(back)P(x-2,hy-2,14,8,hair);
      else if(profile){P(x-2,hy-2,11,3,hair);P(x-2,hy+1,3,4,hair);P(x+1,hy-4,2,2,hair);}
      else{P(x-1,hy-2,12,3,hair);P(x-2,hy+1,2,4,hair);P(x+10,hy+1,2,4,hair);P(x+1,hy-4,2,2,hair);P(x+7,hy-4,2,2,hair);}
    }else if(style==='ponytail'){
      if(back){P(x,hy-1,10,8,hair);P(x+1,hy+1,4,11,hair);}
      else if(profile){P(x,hy-1,10,3,hair);P(x,hy+1,2,4,hair);P(x-3,hy+1,3,7,hair);}
      else{P(x,hy-1,10,3,hair);P(x,hy+1,1,3,hair);P(x+9,hy+1,1,3,hair);P(x+10,hy+2,2,6,hair);}
    }else if(style==='cap'){
      const cap=p.cap||'#3a2f28';
      if(back){P(x-1,hy-2,12,5,cap);P(x+1,hy+3,8,1,dark(cap,.25));P(x,hy+4,10,4,hair);}
      else if(profile){P(x-1,hy-2,11,4,cap);P(x+7,hy+1,4,1,cap);P(x,hy+2,2,3,hair);}
      else{P(x-1,hy-2,12,4,cap);P(x-2,hy+2,13,1,dark(cap,.2));P(x,hy+3,1,2,hair);P(x+9,hy+3,1,2,hair);}
    }
  }
  function drawWorker(x,y,yy,p,frame,dir,sit){
    if(dir==='left'){
      g.save();g.translate(x*2,0);g.scale(-1,1);
      const r=drawWorker(x,y,yy,p,frame,'right',sit);
      g.restore();return r;
    }
    const skin=p.skin,hair=p.hair,shirt=p.shirt,pants='#2c3446',shoe='#191b22';
    const ink='#1d1a1a',mouth='#c9746a';
    const profile=dir==='right',back=dir==='up';
    const walking=frame>0,step=walking?(frame===1?1:-1):0;
    P(x-6,y-1,12,2,'rgba(0,0,0,.24)');
    if(sit){
      P(x-4,yy-8,9,2,'#2c3446');
    }else if(profile){
      if(walking){const l=step>0?1:-1;P(x-2-l,y-7,3,6,pants);P(x+1+l,y-7,3,6,pants);P(x-2-l,y-1,3,1,shoe);P(x+1+l,y-1,3,1,shoe);}
      else{P(x-3,yy-7,3,6,pants);P(x+1,yy-7,3,6,pants);P(x-3,yy-1,3,1,shoe);P(x+1,yy-1,3,1,shoe);}
    }else if(walking){
      const l=step>0?1:-1,legH=y-yy+6;
      P(x-4,yy-7,3,l>0?legH-1:legH,pants);P(x-4,l>0?y-2:y-1,3,1,shoe);
      P(x+1,yy-7,3,l>0?legH:legH-1,pants);P(x+1,l>0?y-1:y-2,3,1,shoe);
    }else{
      P(x-4,yy-7,3,6,pants);P(x-4,y-1,3,1,shoe);
      P(x+1,yy-7,3,6,pants);P(x+1,y-1,3,1,shoe);
    }
    const swing=walking?step:0;
    if(!profile){
      P(x-7,yy-15+swing,2,5,shirt);P(x-7,yy-10+swing,2,2,skin);
      P(x+5,yy-15-swing,2,5,shirt);P(x+5,yy-10-swing,2,2,skin);
    }
    if(profile){
      P(x-3,yy-16,7,9,shirt);P(x-3,yy-16,7,1,light(shirt,.22));P(x-3,yy-15,1,8,dark(shirt,.18));
      P(x+2,yy-13,1,4,light(shirt,.1));P(x-3,yy-8,7,1,'rgba(0,0,0,.18)');
      if(p.lead&&p.lanyard){P(x+1,yy-15,1,3,p.lanyard);P(x+2,yy-12,2,3,'#f7f3ea');P(x+3,yy-11,1,1,p.lanyard);}
      const armX=x-1+(walking?(step>0?2:-1):0);
      P(armX,yy-15,2,5,shirt);P(armX+1,yy-15,1,5,dark(shirt,.15));P(armX,yy-10,2,2,skin);
    }else{
      P(x-5,yy-16,10,9,shirt);P(x-5,yy-16,10,1,light(shirt,.22));P(x+3,yy-15,2,8,dark(shirt,.18));P(x-5,yy-8,10,1,'rgba(0,0,0,.18)');
      if(p.lead&&p.lanyard&&!back){
        P(x-3,yy-15,1,4,p.lanyard);P(x+2,yy-15,1,4,p.lanyard);
        P(x-2,yy-12,4,4,'#f7f3ea');P(x-1,yy-11,2,1,p.lanyard);P(x-1,yy-9,2,1,'#8a94a3');
      }
    }
    let hx,hy;
    if(profile){
      P(x-1,yy-19,3,3,skin);hx=x-3;hy=yy-27;
      P(hx,hy,8,9,skin);P(hx+1,hy+7,6,1,'rgba(0,0,0,.08)');P(hx+1,hy+4,1,2,dark(skin,.12));
    }else{
      P(x-2,yy-18,4,2,skin);hx=x-5;hy=yy-28;
      P(hx,hy,10,10,skin);P(hx+1,hy+8,8,1,'rgba(0,0,0,.08)');P(hx-1,hy+4,1,2,skin);P(hx+10,hy+4,1,2,skin);
    }
    hairDraw(hx,hy,p,dir);
    if(back){
      if(p.headset){
        P(hx+1,hy-1,8,1,'#2b2f36');P(hx-2,hy+3,2,4,'#2b2f36');P(hx+10,hy+3,2,4,'#2b2f36');
        P(hx-2,hy+4,1,2,dark(p.shirt,.1));P(hx+11,hy+4,1,2,dark(p.shirt,.1));
      }
    }else if(profile){
      const eyeY=hy+3;
      P(hx+8,hy+4,1,2,skin);P(hx+8,hy+6,1,1,dark(skin,.12));
      P(hx+5,eyeY,1,2,ink);P(hx+6,hy+6,1,1,mouth);
      if(p.beard){P(hx+1,hy+5,1,3,hair);P(hx+2,hy+7,4,2,hair);P(hx+6,hy+8,2,1,hair);P(hx+5,hy+5,2,1,hair);}
      if(p.glasses){
        P(hx+4,hy+2,3,1,ink);P(hx+4,hy+4,3,1,ink);P(hx+4,hy+2,1,3,ink);P(hx+6,hy+2,1,3,ink);
        P(hx+5,hy+3,1,1,'#dff3ff');P(hx+1,hy+3,3,1,ink);
      }
      if(p.headset){
        P(hx+1,hy-1,7,1,'#2b2f36');P(hx,hy+2,3,5,'#2b2f36');P(hx+1,hy+3,1,3,dark(p.shirt,.1));
        P(hx+2,hy+8,5,1,'#2b2f36');P(hx+6,hy+7,2,2,'#2b2f36');
      }
    }else{
      const eyeY=hy+4;
      P(hx+2,eyeY,1,2,ink);P(hx+7,eyeY,1,2,ink);P(hx+4,hy+7,2,1,mouth);
      if(p.beard){P(hx+1,hy+6,2,3,hair);P(hx+7,hy+6,2,3,hair);P(hx+3,hy+6,4,1,hair);P(hx+3,hy+8,4,1,hair);}
      if(p.glasses){
        P(hx+1,eyeY-1,3,1,ink);P(hx+6,eyeY-1,3,1,ink);P(hx+1,eyeY+1,3,1,ink);P(hx+6,eyeY+1,3,1,ink);
        P(hx+1,eyeY-1,1,3,ink);P(hx+3,eyeY-1,1,3,ink);P(hx+6,eyeY-1,1,3,ink);P(hx+8,eyeY-1,1,3,ink);
        P(hx+4,eyeY,2,1,ink);P(hx+2,eyeY,1,1,'#dff3ff');P(hx+7,eyeY,1,1,'#dff3ff');
      }
      if(p.headset){
        P(hx+1,hy-1,8,1,'#2b2f36');P(hx-2,hy+3,2,4,'#2b2f36');P(hx+10,hy+3,2,4,'#2b2f36');
        P(hx-2,hy+4,1,2,dark(p.shirt,.1));P(hx+11,hy+4,1,2,dark(p.shirt,.1));P(hx+8,hy+7,3,1,'#2b2f36');P(hx+9,hy+8,2,1,'#2b2f36');
      }
    }
    return {by:yy-16,hy:yy-28};
  }
  const PSZ=.95;
  function person(p){
    const x=Math.round(p.x),y=Math.round(p.y),walk=p.state==='walk';
    const cheering=!REDUCED&&!walk&&p.cheer&&T<p.cheer;              // a video was just uploaded: up on their feet
    const f=walk?Math.floor(p.step)%2:0,sit=!cheering&&(p.state==='work'||(p.state==='talk'&&!p.host))&&p.desk&&p.where===p.room;
    const idleBob=!REDUCED&&sit&&Math.floor(T*3+p.seat.x)%4===0?1:0;
    const frame=walk&&!REDUCED?(f===0?1:2):0,stepBob=frame===1?1:0;
    const hop=cheering?Math.round(Math.abs(Math.sin((T+(p.seat?p.seat.x:0)*.13)*9))*3):0;
    const yy=y-idleBob-stepBob-hop;
    g.save();g.translate(x,y);g.scale(PSZ,PSZ);g.translate(-x,-y);
    const {by,hy}=drawWorker(x,y,yy,p,frame,p.face,sit);
    if(p.isClip){
      if(p.carry){            // walking to a new room with a little box
        P(x-5,by+2,10,7,'#c9975a');P(x-5,by+2,10,1,'#e3b878');P(x-1,by+2,2,7,'#ecd3a1');
        P(x-6,by+3,1,4,p.skin);P(x+5,by+3,1,4,p.skin);
      }else{                  // a tiny film badge so video characters stand out
        P(x-3,by+1,6,4,'#23262d');P(x-2,by+2,2,2,'#ffcf5a');
      }
    }
    if(p.room==='ceo'){P(x-5,hy-3,10,2,'#ffd23f');P(x-4,hy-5,1,2,'#ffd23f');P(x,hy-5,1,2,'#ffd23f');P(x+4,hy-5,1,2,'#ffd23f');}
    else if(p.lead)P(x-1,by+1,2,2,'#fff3b0');
    if(p.room!=='ceo') LOOK.partyHat(x,hy,hashStr(p.name||''));   // New Year's Eve only
    if(p.real&&mode==='work'&&p.state!=='walk'&&p.state!=='talk'){
      const ty=hy-10+(Math.floor(T*3)%2);
      P(x-3,ty,7,8,'#ffcf5a');P(x-1,ty+1,2,4,'#3a2a00');P(x-1,ty+6,2,1,'#3a2a00');
    }else if(p.busy&&p.state!=='walk'&&p.state!=='talk'){   // a busy agent: a blue spinner (the "!" wins)
      const cy=hy-7,k=REDUCED?0:Math.floor(T*6)%4;
      [[0,-3],[3,0],[0,3],[-3,0]].forEach(([dx,dy],i)=>P(x+dx-1,cy+dy-1,2,2,i===k?'#e8f6ff':'#3f8efc'));
    }
    const saying=p.say&&T<p.say&&p.state!=='walk';   // a desk line or a reaction (see said)
    if(saying||p.state==='talk'&&(REDUCED?!!p.host:(Math.floor(T*1.1)%2===0)===!!p.host)){
      const bx=x-6,bY=hy-12;
      P(bx,bY,13,7,'#fffdf6');P(bx+1,bY-1,11,1,'#fffdf6');P(bx+1,bY+7,11,1,'#fffdf6');
      P(x-1,bY+8,2,2,'#fffdf6');
      const k=Math.floor(T*4)%4;
      for(let i=0;i<3;i++)P(bx+3+i*3,bY+3-(i===k?1:0),2,2,'#4a4036');
    }
    if(p===sel||(tipHit&&tipHit.p===p)||(kbHit&&kbHit.p===p)){g.strokeStyle='#ffcf5a';g.lineWidth=1;g.strokeRect(x-8.5,hy-3.5,18,y-hy+6);}
    g.restore();
  }
  const FONT=s=>`700 ${s*SC}px system-ui, -apple-system, "Segoe UI", sans-serif`;
  let LS=7.5,TS=1;
  // The camera: click a room to zoom in on it, Esc (or Zoom out) to see the whole office. CAM is where it is now,
  // CAMT where it's going. Text is drawn in canvas pixels at the size it always has, at the place KX/KY give.
  const CAM={z:1,x:0,y:0},CAMT={z:1,x:0,y:0};
  const KS=()=>SC*CAM.z,KX=x=>(x-CAM.x)*KS(),KY=y=>(y-CAM.y)*KS();
  const zoomed=()=>CAMT.z>1;
  // Changing floors: a cut (no slide, so reduced motion needs nothing more), zoomed out, and the floor buttons follow.
  // Anything that zooms to a room on another floor (a room in a panel, Show my shelf) takes you there first.
  function setView(fl,keepZoom){
    if(fl===VIEW&&keepZoom) return;
    VIEW=fl; store.set(FLOOR_KEY,FLOORS[fl].k);
    hideTip();
    if(selRoom&&!onView(selRoom)) selRoom=null;
    if(!keepZoom){Object.assign(CAMT,{z:1,x:0,y:0});Object.assign(CAM,CAMT);zoomUi();}
    floorUi(); if(paused) draw();
  }
  const floorLine=fl=>{const st=statusMap(),rs=ROOMS.filter(r=>r.fl===fl),red=rs.filter(r=>st[r.id]==='red').length;
    return `${FLOORS[fl].n}: ${rs.map(r=>r.n).join(', ')}${red?` · ${red} room${red>1?'s':''} waiting on you`:''}`;};
  function floorUi(){
    const box=$('#stuFloors'); if(!box) return;
    const st=statusMap(),col={green:'g',amber:'a',red:'r',off:'o'};
    const html=FLOORS.map((F,i)=>{const rs=ROOMS.filter(r=>r.fl===i),red=rs.filter(r=>st[r.id]==='red').length;
      return `<button class="ghost sm${i===VIEW?' on':''}" data-fl="${i}" aria-pressed="${i===VIEW}" title="${esc(floorLine(i))}">${esc(F.n)}
        <span class="stu-fl-lamps" aria-hidden="true">${rs.map(r=>`<i class="stu-lamp ${col[st[r.id]]||'o'}"></i>`).join('')}</span>${red?`<span class="stu-fl-n">${red}</span>`:''}</button>`;}).join('');
    if(box.innerHTML!==html){box.innerHTML=html;box.querySelectorAll('[data-fl]').forEach(b=>b.onclick=()=>setView(+b.dataset.fl));}
  }
  function zoomTo(r){
    if(r.fl!==VIEW) setView(r.fl);
    const raw=Math.min(3.6,W/(r.w+24),H/(r.h+24)),z=Math.round(SC*raw)/SC,vw=W/z,vh=H/z,k=SC*z;
    const cx=Math.max(0,Math.min(W-vw,r.x+r.w/2-vw/2)),cy=Math.max(0,Math.min(H-vh,r.y+r.h/2-vh/2));
    CAMT.z=z;CAMT.x=Math.round(cx*k)/k;CAMT.y=Math.round(cy*k)/k;   // whole canvas pixels, so the tiles meet cleanly
    if(REDUCED) Object.assign(CAM,CAMT);
    zoomUi();
  }
  function zoomOut(){Object.assign(CAMT,{z:1,x:0,y:0});if(REDUCED)Object.assign(CAM,CAMT);zoomUi();}
  function camMoving(){return Math.abs(CAM.z-CAMT.z)>1e-4||Math.abs(CAM.x-CAMT.x)>1e-3||Math.abs(CAM.y-CAMT.y)>1e-3;}
  function stepCam(dt){
    if(!camMoving()) return;
    const k=1-Math.exp(-dt*9);
    ['z','x','y'].forEach(a=>{CAM[a]+=(CAMT[a]-CAM[a])*k;});
    if(!camMoving()||Math.abs(CAM.z-CAMT.z)<.002&&Math.abs(CAM.x-CAMT.x)<.05&&Math.abs(CAM.y-CAMT.y)<.05) Object.assign(CAM,CAMT);
  }
  function zoomUi(){const b=$('#stuZoomOut');if(b)b.hidden=!zoomed();}
  function label(r){
    g.save();g.setTransform(1,0,0,1,0,0);
    let s=LS;g.font=FONT(s);
    while(s>6&&g.measureText(r.n).width+12>(r.w-6)*KS()){s-=.5;g.font=FONT(s);}
    const tw=g.measureText(r.n).width+12,lx=KX(r.x+3),ly=KY(r.y+7),lh=(s+2.5)*SC;
    g.fillStyle=r.id==='ceo'?'#2a1a14':'#f7f1e3';g.fillRect(lx,ly,tw,lh);
    g.fillStyle='rgba(0,0,0,.35)';g.fillRect(lx,ly+lh-3,tw,3);
    g.fillStyle=r.id==='ceo'?'#ffe9a8':'#2b2622';g.textBaseline='middle';g.fillText(r.n,lx+6,ly+lh/2);
    g.restore();
  }
  function nameTag(p){
    const fs=Math.max(6,LS-1);
    g.save();g.setTransform(1,0,0,1,0,0);g.font=FONT(fs);
    let txt=p.name||'';
    while(txt.length>3&&g.measureText(txt).width>26*LS) txt=txt.slice(0,-1);   // the limit grows with the text
    if(txt!==p.name&&txt.length>1) txt=txt.slice(0,-1)+'…';
    const tw=g.measureText(txt).width+14,bx=Math.max(2,Math.min(cv.width-tw-2,KX(p.x)-tw/2)),by=KY(p.y-34);
    const th=(fs+3)*SC,clip=!!p.isClip;
    g.fillStyle='rgba(0,0,0,.28)';g.fillRect(bx+2,by+2,tw,th);
    g.fillStyle=clip?'#ffdf9e':'#fffdf6';g.fillRect(bx,by,tw,th);g.fillRect(KX(p.x)-4,by+th,8,6);
    if(clip){g.fillStyle='#ffb400';g.fillRect(bx,by,3,th);}
    g.fillStyle=clip?'#4a2d00':'#2b2622';g.textBaseline='middle';g.fillText(txt,bx+7,by+th/2);
    g.restore();
  }
  function ideaBoard(r){
    ideaRects=[];
    const ideas=wallIdeas(),nw=11,nh=9,gap=1;
    const panels=[[r.x+4,r.dx-7],[r.dx+7,r.x+r.w-4]],sides=[[],[]];
    panels.forEach(([x0,x1],pi)=>{
      const bw=x1-x0,by=r.y+r.h-30,bh=25;
      P(x0,by,bw,bh,'#5c4632');P(x0+1,by+1,bw-2,bh-2,'#c9a36a');
      P(x0,by,2,2,'#3a2c20');P(x1-2,by,2,2,'#3a2c20');P(x0,by+bh-2,2,2,'#3a2c20');P(x1-2,by+bh-2,2,2,'#3a2c20');
      const cols=Math.max(1,Math.floor((bw-4+gap)/(nw+gap))),list=[];
      for(let rr=0;rr<2;rr++)for(let c=0;c<cols;c++)list.push({x:x0+2+c*(nw+gap),y:by+2+rr*(nh+gap)});
      list.sort((a,b)=>a.y-b.y||a.x-b.x);
      sides[pi]=list;
    });
    ideas.forEach((it,k)=>{
      const s=sides[k%2][Math.floor(k/2)]; if(!s) return;
      const col=IDEA_COLORS[it.status]||'#ffcf5a';
      P(s.x+1,s.y+nh-1,nw-1,2,'rgba(0,0,0,.25)');
      P(s.x,s.y,nw,nh,col);
      P(s.x+nw-3,s.y,3,2,'rgba(255,255,255,.5)');
      P(s.x+Math.floor(nw/2),s.y,1,1,'#7a2e25');
      P(s.x+2,s.y+3,nw-4,1,'rgba(40,30,10,.45)');
      P(s.x+2,s.y+5,nw-5,1,'rgba(40,30,10,.3)');
      P(s.x+2,s.y+7,nw-7,1,'rgba(40,30,10,.25)');
      ideaRects.push({x:s.x,y:s.y,w:nw,h:nh,i:it});
    });
  }
  function chevron(x,y,dir){
    const c='rgba(58,47,40,.28)';
    for(let i=0;i<4;i++){P(x+i*dir,y-3+i,1,1,c);P(x+i*dir,y+3-i,1,1,c);}
  }
  function draw(){
    const k=KS();g.setTransform(k,0,0,k,-CAM.x*k,-CAM.y*k);
    const LK=LOOKS[VIEW],FR=ROOMS.filter(onView),F=FLOORS[VIEW];   // only the floor you're looking at
    LK.background();
    if(VIEW===GF)[1,-1].forEach((dir,i)=>{for(let x=72;x<W-36;x+=72)chevron(x,CORS[i],dir);});   // the pipeline's way
    plots(F);
    LK.mats();
    FR.forEach(furniture);
    LOOKS.forEach(L=>L.setEnv({offline:OFFLINE,alarm:!OFFLINE&&healthAlarm()}));   // no Health result to trust while the server is down
    const deskOn=p=>!OFFLINE&&p.state==='work'&&p.where===p.room;
    staff.forEach(p=>{if(p.desk&&RM[p.room].fl===VIEW){LK.chair(p.seat);desk(p.desk,deskOn(p));}});
    FR.forEach(LK.walls);
    liftArt(VIEW);
    F.cors.forEach(cy=>plant(W-8,cy+6));
    LK.ambientBack(T);
    if(VIEW===OF) creditWall();                    // the wall of fame along the offices' corridor
    if(VIEW===GF){cart();ideaBoard(RM.meet);}
    LK.lanterns(T);
    const lit=litRooms();
    LK.lighting({lit,rendering:Object.values(RENDER).some(p=>p&&!p.stalled),
      desks:staff.filter(p=>p.desk).map(p=>({x:p.desk.x,y:p.desk.y,w:p.desk.w,room:p.room,on:deskOn(p)}))});
    LK.motes(T);
    LK.front(T);
    if(!OFFLINE) statusLights(lit);
    const hr=(kbHit&&kbHit.kind==='room')?kbHit.r:selRoom;
    if(hr&&onView(hr)){g.strokeStyle='#ffcf5a';g.lineWidth=1.5;g.strokeRect(hr.x+1,hr.y+1,hr.w-2,hr.h-2);}
    [...staff.filter(p=>!p.home),...clips].filter(onView).sort((a,b)=>a.y-b.y).forEach(person);
    const dk=[kbHit,tipDesk].find(h=>h&&h.kind==='desk');           // an empty desk you're pointing at (night shift)
    if(dk&&RM[dk.p.room].fl===VIEW){const d=dk.p.desk;g.strokeStyle='#ffcf5a';g.lineWidth=1;g.strokeRect(d.x-1.5,d.y-9.5,d.w+3,24);}
    FR.forEach(label);
    // the Archive is tight, so only name the one you're pointing at or have picked; everyone else just shows on hover
    clips.forEach(p=>{if(onView(p)&&(p.room!=='arch'||p===tipHit||p===sel))nameTag(p);});
    if(sel&&!sel.isClip&&onView(sel))nameTag(sel);
    plotSigns(F);
    LK.overhead(T);
  }
  // The lift (#71) at the hall end, under the corridor it opens onto: steel doors that slide open while someone
  // gets in or out, and a little panel with the floor's letter. Click it (or Page Up / Page Down) to change floors.
  const liftBox=fl=>{const L=FLOORS[fl].lift;return {x:0,y:L.y-10,w:16,h:20};};
  function liftArt(fl){
    const b=liftBox(fl),open=liftOpen(fl)?(REDUCED?1:Math.min(1,(T-liftT[fl])*4)):0,o=Math.round(open*6);
    P(b.x,b.y,b.w,b.h,'#2b2f36');P(b.x+1,b.y+1,b.w-2,b.h-2,'#4b5563');
    P(b.x+2,b.y+2,b.w-4,b.h-4,'#7a8494');                                   // the car
    P(b.x+2,b.y+2,6-o,b.h-4,'#aeb6c2');P(b.x+8+o,b.y+2,6-o,b.h-4,'#aeb6c2');  // the two doors
    if(o<6){P(b.x+7-o,b.y+2,1,b.h-4,'#59616e');P(b.x+8+o,b.y+2,1,b.h-4,'#59616e');}
    P(b.x+2,b.y,b.w-4,2,'#3a2f28');P(b.x+5,b.y-1,6,1,'#ffcf5a');                // the frame and the lit strip over it
    if(fl>0) P(b.x+13,b.y+b.h-8,2,1,'#ffcf5a');                             // the call buttons: up, if there's
    if(fl<FLOORS.length-1) P(b.x+13,b.y+b.h-4,2,1,'#ffcf5a');               // a floor above, down if one below
  }
  // Each floor's unbuilt plots (room for more rooms later), and the bedrock under the basement
  function plots(F){
    if(VIEW===BF){
      const y0=F.cors[0]+132;                                               // under the basement's bottom row
      P(0,y0,W,H-y0,'#2f2822');
      for(let i=0;i<220;i++){const sx=(i*97)%W,sy=y0+4+((i*61)%(H-y0-6));P(sx,sy,2+(i%3),2,i%4?'#3a322a':'#4a3f34');}
      P(0,y0,W,3,'#3a2f28');P(0,y0+3,W,1,'rgba(0,0,0,.25)');
      for(let x=24;x<W-24;x+=6)P(x,y0+12,4,2,'#59616e');                    // a pipe along the foundation
    }
    (F.plots||[]).forEach((r,i)=>{
      const {x,y,w,h}=r,s=hashStr(F.k+i);
      P(x,y,w,h,VIEW===BF?'#4a4640':'#67625a');                             // bare concrete, a bit speckled
      for(let k=0;k<w*h/90;k++)P(x+4+((k*53+s)%(w-8)),y+4+((k*37+s*3)%(h-8)),2,1,'rgba(0,0,0,.13)');
      for(let k=0;k<5;k++){const cx=x+20+((s>>k)%(w-40)),cy=y+14+((s*7>>k)%(h-28));P(cx,cy,8+k*3,1,'rgba(255,255,255,.06)');}   // trowel marks
      const tape=(a,b,n,hz)=>{for(let j=0;j<n;j+=4){const c=(j>>2)%2?'#2b2622':'#f2c230',l=Math.min(4,n-j);hz?P(a+j,b,l,2,c):P(a,b+j,2,l,c);}};
      tape(x,y,w,1);tape(x,y+h-2,w,1);tape(x,y,h,0);tape(x+w-2,y,h,0);        // hazard tape round the edge
      const cone=(cx,cy)=>{P(cx-1,cy+7,9,2,'#2b2622');P(cx+3,cy,1,2,'#f07a2a');P(cx+2,cy+2,3,2,'#f07a2a');P(cx+1,cy+4,5,3,'#f07a2a');P(cx+1,cy+4,5,1,'#f3ede0');};
      cone(x+10,y+h-17);cone(x+21,y+h-15);
      const px=x+w-48,py=y+h-22;                                              // a stack of planks
      ['#d8a86a','#b8864a','#c9975a'].forEach((c,k)=>{P(px+k*2,py+k*4,36,4,c);P(px+k*2,py+k*4,36,1,light(c,.25));P(px+k*2+35,py+k*4,1,4,dark(c,.3));});
      const bx=x+w-30,by=y+10;                                                // cement bags
      [[0,6],[11,6],[5,0]].forEach(([ox,oy])=>{P(bx+ox,by+oy,11,7,'#d8d0c0');P(bx+ox,by+oy,11,1,'#ece6da');P(bx+ox+3,by+oy+3,5,1,'#9a907e');});
      const sx=x+12,sy=y+14;                                                  // a sawhorse with a board on it
      P(sx,sy+3,26,2,'#a9743c');P(sx+2,sy+5,1,7,'#6b4320');P(sx+5,sy+5,1,7,'#6b4320');P(sx+20,sy+5,1,7,'#6b4320');P(sx+23,sy+5,1,7,'#6b4320');
      P(sx-2,sy,32,3,'#d8a86a');P(sx-2,sy,32,1,'#ecc690');
      if(h>120){const wx=x+w/2-46,wy=y+h-24;                                 // and a wheelbarrow on the big plots
        P(wx,wy,16,8,'#3f8efc');P(wx+1,wy,14,2,'#7fb4ff');P(wx+2,wy+8,4,4,'#2b2622');P(wx+16,wy+3,8,1,'#6b4320');P(wx+12,wy+8,1,4,'#6b4320');}
    });
  }
  function plotSigns(F){
    if(!(F.plots||[]).length) return;
    g.save();g.setTransform(1,0,0,1,0,0);g.font=FONT(Math.max(6,LS-1));g.textBaseline='middle';
    F.plots.forEach(r=>{const t='Room to build',tw=g.measureText(t).width;
      g.fillStyle='rgba(200,190,170,.55)';g.fillText(t,KX(r.x+r.w/2)-tw/2,KY(r.y+r.h/2));});
    g.restore();
  }
  let fitMode=false;
  const applyFit=()=>{
    if(!fitMode){cv.style.width='';cv.style.margin='';return;}
    const wrap=cv.parentElement;
    const availH=Math.max(240,window.innerHeight-wrap.getBoundingClientRect().top-20);
    const availW=wrap.clientWidth||W;
    const w=Math.min(availW,Math.round(availH*W/H));
    cv.style.width=Math.max(380,w)+'px';cv.style.margin='0 auto';
  };
  // TS is office pixels per screen pixel, so text sized from it stays readable when the office is shown small.
  // The cap of 14 keeps a room name from covering the room on the smallest (380 px) office.
  const fit=()=>{const w=cv.getBoundingClientRect().width||600;TS=W/w;LS=Math.max(7.5,Math.min(14,11*TS));};
  const onResize=()=>{applyFit();fit();if(paused)draw();};
  applyFit();fit();addEventListener('resize',onResize);
  let last=performance.now();

  const tip=$('#stuTip');
  let tipKey='';
  function evPos(e){
    const b=cv.getBoundingClientRect();
    return [CAM.x+(e.clientX-b.left)/(b.width||1)*W/CAM.z,CAM.y+(e.clientY-b.top)/(b.height||1)*H/CAM.z];
  }
  function hitTest(x,y,reach=11){      // reach: how near (office pixels) a person must be; bigger for fingers
    let best=null,bd=reach;
    clips.forEach(p=>{if(!onView(p))return;const d=Math.hypot(p.x-x,p.y-8-y);if(d<bd){bd=d;best={kind:'clip',p};}});
    if(best) return best;
    staff.forEach(p=>{if(p.home||!onView(p))return;const d=Math.hypot(p.x-x,p.y-8-y);if(d<bd){bd=d;best={kind:'person',p};}});
    if(best) return best;
    for(const p of staff) if(p.home&&p.desk&&RM[p.room].fl===VIEW&&x>=p.desk.x-2&&x<p.desk.x+p.desk.w+2&&y>=p.desk.y-10&&y<p.desk.y+16) return {kind:'desk',p};
    const lb=liftBox(VIEW); if(x>=lb.x&&x<lb.x+lb.w&&y>=lb.y&&y<lb.y+lb.h){
      const up=VIEW>0&&(y<lb.y+lb.h/2||VIEW===FLOORS.length-1);           // top half: up, bottom half: down
      return {kind:'lift',to:up?VIEW-1:VIEW+1};
    }
    if(VIEW===GF) for(const n of ideaRects) if(x>=n.x&&x<n.x+n.w&&y>=n.y&&y<n.y+n.h) return {kind:'idea',i:n.i};
    if(VIEW===GF&&pitchRect){const n=pitchRect;if(x>=n.x&&x<n.x+n.w&&y>=n.y&&y<n.y+n.h) return {kind:'idea',i:n.i,pitch:true};}
    if(VIEW===GF) for(const n of gardenRects) if(x>=n.x&&x<n.x+n.w&&y>=n.y&&y<n.y+n.h) return {kind:'plant',i:n.i};
    if(VIEW===OF){const cs=creditAt(x,y); if(cs) return {kind:'credit',c:cs.c};}
    if(VIEW===OF) for(const s of screenRects) if(x>=s.x&&x<s.x+s.w&&y>=s.y&&y<s.y+s.h) return {kind:'screen',s};
    if(VIEW===BF) for(const s of vaultRects) if(x>=s.x&&x<s.x+s.w&&y>=s.y&&y<s.y+s.h) return {kind:'vbox',s};
    if(VIEW===OF) for(const s of planRects) if(x>=s.x&&x<s.x+s.w&&y>=s.y&&y<s.y+s.h) return {kind:'plan',s};
    for(const w of LOOKS[VIEW].rewardHits()) if(x>=w.x&&x<w.x+w.w&&y>=w.y&&y<w.y+w.h) return {kind:'reward',w};
    const r=roomAt(x,y);
    return r?{kind:'room',r}:null;
  }
  const roomAt=(x,y)=>ROOMS.find(r=>onView(r)&&x>=r.x&&x<r.x+r.w&&y>=r.y&&y<r.y+r.h);
  function tipHtml(h){
    if(h.kind==='clip'){const v=h.p.v||{};return `<b>${esc(v.title||h.p.name)}</b><span>${esc(h.p.name)} &middot; ${esc(stageLabel(v))} &middot; ${esc(RM[h.p.room].title)}</span><span class="hint">Click to approve, check or render it here</span>`;}
    if(h.kind==='plant'){const i=h.i,G=DATA.garden||{};
      if(i.heap) return `<b>The compost heap</b><span>${G.compost||0} dropped idea${G.compost===1?'':'s'}, kept so they aren't pitched again</span><span class="hint">Click to see them on the Ideas page</span>`;
      if(i.more) return `<b>${i.more} more idea${i.more===1?'':'s'}</b><span>Older ones that don't fit in the beds</span><span class="hint">Click to open the Ideas page</span>`;
      const sc=i.failed?'Its pitch card fails a gate':i.score!=null?`Pitch card v${i.score_version}: ${i.score} of 8`:'';
      const wn=i.when?`Saved for ${i.when.label}: ${i.when.text}${i.when.state==='due'?'. Start it now':''}`:'';
      return `<b>Idea #${i.id}: ${esc(i.title)}</b><span>${esc(PLANT_WORD[i.stage]||i.stage)}</span>${sc?`<span>${esc(sc)}</span>`:''}${wn?`<span>${esc(wn)}</span>`:''}<span class="hint">Click to open it on the Ideas page</span>`;}
    if(h.kind==='idea'){const i=h.i;return `${h.pitch?'<span>The newest pitch'+(i.created?' &middot; saved '+esc(i.created):'')+'</span>':''}<b>Idea #${i.id}: ${esc(i.title)}</b><span>${esc(i.rule||ISTL[i.status]||i.status)}</span><span class="hint">Click to open the Ideas page</span>`;}
    if(h.kind==='person'){const p=h.p,t=(!p.isClip&&p.real)?staffTarget(p):null;
      return `<b>${esc(p.name)}</b>${p.agent?`<span>${esc(agentLine(p))}</span>`:''}<span>${esc(p.real||p.doing||p.role)}</span><span class="hint">${t?'Click to deal with what is waiting on you':'Click for their job'}</span>`;}
    if(h.kind==='desk') return `<b>${esc(h.p.name)}'s desk</b><span>${esc(deskLine(h.p))}</span><span class="hint">Night shift</span>`;
    if(h.kind==='reward') return `<b>${esc(rewardTitle(h.w))}</b><span>${esc(h.w.piece.what||'')}</span><span class="hint">Golden Lantern${h.w.piece.new?' &middot; new!':''} &middot; click to see it in Office chatter</span>`;
    if(h.kind==='room') return `<b>${esc(h.r.title)}</b><span>${esc(roomBrief(h.r))}</span><span class="hint">Click for what this team has right now</span>`;
    if(h.kind==='screen') return screenTip(h.s);
    if(h.kind==='vbox') return vaultTip(h.s);
    if(h.kind==='plan') return planTip(h.s);
    if(h.kind==='credit') return `<b>${esc(h.c.name)}</b><span>${esc(h.c.what)}</span><span class="hint">Wall of fame &middot; click for everyone in CREDITS.md</span>`;
    if(h.kind==='lift'){const o=FLOORS[h.to],up=h.to<VIEW,to=o.k==='U'?'upstairs':`to the ${o.n.toLowerCase()}`;
      return `<b>The lift: ${up?'up':'down'}</b><span>${esc(floorLine(h.to))}</span><span class="hint">Click to go ${up?'':'down '}${esc(to)} (Page ${up?'Up':'Down'})${VIEW>0&&VIEW<FLOORS.length-1?`. Its top half goes up, its bottom half down`:''}</span>`;}
    return '';
  }
  function screenTip(s){
    const C=SCR||{},m=s.m;
    if(s.proj) return C.running?`<b>The projector is running</b><span>${esc(C.running.label)} for ${esc(C.running.name)}</span><span class="hint">Click to see it rendering on the video's page</span>`
      :`<b>The projector</b><span>Off: no comparison is rendering</span><span class="hint">Click for the Screening room</span>`;
    if(m) return `<b>Screen ${s.side}: ${esc(s.side==='A'?m.a:m.b)}</b><span>${esc(m.name)} &middot; ${esc(beatWords(m))}${m.seconds!=null?' &middot; '+esc(m.seconds)+' s':''}</span><span>Against ${esc(s.side==='A'?m.b:m.a)} on screen ${s.side==='A'?'B':'A'}</span><span class="hint">Click to open this comparison on the video's page</span>`;
    return `<b>Screen ${s.side}</b><span>No comparison yet${C.poster?`: ${esc(C.poster.name)}'s poster`:''}</span><span class="hint">${C.poster?"Click to make one on that video's Beats tab":'Click for how to make one'}</span>`;
  }
  // where a screen or the projector takes you: the comparison, the render, a video's Compare box, or the room
  function screenGo(s){
    const C=SCR||{};
    if(s.proj&&C.running){location.hash=`#${encodeURIComponent(C.running.name)}?go=render`;return;}
    if(!s.proj&&s.m){location.hash=screenHref(s.m);return;}
    if(!s.proj&&C.poster){location.hash=`#${encodeURIComponent(C.poster.name)}?go=looks`;return;}
    closeActions();sel=null;selRoom=RM.screen;lastWho='';showRoom(RM.screen);zoomTo(RM.screen);if(paused)draw();
  }
  const PLANT_WORD={seed:'A seed: a new idea',bud:'A bud: a new idea that passed its pitch card',pot:'A seed in a pot: maybe, not picked yet',sprout:'A sprout: up next',bloom:'In bloom: made into a video'};
  const deskLine=p=>`${p.agent?'Agent':p.crew&&p.crew.role||p.role} in ${RM[p.room].title}. Gone home for the night, back about ${hhmm(backAt(p))}.`;
  function hideTip(){tipKey='';tipHit=null;tipDesk=null;if(tip)tip.style.display='none';cv.style.cursor='default';}
  function showTip(h,e){
    if(!tip) return;
    const key=h?h.kind+':'+(h.kind==='lift'?VIEW+'>'+h.to:h.p?h.p.name+'@'+h.p.room:h.r?h.r.id:h.c?h.c.name:h.s?h.s.key+(h.s.m?h.s.m.id:'')+(SCR&&SCR.running?'+':''):h.w?h.w.kind+(h.w.room?h.w.room.id:'')+(h.w.piece.what||''):h.i.id):'';
    if(key!==tipKey){tipKey=key;tip.innerHTML=h?tipHtml(h):'';}
    if(!h||!key){tip.style.display='none';cv.style.cursor='default';return;}
    tip.style.display='block';cv.style.cursor='pointer';
    const pad=10,tw=tip.offsetWidth,th=tip.offsetHeight;
    let lx=e.clientX+16,ly=e.clientY+16;
    if(lx+tw>innerWidth-pad) lx=Math.max(pad,e.clientX-tw-12);
    if(ly+th>innerHeight-pad) ly=Math.max(pad,e.clientY-th-12);
    tip.style.left=lx+'px';tip.style.top=ly+'px';
  }
  function onMove(e){
    const [x,y]=evPos(e),h=OFFLINE?null:hitTest(x,y);
    tipHit=h&&h.p&&h.kind!=='desk'?h.p:null; tipDesk=h&&h.kind==='desk'?h:null; showTip(h,e);
    const hc=h&&h.kind==='credit'?h.c:null; if(hc!==hoverCredit){hoverCredit=hc;if(paused)draw();}
  }
  // On a phone the whole office is a few hundred pixels wide and the people are specks, so the first tap
  // zooms into the room under your finger; taps after that hit the (now big) people as usual.
  const smallOffice=()=>(cv.getBoundingClientRect().width||W)<700;
  function onCanvasClick(e){
    if(OFFLINE) return;
    const [x,y]=evPos(e);
    if(smallOffice()&&!zoomed()){
      const r=roomAt(x,y);
      if(r){hideTip();closeActions();sel=null;selRoom=r;showRoom(r);zoomTo(r);if(paused)draw();return;}
    }
    const h=hitTest(x,y,smallOffice()?Math.max(11,18*W/((cv.getBoundingClientRect().width||W)*CAM.z)):11);
    if(!h){if(zoomed()){zoomOut();if(paused)draw();}return;}        // a click in a corridor zooms back out
    hideTip();
    if(h.kind==='clip'){
      if(e.ctrlKey||e.metaKey||e.shiftKey){location.hash=encodeURIComponent(h.p.name);return;}
      openActions(h.p.name);return;
    }
    if(h.kind==='idea'){S.ideaJump=h.i.id;location.hash='#@ideas/all';return;}
    if(h.kind==='plant'){if(h.i.heap){location.hash='#@ideas/dropped';return;}   // the compost heap: the Dropped tab
      if(typeof h.i.id==='number')S.ideaJump=h.i.id;location.hash='#@ideas/all';return;}
    if(h.kind==='lift'){setView(h.to);return;}
    if(h.kind==='screen'){screenGo(h.s);return;}
    if(h.kind==='vbox'){vaultGo(h.s);return;}
    if(h.kind==='plan'){planGoRect(h.s);return;}
    if(h.kind==='desk'){notice&&(notice.textContent=`${h.p.name}'s desk: ${deskLine(h.p)}`);return;}
    if(h.kind==='reward'){logComm(`${rewardTitle(h.w)}: ${h.w.piece.what||''}`);say(`${rewardTitle(h.w)}: ${h.w.piece.what||''}.`);return;}
    if(h.kind==='credit'){closeActions();sel=null;selRoom=null;showCredits();if(paused)draw();return;}
    if(h.kind==='person'){
      const p=h.p;
      if(p.real&&p.page){location.hash=p.page;return;}
      if(p.real){const t=staffTarget(p); if(t){closeActions();openActions(t.name,t.go);return;}}
      closeActions();sel=p;selRoom=null;lastWho='';showWho(p);if(paused)draw();return;
    }
    if(h.kind==='room'){closeActions();sel=null;selRoom=h.r;showRoom(h.r);zoomTo(h.r);if(paused)draw();}
  }
  function rewardTitle(w){
    if(w.kind==='trophy') return `${w.piece.metal?w.piece.metal[0].toUpperCase()+w.piece.metal.slice(1)+' trophy':'Trophy'}${w.piece.about?', '+w.piece.about:''}`;
    if(w.kind==='plaque') return w.piece.gold?'Gold plaque':'Plaque';
    if(w.kind==='cert') return w.piece.done?'Certificate':'Empty frame';
    if(w.kind==='medal') return `${w.piece.metal[0].toUpperCase()+w.piece.metal.slice(1)} medal, ${w.piece.hook} hooks`;
    return `Golden lantern, ${w.room?w.room.title:''}`;
  }
  const kbList=()=>[                                 // what's on the floor you're looking at
    ...ROOMS.filter(onView).map(r=>({kind:'room',r})),
    ...staff.map(p=>p.home?(p.desk&&RM[p.room].fl===VIEW?{kind:'desk',p}:null):onView(p)?{kind:'person',p}:null).filter(Boolean),
    ...clips.filter(onView).map(p=>({kind:'clip',p})),
    ...(VIEW===OF?screenRects.map(s=>({kind:'screen',s})):[]),         // the Screening room's screens and projector
    ...(VIEW===BF?vaultRects.map(s=>({kind:'vbox',s})):[]),            // the Storage vault's sign, boxes and crate
    ...(VIEW===OF?planRects.map(s=>({kind:'plan',s})):[])              // the Planning office's pinned days and flip calendar
  ];
  function kbMark(){
    const list=kbList(); if(!list.length){kbHit=null;return;}
    kbIdx=((kbIdx%list.length)+list.length)%list.length;
    kbHit=list[kbIdx];
    const h=kbHit;
    closeActions();
    if(h.kind==='room'){sel=null;selRoom=h.r;showRoom(h.r);}
    else if(h.kind==='screen'){sel=null;selRoom=RM.screen;showRoom(RM.screen);    // say what it is where the tip would be
      if(notice) notice.textContent=screenTip(h.s).replace(/<\/(b|span)>/g,'. ').replace(/<[^>]+>/g,'').replace(/&middot;/g,'·').replace(/\.\s*\./g,'.').trim();}
    else if(h.kind==='vbox'||h.kind==='plan'){const rm=h.kind==='vbox'?RM.vault:RM.cal;sel=null;selRoom=rm;showRoom(rm);   // the same, for the vault's boxes and the board's days
      if(notice) notice.textContent=(h.kind==='vbox'?vaultTip:planTip)(h.s).replace(/<\/(b|span)>/g,'. ').replace(/<[^>]+>/g,'').replace(/&middot;/g,'·').replace(/\.\s*\./g,'.').trim();}
    else{sel=null;selRoom=null;lastWho='';showWho(h.p);}
    if(zoomed()){const r=h.kind==='room'?h.r:h.kind==='screen'?RM.screen:h.kind==='vbox'?RM.vault:h.kind==='plan'?RM.cal:RM[h.p.where]||RM[h.p.room];if(r)zoomTo(r);}   // the camera follows
    if(paused)draw();
  }
  function kbActivate(){
    const h=kbHit; if(!h)return;
    if(h.kind==='clip'){openActions(h.p.name);return;}
    if(h.kind==='screen'){screenGo(h.s);return;}
    if(h.kind==='vbox'){vaultGo(h.s);return;}
    if(h.kind==='plan'){planGoRect(h.s);return;}
    if(h.kind==='person'){
      const p=h.p;
      if(p.real&&p.page){location.hash=p.page;return;}
      if(p.real){const t=staffTarget(p); if(t){closeActions();openActions(t.name,t.go);return;}}
      closeActions();sel=p;selRoom=null;lastWho='';showWho(p);if(paused)draw();return;
    }
    if(h.kind==='desk'){if(notice)notice.textContent=`${h.p.name}'s desk: ${deskLine(h.p)}`;return;}
    if(h.kind==='room'){closeActions();sel=null;selRoom=h.r;showRoom(h.r);zoomTo(h.r);if(paused)draw();}
  }
  function onKey(e){
    if(OFFLINE) return;
    const k=e.key;
    if(k==='ArrowRight'||k==='ArrowDown'||k==='ArrowLeft'||k==='ArrowUp'){
      e.preventDefault();
      const list=kbList(); if(!list.length)return;
      if(kbIdx<0) kbIdx=(k==='ArrowRight'||k==='ArrowDown')?0:list.length-1;
      else kbIdx+=(k==='ArrowRight'||k==='ArrowDown')?1:-1;
      kbMark();
    }else if(k==='Enter'||k===' '){e.preventDefault();kbActivate();}
    else if(k==='Escape'){kbIdx=-1;kbHit=null;hideTip();zoomOut();if(paused)draw();}
    else if(k==='PageUp'||k==='PageDown'){                // floors: Page Up goes up, Page Down goes down
      e.preventDefault();const to=Math.max(0,Math.min(FLOORS.length-1,VIEW+(k==='PageDown'?1:-1)));
      if(to!==VIEW){kbIdx=-1;kbHit=null;setView(to);}
    }
  }
  // a pick (a click, the arrows, Enter or Space) reads the card under the office out once; hovering never does
  const onPick=e=>{onCanvasClick(e);tellWho();};
  const onPickKey=e=>{onKey(e);if(/^Arrow|^Enter$|^ $/.test(e.key))tellWho();};
  cv.addEventListener('mousemove',onMove);
  cv.addEventListener('mouseleave',hideTip);
  cv.addEventListener('click',onPick);
  cv.addEventListener('keydown',onPickKey);

  let stuAlive=true,stuTimer=null;
  const pauseBtn=$('#stuPause'),spd=$('#stuSpeed'),sndBtn=$('#stuSound'),fitBtn=$('#stuFit'),guideBtn=$('#stuGuideBtn');
  const guide=$('#stuGuide'),guideOk=$('#stuGuideOk');
  const guideSeen=()=>{try{return !!store.get('studioGuideSeen')}catch(e){return true}};
  // a dialog (tools/dash/dialog.js): focus on its button, Tab kept inside, Esc closes it (and only it: the office
  // doesn't also zoom out), and focus goes back to the Guide button, or the office when it opened by itself
  const guideD=guide&&dialog(guide,{box:guide.querySelector('.stu-guide-card'),labelledby:'stuGuideH',
    show:()=>{guide.hidden=false},hide:()=>{guide.hidden=true},shown:()=>!guide.hidden,focus:()=>guideOk,back:()=>cv,
    onClose:()=>{
      try{store.set('studioGuideSeen','1')}catch(e){}
      if(cheerLater){const f=cheerLater;cheerLater=null;setTimeout(()=>celebrate(f));}   // after focus is back
    }});
  function openGuide(){
    if(!guideD) return;
    if(guideOk) guideOk.textContent=guideSeen()?'Close':"Got it, let's look";
    guideD.open();
  }
  const closeGuide=()=>{if(guideD) guideD.close();};
  if(guideOk) guideOk.onclick=closeGuide;
  if(guideBtn) guideBtn.onclick=openGuide;
  if(guide&&!guideSeen()) openGuide();
  const zoomBtn=$('#stuZoomOut');
  if(zoomBtn) zoomBtn.onclick=()=>{zoomOut();cv.focus();};
  if(fitBtn) fitBtn.onclick=()=>{
    fitMode=!fitMode; fitBtn.textContent=fitMode?'Full width':'Fit screen';
    fitBtn.setAttribute('aria-pressed',String(fitMode));
    applyFit();fit();if(paused)draw();
  };
  // List view (#25): the office in words under it on any screen (a phone always shows it); remembered like Pause
  const listBtn=$('#stuListBtn');
  function setList(v){
    const box=$('#stuMobile'); if(box) box.classList.toggle('on',v);
    if(listBtn) listBtn.setAttribute('aria-pressed',String(v));
  }
  setList(store.get('studioList')==='1');
  if(listBtn) listBtn.onclick=()=>{
    const v=listBtn.getAttribute('aria-pressed')!=='true'; setList(v); store.set('studioList',v?'1':null);
    if(v){const box=$('#stuMobile'); if(box) box.scrollIntoView({behavior:smooth(),block:'nearest'});}
  };
  function ensureAudio(){
    if(!actx){const AC=window.AudioContext||window.webkitAudioContext;if(AC){try{actx=new AC()}catch(e){actx=null}}}
    if(actx&&actx.state==='suspended') actx.resume();
  }
  function blip(freq,dur,vol,type,force){              // force: the unlock chime, which has its own setting
    if(!(soundOn||force)||!actx) return;
    try{
      const o=actx.createOscillator(),gn=actx.createGain();
      o.type=type||'square';o.frequency.value=freq;
      gn.gain.setValueAtTime(vol,actx.currentTime);
      gn.gain.exponentialRampToValueAtTime(0.0001,actx.currentTime+dur);
      o.connect(gn);gn.connect(actx.destination);o.start();o.stop(actx.currentTime+dur);
    }catch(e){}
  }
  function foley(dt){
    if(!soundOn||!actx||paused) return;
    sndClock-=dt; if(sndClock>0) return;
    if(staff.some(p=>p.state==='walk')||clips.some(p=>p.state==='walk')){blip(170+Math.random()*70,.035,.018,'triangle');sndClock=.2;}
    else if(staff.some(p=>p.state==='work'&&p.where===p.room)){
      if(Math.random()<.55) blip(900+Math.random()*800,.02,.006,'square');
      sndClock=.3+Math.random()*.5;
    }else sndClock=.4;
  }
  // Pause is remembered between visits (this browser's localStorage, like the guide): paused stays paused
  function setPaused(v){
    paused=v; if(pauseBtn){pauseBtn.textContent=paused?'Resume':'Pause'; pauseBtn.setAttribute('aria-pressed',String(paused));}
    if(paused) hideTip();
  }
  // Reduced motion (#25): the office starts paused, and says why on the button and the office's label. Resume is
  // remembered too ('0'), but walks still finish in one tick.
  const calmStart=REDUCED&&store.get('studioPaused')!=='0';
  if(store.get('studioPaused')==='1'||calmStart) setPaused(true);
  if(calmStart&&!store.get('studioPaused')){
    const why=' The office starts paused because your computer asks for reduced motion. Resume runs the office without walking animations.';
    if(pauseBtn) pauseBtn.title='Paused for reduced motion: Resume without walking animations';
    cv.setAttribute('aria-label',cv.getAttribute('aria-label')+why);
  }
  if(pauseBtn) pauseBtn.onclick=()=>{
    setPaused(!paused); store.set('studioPaused',paused?'1':REDUCED?'0':null);
    pauseBtn.title=paused?'Resume the cartoon office':'Pause the cartoon office';
  };
  if(spd) spd.onclick=()=>{
    speed=speed===1?2:speed===2?4:1;
    spd.textContent=speed+'× speed'; spd.setAttribute('aria-pressed',String(speed>1));
  };
  if(sndBtn) sndBtn.onclick=()=>{
    soundOn=!soundOn; if(soundOn) ensureAudio();
    sndBtn.textContent=soundOn?'Sound: on':'Sound: off'; sndBtn.setAttribute('aria-pressed',String(soundOn));
  };

  const stop=()=>{
    if(!stuAlive)return;
    stuAlive=false; clearInterval(stuTimer); removeEventListener('resize',onResize);
    cv.removeEventListener('mousemove',onMove); cv.removeEventListener('mouseleave',hideTip); cv.removeEventListener('click',onPick); cv.removeEventListener('keydown',onPickKey);
    if(tip) tip.style.display='none';
    if(actx){try{actx.close()}catch(e){} actx=null} soundOn=false;
    screenStop();                                    // the Screening room's video
    if(S.studioStop===stop)S.studioStop=null;
  };
  S.studioStop=stop;

  let floorTick=0;                                     // the floor buttons' lamps, once a second
  function loop(now){
    if(!stuAlive||!cv.isConnected){stop();return;}
    const elapsed=Math.min(.1,(now-last)/1000); last=now;
    if(paused&&camMoving()){stepCam(elapsed);draw();}   // the camera still glides while the cartoon is paused
    if(!paused){
      stepCam(elapsed);
      const dt=elapsed*speed; T+=dt;
      schedule(); ambient(); update(dt);
      if(!revealed&&prevSnap&&wallsIn) reveal();     // the first load and the walls are in, and update() has just run the night shift
      LOOKS.forEach((L,i)=>L.update(dt,[...staff.filter(p=>!p.home),...clips].filter(p=>(p.fl??GF)===i),   // each floor's doors
        i!==VIEW?null:style=>{if(style==='glass')blip(1250,.05,.005,'sine');else blip(150,.07,.012,'triangle');}));
      if((floorTick-=dt)<=0){floorTick=1;floorUi();}
      foley(elapsed); draw();
      if(sel) showWho(sel);
    }
    requestAnimationFrame(loop);
  }

  sel=staff.find(p=>p.name==='Director'); if(sel) showWho(sel);
  loadAgents();loadCredits();
  load();
  stuTimer=setInterval(()=>whenIdle("studio",load),8000);   // not while you type (core.js)
  requestAnimationFrame(loop);
}

export {showStudio};
