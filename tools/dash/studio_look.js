/* The Studio office's look: floors, walls, doors that open, windows, day and night, lighting and the small
 * things that move. studio.js runs the office (people, paths, real data) and calls in here to draw.
 *
 * Everything is drawn in office pixels (the office is W x H, shown SC times bigger), like studio.js.
 * - The floors and corridors never change, so they are painted once into a cache canvas.
 * - Lighting is a W x H "darkness" canvas (quiet rooms with their lights off, the night) with holes for the
 *   lights, plus a glow canvas added on top. Both are only redrawn when something they show changes (which
 *   rooms are lit, which monitors are on, the time of day in 5-minute steps), so they cost almost nothing.
 * - Day and night follow the computer's clock, and so does the calendar: December decorations (snow, string lights,
 *   a tree in Ideas), party hats and a countdown on New Year's Eve, fireworks for the first half hour of the year.
 * - setEnv: a power cut (the server isn't answering) turns every light off but the exit signs and emergency lamps,
 *   and they flicker back on; the Health alarm turns a red light in the Study.
 * - The floors, corridors and walls follow the dashboard theme (<body data-look>, LOOK_SHIFT); the floors are
 *   repainted when it changes.
 * - To preview, set these in the browser console: window.STUDIO_HOUR (0-24; studio.js's night shift follows it too),
 *   window.STUDIO_LOOK ('clean_light', 'block_party', ...), window.STUDIO_DATE
 *   ('2027-01-01T00:05' for the fireworks), and window.STUDIO_REWARDS = {lanterns:['rvv'], trophies:3, plaque:true}
 *   for the Golden Lantern pieces (studio.js fills them in from /api/progress-summary's rewards with setRewards).
 */

const TAU=Math.PI*2;

// The time of day: the sky in the windows, how dark the office gets, the colour of the sun, and how many
// lamps are on. Between two keys everything blends, so the office changes slowly over the day.
const PHASES={
  night: {sky:'#16204a',amb:.46,tint:'#0a1030',sun:'#9fb8ff',sunA:.05,lamps:1},
  dawn:  {sky:'#f4b994',amb:.16,tint:'#3a1c40',sun:'#ffd2b0',sunA:.11,lamps:.6},
  day:   {sky:'#9fd3f5',amb:0,  tint:'#0a1030',sun:'#fff6dc',sunA:.10,lamps:0},
  golden:{sky:'#ffb066',amb:.10,tint:'#4a2200',sun:'#ffc07a',sunA:.17,lamps:.3},
  dusk:  {sky:'#6f5596',amb:.30,tint:'#1e1440',sun:'#d9a8ff',sunA:.06,lamps:.85},
};
const PHASE_KEYS=[[0,'night'],[5.5,'night'],[7,'dawn'],[9,'day'],[16.5,'day'],[18,'golden'],[19.5,'dusk'],[21,'night'],[24,'night']];
const PHASE_WORD={night:'night',dawn:'early morning',day:'daytime',golden:'golden hour',dusk:'evening'};

// Each room's floor (the furniture still reads r.floor in studio.js; this is only how the floor looks).
const ROOM_FLOOR={
  ceo:  {kind:'carpet', c:['#9b3b30','#a54236'], border:'#c9a443'},
  gm:   {kind:'wood',   c:['#c9935c','#bf8852']},
  legal:{kind:'carpet', c:['#8d7fb3','#9586ba']},
  study:{kind:'carpet', c:['#5f9a52','#65a258']},
  arch: {kind:'tile',   c:['#e7e6e2','#dddcd6'], grout:'#cfcdc6', size:8},
  meet: {kind:'carpet', c:['#2f5d78','#326580']},
  plan: {kind:'check',  c:['#e6ebf4','#d9e0ee']},
  script:{kind:'check', c:['#e4e8d6','#d8ddc6']},
  sound:{kind:'carpet', c:['#3e4350','#454b59']},
  rvc:  {kind:'parquet',c:['#e8c7bf','#dcb6ad']},
  rndv: {kind:'plywood',c:['#dcbc8c','#d4b17f']},
  rndc: {kind:'tile',   c:['#e9f0ef','#dce7e5'], grout:'#c9d6d3', size:8},
  rvv:  {kind:'stage',  c:['#5e4938','#664f3d']},
  prod: {kind:'concrete',c:['#b9bcc0','#b1b4b9']},
  copy: {kind:'tile',   c:['#f1f4f8','#e6ebf2'], grout:'#d3dbe5', size:6},
  grow: {kind:'turf',   c:['#9cc47a','#93bc70']},
  garden:{kind:'turf',  c:['#7fae5c','#77a654']},
  screen:{kind:'carpet',c:['#5a2433','#622839']},                              // the Screening room's red cinema carpet
  mach: {kind:'tile',   c:['#4a525c','#454d57'], grout:'#363c45', size:8},     // a raised server-room floor
  cal:  {kind:'carpet',c:['#40566a','#465d72']},                              // the Planning office's blue carpet (#91)
  vault:{kind:'tile',   c:['#6b6559','#655f53'], grout:'#55504a', size:12},    // the Storage vault's concrete slabs (#90)
};

// Door styles: wood swings, glass slides, the voice booth's door is padded, your office has double doors.
const DOOR_STYLE={ceo:'double',rndv:'glass',rndc:'glass',prod:'glass',copy:'glass',mach:'glass',sound:'padded'};
const DOOR_WOOD={wood:'#9a6a3c',padded:'#4a3438',double:'#7a2e25'};

function hexRgb(c){c=c.replace('#','');if(c.length===3)c=c.split('').map(x=>x+x).join('');
  return [parseInt(c.slice(0,2),16),parseInt(c.slice(2,4),16),parseInt(c.slice(4,6),16)];}
function mixHex(a,b,t){const A=hexRgb(a),B=hexRgb(b);
  return '#'+A.map((v,i)=>Math.round(v+(B[i]-v)*t).toString(16).padStart(2,'0')).join('');}
const rgba=(c,a)=>{const [r,g,b]=hexRgb(c);return `rgba(${r},${g},${b},${Math.max(0,Math.min(1,a)).toFixed(3)})`;};
const lerp=(a,b,t)=>a+(b-a)*t;

// The dashboard theme (#21): <body data-look>, set by Settings > Appearance (tools/themes.css). Each one shifts the
// floors, corridors and walls: sat multiplies the saturation, lit moves the lightness (+ towards white, - towards
// black), tint/tintA blends in a colour. frame is the dark gap around the rooms. Status lamps, lanterns, the Golden
// Lantern gold, people and furniture keep their colours in every theme. window.STUDIO_LOOK previews one.
const LOOK_SHIFT={
  studio_dark:null,
  clean_light:        {floor:{sat:.9,lit:.14},wall:{sat:.85,lit:.16},frame:'#c9ced8'},
  block_party:        {floor:{sat:1.35,lit:.02},wall:{sat:1.7,lit:.04,tint:'#5c2bd6',tintA:.12},frame:'#1c1245'},
  high_contrast:      {floor:{sat:.8,lit:-.06},wall:{sat:1.1,lit:-.2},frame:'#000000'},
  high_contrast_light:{floor:{sat:.8,lit:.2},wall:{sat:1.1,lit:-.22},frame:'#ffffff'},
  storyboard_paper:   {floor:{sat:.45,lit:.08,tint:'#f3ecdc',tintA:.28},wall:{sat:.5,tint:'#b9a982',tintA:.3},frame:'#d6c9a8'},
  golden_lantern:     {floor:{sat:.9,tint:'#f2b544',tintA:.12},wall:{sat:.9,lit:-.08,tint:'#5a4222',tintA:.3},frame:'#140e07'},
  neon_circuit:       {floor:{sat:.7,lit:-.08,tint:'#27e6ff',tintA:.07},wall:{sat:1.2,lit:-.05,tint:'#3d3172',tintA:.4},frame:'#06060c'},
  silver_screen:      {floor:{sat:.15},wall:{sat:.15,lit:-.04},frame:'#09090a'},
  copper_wire:        {floor:{sat:.85,tint:'#e8894a',tintA:.08},wall:{sat:.9,lit:-.05,tint:'#e8894a',tintA:.24},frame:'#0f0d0c'},
};
function lookNow(){
  const o=window.STUDIO_LOOK;
  return typeof o==='string'&&o in LOOK_SHIFT?o:(document.body&&document.body.dataset.look)||'studio_dark';
}
// one colour through a theme's shift: [r,g,b] in and out, 0-255
function shiftRgb([r,g,b],s){
  r/=255;g/=255;b/=255;
  const mx=Math.max(r,g,b),mn=Math.min(r,g,b);let h=0,sa=0,l=(mx+mn)/2;
  if(mx!==mn){const d=mx-mn;sa=l>.5?d/(2-mx-mn):d/(mx+mn);
    h=mx===r?(g-b)/d+(g<b?6:0):mx===g?(b-r)/d+2:(r-g)/d+4;h/=6;}
  sa=Math.min(1,sa*(s.sat??1));
  const lt=s.lit||0;l=lt>0?l+(1-l)*lt:l*(1+lt);
  const q=l<.5?l*(1+sa):l+sa-l*sa,p=2*l-q;
  const hue=t=>{t=(t+1)%1;return t<1/6?p+(q-p)*6*t:t<.5?q:t<2/3?p+(q-p)*(2/3-t)*6:p;};
  let out=sa?[hue(h+1/3),hue(h),hue(h-1/3)]:[l,l,l];
  if(s.tint){const T=hexRgb(s.tint).map(v=>v/255),a=s.tintA||0;out=out.map((v,i)=>v+(T[i]-v)*a);}
  return out.map(v=>Math.round(Math.max(0,Math.min(1,v))*255));
}
const shiftHex=(c,s)=>s?'#'+shiftRgb(hexRgb(c),s).map(v=>v.toString(16).padStart(2,'0')).join(''):c;

function phaseAt(hour){
  let i=0; while(i<PHASE_KEYS.length-2&&hour>=PHASE_KEYS[i+1][0]) i++;
  const [h0,n0]=PHASE_KEYS[i],[h1,n1]=PHASE_KEYS[i+1],t=h1>h0?Math.min(1,Math.max(0,(hour-h0)/(h1-h0))):0;
  const a=PHASES[n0],b=PHASES[n1];
  return {hour,name:t<.5?n0:n1,word:PHASE_WORD[t<.5?n0:n1],
    sky:mixHex(a.sky,b.sky,t),amb:lerp(a.amb,b.amb,t),tint:mixHex(a.tint,b.tint,t),
    sun:mixHex(a.sun,b.sun,t),sunA:lerp(a.sunA,b.sunA,t),lamps:lerp(a.lamps,b.lamps,t)};
}

export function makeLook(o){
  const {g,W,H,ROOMS,RM,CORS,TC,REDUCED,light,dark}=o, LAST_ROW=o.LAST_ROW;
  const UNDER=!!o.under;                              // a basement floor (#71): no windows, cooler or vacuum
  const ROOF=o.roof!==false;                          // the top floor: the snow on the roof in December
  const P=(x,y,w,h,c)=>{g.fillStyle=c;g.fillRect(Math.round(x),Math.round(y),w,h);};
  const mk=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c;};

  /* ---------------- time of day ---------------- */
  function clockNow(){                               // window.STUDIO_DATE previews a day, e.g. '2027-01-01T00:05'
    const d=window.STUDIO_DATE?new Date(window.STUDIO_DATE):new Date();
    return isNaN(d)?new Date():d;
  }
  function clockHour(d){
    const o=window.STUDIO_HOUR;
    if(typeof o==='number'&&isFinite(o)) return ((o%24)+24)%24;
    return d.getHours()+d.getMinutes()/60+d.getSeconds()/3600;
  }
  // the calendar: December decorations, party hats on New Year's Eve, fireworks for the first half hour of the year
  function seasonAt(d,hour){
    const m=d.getMonth(),day=d.getDate();
    return {december:m===11||(m===0&&day<=6),
      party:(m===11&&day===31&&hour>=20)||(m===0&&day===1&&hour<2),
      fireworks:m===0&&day===1&&hour<.5,year:m===0?d.getFullYear():d.getFullYear()+1};
  }
  let now0=clockNow(),ph=phaseAt(clockHour(now0)),season=seasonAt(now0,ph.hour),phClock=Date.now();

  /* ---------------- floors and corridors: painted once (again when the dashboard theme changes) ---------------- */
  let floorCv=null,look=lookNow(),shift=LOOK_SHIFT[look]||null,wallMemo=new Map();
  const wallCol=c=>{if(!shift)return c;let o=wallMemo.get(c);if(!o){o=shiftHex(c,shift.wall);wallMemo.set(c,o);}return o;};
  function followTheme(){
    const l=lookNow(); if(l===look) return;
    look=l; shift=LOOK_SHIFT[l]||null; wallMemo=new Map(); floorCv=null;
  }
  function paintFloors(){
    const cv=mk(),c=cv.getContext('2d');
    const F=(x,y,w,h,col)=>{c.fillStyle=col;c.fillRect(x,y,w,h);};
    let s=1;const R=()=>(s=(s*16807)%2147483647)/2147483647;
    if(!shift) F(0,0,W,H,'#2a2420');               // with a theme the frame goes in last, under everything (below)
    // corridors: warm tiles, a little worn, with a darker edge where they meet the walls
    const hall=(x,y,w,h)=>{
      F(x,y,w,h,'#cfc2a8');
      for(let yy=y;yy<y+h;yy+=8)for(let xx=x;xx<x+w;xx+=8)if(((xx-x)/8+(yy-y)/8)%2===0)F(xx,yy,Math.min(8,x+w-xx),Math.min(8,y+h-yy),'#d6c9b0');
      for(let i=0;i<w*h/22;i++)F(x+Math.floor(R()*w),y+Math.floor(R()*h),1,1,R()<.5?'rgba(120,100,70,.10)':'rgba(255,255,255,.10)');
    };
    CORS.forEach(cy=>{hall(0,cy-10,W,20);F(0,cy-10,W,1,'rgba(0,0,0,.12)');F(0,cy+9,W,1,'rgba(0,0,0,.08)');});
    if(CORS.length>1){                                // the hall that joins the corridors at the left end
      hall(0,CORS[0]+10,16,CORS[CORS.length-1]-CORS[0]-20);
      F(15,CORS[0]+10,1,CORS[CORS.length-1]-CORS[0]-20,'rgba(0,0,0,.10)');
    }
    ROOMS.forEach(r=>{
      s=7+(r.x*31+r.y*17)%9973;
      const f=ROOM_FLOOR[r.id]||{kind:'check',c:['#efe4cf','#e4d6bb']},[a,b]=f.c,{x,y,w,h}=r;
      c.save();c.beginPath();c.rect(x,y,w,h);c.clip();
      if(f.kind==='check'){
        for(let yy=0;yy<h;yy+=8)for(let xx=0;xx<w;xx+=8)F(x+xx,y+yy,8,8,((xx+yy)/8)%2?b:a);
        for(let i=0;i<w*h/40;i++)F(x+Math.floor(R()*w),y+Math.floor(R()*h),1,1,'rgba(0,0,0,.035)');
      }else if(f.kind==='wood'){
        // planks 6 tall, 18-30 long, staggered, with a seam and a little grain
        for(let yy=0;yy<h;yy+=6){
          let xx=-Math.floor(R()*20);
          while(xx<w){const L=18+Math.floor(R()*12),col=R()<.5?a:b;
            F(x+xx,y+yy,L,6,col);F(x+xx,y+yy+5,L,1,dark(col,.14));F(x+xx+L-1,y+yy,1,5,dark(col,.18));
            for(let k=0;k<3;k++)F(x+xx+2+Math.floor(R()*(L-4)),y+yy+1+Math.floor(R()*3),3,1,light(col,.08));
            xx+=L;}
        }
      }else if(f.kind==='carpet'){
        F(x,y,w,h,a);
        for(let i=0;i<w*h/5;i++)F(x+Math.floor(R()*w),y+Math.floor(R()*h),1,1,R()<.5?b:(R()<.5?dark(a,.08):light(a,.06)));
        if(f.border){F(x+4,y+10,w-8,1,f.border);F(x+4,y+h-5,w-8,1,f.border);F(x+4,y+10,1,h-15,f.border);F(x+w-5,y+10,1,h-15,f.border);}
      }else if(f.kind==='tile'){
        const S=f.size||8;F(x,y,w,h,f.grout);
        for(let yy=0;yy<h;yy+=S)for(let xx=0;xx<w;xx+=S){F(x+xx,y+yy,S-1,S-1,((xx+yy)/S)%2?b:a);F(x+xx,y+yy,S-1,1,'rgba(255,255,255,.18)');}
      }else if(f.kind==='parquet'){
        // herringbone: little 8x4 blocks, turned every other one
        for(let yy=0;yy<h;yy+=4)for(let xx=0;xx<w;xx+=8){
          const turn=((xx/8)+(yy/4))%2,col=turn?a:b,ox=(yy/4)%2?4:0;
          F(x+xx-ox,y+yy,8,4,col);F(x+xx-ox,y+yy+3,8,1,dark(col,.08));F(x+xx-ox+(turn?7:0),y+yy,1,3,dark(col,.12));
        }
      }else if(f.kind==='plywood'){
        // big sheets with screw dots and a long grain
        for(let yy=0;yy<h;yy+=24)for(let xx=-((yy/24)%2)*16;xx<w;xx+=32){
          const col=R()<.5?a:b;F(x+xx,y+yy,32,24,col);F(x+xx,y+yy+23,32,1,dark(col,.2));F(x+xx+31,y+yy,1,24,dark(col,.2));
          for(let k=0;k<5;k++)F(x+xx+2+Math.floor(R()*26),y+yy+3+k*4,8+Math.floor(R()*14),1,dark(col,.06));
          [[2,2],[29,2],[2,21],[29,21]].forEach(([dx,dy])=>F(x+xx+dx,y+yy+dy,1,1,dark(col,.35)));
        }
        for(let i=0;i<14;i++)F(x+Math.floor(R()*w),y+30+Math.floor(R()*(h-36)),1,1,'#f3e3c0');   // sawdust
      }else if(f.kind==='stage'){
        // dark stage boards with nail heads
        for(let yy=0;yy<h;yy+=5){
          let xx=-Math.floor(R()*30);
          while(xx<w){const L=30+Math.floor(R()*24),col=R()<.5?a:b;
            F(x+xx,y+yy,L,5,col);F(x+xx,y+yy+4,L,1,dark(col,.25));F(x+xx+L-1,y+yy,1,4,dark(col,.3));
            F(x+xx+2,y+yy+2,1,1,'rgba(255,255,255,.18)');F(x+xx+L-3,y+yy+2,1,1,'rgba(255,255,255,.18)');
            xx+=L;}
        }
      }else if(f.kind==='concrete'){
        F(x,y,w,h,a);
        for(let i=0;i<w*h/4;i++)F(x+Math.floor(R()*w),y+Math.floor(R()*h),1,1,R()<.5?b:(R()<.7?dark(a,.06):light(a,.08)));
        for(let xx=30;xx<w;xx+=45)F(x+xx,y,1,h,dark(a,.12));
        F(x,y+56,w,1,dark(a,.12));
        let cx=x+60+Math.floor(R()*40),cy=y+30;                                  // one hairline crack
        for(let k=0;k<18;k++){F(cx,cy,1,1,dark(a,.25));cx+=R()<.5?1:0;cy+=1;}
      }else if(f.kind==='turf'){
        for(let yy=0;yy<h;yy+=16)for(let xx=0;xx<w;xx+=16){
          const col=((xx+yy)/16)%2?b:a,vert=((xx+yy)/16)%2;
          F(x+xx,y+yy,16,16,col);
          for(let k=1;k<16;k+=3)vert?F(x+xx+k,y+yy,1,16,dark(col,.05)):F(x+xx,y+yy+k,16,1,dark(col,.05));
          F(x+xx,y+yy,16,1,'rgba(0,0,0,.06)');F(x+xx,y+yy,1,16,'rgba(0,0,0,.06)');
        }
      }
      c.restore();
    });
    if(shift){                                        // the theme: every floor pixel through its shift, once
      const im=c.getImageData(0,0,W,H),d=im.data,memo=new Map();
      for(let i=0;i<d.length;i+=4){
        if(!d[i+3]) continue;
        const k=(d[i]<<16)|(d[i+1]<<8)|d[i+2];
        let o=memo.get(k); if(!o){o=shiftRgb([d[i],d[i+1],d[i+2]],shift.floor);memo.set(k,o);}
        d[i]=o[0];d[i+1]=o[1];d[i+2]=o[2];
      }
      c.putImageData(im,0,0);
      c.globalCompositeOperation='destination-over';F(0,0,W,H,shift.frame);c.globalCompositeOperation='source-over';
    }
    floorCv=cv;
  }
  function background(){
    if(!floorCv) paintFloors();
    g.drawImage(floorCv,0,0,W,H);
  }

  /* ---------------- doors ---------------- */
  // A room in rows 1-2 has a door at the top and at the bottom; row 0 only at the bottom, the last row only at
  // the top (the same gaps walls() leaves). A door opens when anyone walks up to it and closes behind them.
  const doors=[];
  ROOMS.forEach(r=>{
    const style=DOOR_STYLE[r.id]||'wood';
    if(r.row>0) doors.push({r,side:'top',x:r.dx,y:r.y+1,k:0,want:0,style});
    if(r.row<LAST_ROW) doors.push({r,side:'bottom',x:r.dx,y:r.y+r.h-1,k:0,want:0,style});
  });
  function updateDoors(dt,people,onOpen){
    doors.forEach(d=>{
      const near=people.some(p=>Math.abs(p.x-d.x)<11&&Math.abs(p.y-d.y)<15);
      if(near&&!d.want&&onOpen) onOpen(d.style);
      d.want=near?1:0;
      if(REDUCED){d.k=d.want;return;}
      const v=dt*(d.want?6:3);                 // they open quickly and close a little slower
      d.k=d.want?Math.min(1,d.k+v):Math.max(0,d.k-v);
    });
  }
  const ease=k=>k<.5?2*k*k:1-Math.pow(-2*k+2,2)/2;
  function leafLine(hx,hy,len,ang,col,edge){       // a swinging leaf seen from above: a 2 px line from the hinge
    for(let i=0;i<=len;i++){const px=hx+Math.cos(ang)*i,py=hy+Math.sin(ang)*i;P(px,py,2,2,i===len?edge:col);}
  }
  function doorTop(d){                              // in the far wall, seen face on
    const {x}=d,y=d.r.y,k=ease(d.k),frame='#3a2f28';
    P(x-7,y,14,8,'#a99a7e');P(x-7,y,14,2,'#8f8169');                         // the corridor through the doorway
    if(d.style==='glass'){
      const o=Math.round(k*6);
      g.save();g.beginPath();g.rect(x-7,y,14,8);g.clip();
      [[x-7-o,1],[x+o,-1]].forEach(([px])=>{P(px,y,7,8,'rgba(190,232,255,.62)');P(px,y,7,1,'#e8f8ff');P(px+2,y+2,1,3,'rgba(255,255,255,.7)');P(px+(px<x?6:0),y,1,8,'#8b95a5');});
      g.restore();
    }else{
      const col=DOOR_WOOD[d.style]||DOOR_WOOD.wood,lw=Math.round(14*Math.cos(k*Math.PI/2));
      if(lw>0){
        P(x-7,y,lw,8,col);P(x-7,y,lw,1,light(col,.25));
        if(lw>5){P(x-5,y+2,lw-4,2,dark(col,.12));P(x-5,y+5,lw-4,2,dark(col,.12));}
        if(d.style==='padded')for(let i=1;i<lw-1;i+=3)P(x-7+i,y+4,1,1,'#c9a443');
        if(lw>3)P(x-7+lw-2,y+4,1,1,'#ffd23f');
        P(x-7+lw,y,1,8,dark(col,.35));                                          // the edge as it swings
      }
    }
    P(x-8,y,1,8,frame);P(x+7,y,1,8,frame);
  }
  function doorBottom(d){                           // in the near wall, seen from above: the leaf swings into the room
    const {x}=d,y=d.r.y+d.r.h-2,k=ease(d.k);
    P(x-7,y,14,2,'#a98d68');                                                   // the threshold
    if(d.style==='glass'){
      const o=Math.round(k*6);
      g.save();g.beginPath();g.rect(x-7,y-1,14,4);g.clip();
      P(x-7-o,y,7,2,'rgba(170,220,250,.85)');P(x+o,y,7,2,'rgba(170,220,250,.85)');
      P(x-7-o,y,7,1,'#e8f8ff');P(x+o,y,7,1,'#e8f8ff');
      g.restore();
    }else if(d.style==='double'){
      const a=k*Math.PI/2,col=DOOR_WOOD.double;
      leafLine(x-7,y,7,-a,col,'#ffd23f');leafLine(x+6,y,7,Math.PI+a,col,'#ffd23f');
    }else{
      const col=DOOR_WOOD[d.style]||DOOR_WOOD.wood;
      leafLine(x-7,y,13,-k*Math.PI/2,col,dark(col,.35));
    }
    P(x-8,y-1,1,3,'#3a2f28');P(x+7,y-1,1,3,'#3a2f28');
  }
  function mats(){                                  // a mat outside every door, in the team's colour
    doors.forEach(d=>{
      const r=d.r,col=TC[r.id]||'#8b95a5',my=d.side==='top'?r.y-4:r.y+r.h+1;
      P(d.x-6,my,12,3,'#6b5a48');P(d.x-5,my+1,10,1,col);
    });
  }

  /* ---------------- walls: a cap, a face with panels, a baseboard, and a shadow on the floor ---------------- */
  function windowsFor(r){
    if(r.row!==0||UNDER) return [];
    return [r.x+44,r.x+70];
  }
  function walls(r){
    const {x,y,w,h}=r,wall=wallCol(r.wall),cap=wallCol('#3a2f28');
    // the face of the far wall (6 px), with panel seams, foam in the voice booth
    P(x,y+2,w,6,wall);P(x,y+2,w,1,light(wall,.16));
    if(r.id==='sound') for(let i=0;i<w;i+=3)for(let j=0;j<6;j+=2)P(x+i+(j%4?1:0),y+2+j,1,1,dark(wall,.25));
    else for(let i=12;i<w;i+=12)P(x+i,y+3,1,4,dark(wall,.12));
    P(x,y+7,w,1,dark(wall,.32));
    P(x,y+8,w,2,'rgba(0,0,0,.14)');P(x,y+10,w,1,'rgba(0,0,0,.06)');
    // windows in the outside wall show the real sky
    windowsFor(r).forEach(wx=>{
      P(wx-1,y+2,13,6,'#efe9dc');P(wx,y+3,11,4,ph.sky);
      if(ph.amb>.3){const t=Math.floor(Date.now()/900);[[2,1],[7,2],[9,0]].forEach(([sx,sy],i)=>{if(REDUCED||(t+i+wx)%3)P(wx+sx,y+3+sy,1,1,'#fff7d6');});}
      else P(wx+1,y+3,3,1,'rgba(255,255,255,.55)');
      if(season.december){                            // snow drifting past the window
        const t=REDUCED?0:Date.now()/1000;
        for(let i=0;i<4;i++){const fx=(i*3+Math.floor(t*1.3+i*.7))%11,fy=Math.floor(t*2.2+i*1.7)%4;P(wx+fx,y+3+fy,1,1,'#ffffff');}
        P(wx,y+6,11,1,'#f4f8ff');                     // and a little settled on the sill
      }
      P(wx+5,y+3,1,4,'#efe9dc');
    });
    if(r===BEACON.r){P(BEACON.x-1,BEACON.y+4,7,2,'#3a2f28');P(BEACON.x,BEACON.y+1,5,3,env.alarm?'#c0392b':'#6b3a34');P(BEACON.x+1,BEACON.y+1,1,1,'rgba(255,255,255,.4)');}
    // the side walls, with a little light catching the edge
    P(x,y,2,h,cap);P(x+w-2,y,2,h,cap);P(x+2,y+10,1,h-12,'rgba(0,0,0,.07)');
    const gap=yy=>{P(x,yy,r.dx-7-x,2,cap);P(r.dx+7,yy,x+w-r.dx-7,2,cap);};
    if(r.row===0) P(x,y,w,2,cap); else gap(y);
    if(r.row===LAST_ROW) P(x,y+h-2,w,2,cap); else gap(y+h-2);
    P(x+2,y+h-3,w-4,1,'rgba(255,255,255,.05)');
    doors.forEach(d=>{if(d.r===r)(d.side==='top'?doorTop:doorBottom)(d);});
    const e=emergency(r);P(e.x,e.y,5,2,'#59616e');P(e.x+1,e.y,1,1,'#8b95a5');P(e.x+3,e.y,1,1,'#8b95a5');
  }

  /* ---------------- shadows, chairs, mugs, plants ---------------- */
  const shadow=(x,y,w,a=.18)=>{P(x,y,w,2,`rgba(0,0,0,${a})`);P(x+1,y+2,w-2,1,`rgba(0,0,0,${a/2})`);};
  function chair(seat){
    const x=Math.round(seat.x),y=Math.round(seat.y);
    P(x-5,y,10,2,'rgba(0,0,0,.16)');
    P(x-4,y-7,9,5,'#3c4350');P(x-4,y-7,9,1,'#59616e');
    P(x-4,y-2,9,2,'#2a2f38');P(x-4,y-2,9,1,'#4b5563');                     // the back of the chair
  }
  function mug(d,on,T){
    const h=(d.x*7+d.y*13)%5; if(h>1) return;        // about two desks in five have a mug
    const mx=d.x+d.w-4,my=d.y+7;
    P(mx,my,3,3,h?'#f3ede0':'#e8604c');P(mx+3,my+1,1,1,h?'#d8d2c4':'#b84a3a');P(mx,my,3,1,'#5a3a22');
    if(on&&!REDUCED){for(let i=0;i<2;i++){const k=(T*.5+i*.5+d.x*.01)%1;
      P(mx+1+Math.round(Math.sin(k*TAU+i)*1),my-2-Math.round(k*6),1,1,`rgba(255,255,255,${(.55*(1-k)).toFixed(2)})`);}}
  }
  function plantSway(x,T){return REDUCED?0:Math.round(Math.sin(T*1.1+x*.37)*.7);}

  /* ---------------- each room's own touch ---------------- */
  function identity(r,lit,T,rendering){
    const {x,y,w}=r;
    if(r.id==='rndv'){                               // Sets lab: a pegboard of tools
      P(x+6,y+11,w-12,11,'#c9a36a');P(x+6,y+11,w-12,1,'#e3c38a');
      for(let i=x+9;i<x+w-8;i+=4)for(let j=y+13;j<y+21;j+=3)P(i,j,1,1,'#8b6b3a');
      P(x+12,y+13,2,6,'#8b5a2b');P(x+10,y+13,6,2,'#8b95a5');                     // hammer
      P(x+22,y+14,9,4,'#c9c4b8');for(let i=0;i<9;i+=2)P(x+22+i,y+18,1,1,'#8b95a5');P(x+31,y+14,3,3,'#c94f3d'); // saw
      P(x+40,y+14,5,5,'#ffcf5a');P(x+41,y+15,3,3,'#3a2f28');                     // tape measure
      P(x+52,y+13,1,7,'#59616e');P(x+51,y+13,3,2,'#e8604c');                     // screwdriver
      P(x+60,y+13,10,6,'#3f8efc');P(x+61,y+14,8,2,'#7fd0ff');                    // a set plan pinned up
      P(x+76,y+13,2,7,'#20b39a');P(x+80,y+13,2,7,'#e0b040');P(x+84,y+13,2,7,'#d65aa0');  // paint brushes
      P(x+94,y+13,12,7,'#fbf8f0');P(x+95,y+14,4,3,'#c8e6a0');P(x+100,y+15,5,4,'#bfe6ff'); // set sketch
      P(x+112,y+14,8,6,'#59616e');P(x+113,y+15,6,1,'#8b95a5');                   // a drill
    }
    if(r.id==='mach'){                               // Machine room: two server racks; their lights blink faster
      for(let k=0;k<2;k++){                          // while Blender renders, and idle slowly otherwise
        const rx=x+w-24+k*11,ry=y+30;
        shadow(rx-1,ry+42,10);
        P(rx,ry,9,42,'#22262d');P(rx,ry,9,1,'#4b5563');P(rx+8,ry,1,42,'#15181d');
        for(let i=0;i<8;i++){P(rx+1,ry+2+i*5,7,4,'#333a45');P(rx+5,ry+3+i*5,2,2,'#262b33');
          const rate=rendering?7:1.1,on=REDUCED?rendering||i%3===0:((Math.floor(T*rate)+i*3+k*5)%5)!==0;
          P(rx+2,ry+3+i*5,1,1,on?'#6ee36e':'#2d4a2d');P(rx+3,ry+4+i*5,1,1,on&&(i+k)%2?'#ffc247':'#4a3d20');}
      }
    }
    if(r.id==='rvc'){                                // Cast: bulbs round the mirror, lit while the room works
      for(let i=0;i<5;i++){const by=y+57+i*6;P(x+w-10,by,2,2,lit?'#fff3b0':'#8a8270');}
    }
    if(r.id==='rvv'){                                // Staging: tape marks where the actors stand
      const mark=(mx,my,c)=>{for(let i=-2;i<=2;i++){P(mx+i,my+i,1,1,c);P(mx+i,my-i,1,1,c);}};
      mark(r.dx-12,y+64,'#ffcf5a');mark(r.dx+12,y+64,'#7fd0ff');mark(r.dx,y+80,'#f3ede0');
      P(r.dx-20,y+92,40,1,'rgba(255,207,90,.5)');
    }
    if(r.id==='ceo'){                                // the certificate wall: a frame per first step, in a row
      rewards.certs.forEach((c,i)=>{const {cx,cy}=certAt(x,y,i);
        P(cx,cy,6,5,c.done?'#c9a443':'rgba(0,0,0,.22)');
        if(c.done){P(cx+1,cy+1,4,3,'#f6ecd2');P(cx+2,cy+2,2,1,'#b0a080');if(c.new)sparkle(cx+3,cy+2,T,20+i);}
        else P(cx+1,cy+1,4,3,'rgba(255,255,255,.06)');
      });
    }
    if(r.id==='ceo'){                                // the trophy shelf (Golden Lantern fills it)
      const sx=x+26,sy=y+16,n=SHELF;               // 7 spots, 9 px apart (the 7th is the challenges trophy)
      P(sx,sy,64,2,'#7a5a3a');P(sx,sy+2,64,1,'#5a3f26');
      for(let i=0;i<n;i++){
        const tx=sx+2+i*SHELF_GAP,t=rewards.trophies[i];
        if(t){trophy(tx,sy-6,T,i,t.metal);if(t.new)sparkle(tx+3,sy-3,T,i);}
        else{P(tx,sy-1,6,1,'rgba(255,255,255,.14)');P(tx+2,sy-5,2,4,'rgba(255,255,255,.07)');}
      }
    }
    if(r.id==='meet'&&season.december){              // the tree (its lights are drawn on top, in front())
      const {x:tx,y:by}=treeAt();
      shadow(tx-6,by,13,.22);
      P(tx-1,by-3,3,3,'#6b4320');
      for(let i=0;i<4;i++){const hw=6-i*1.4,ty=by-7-i*5;P(tx-hw,ty,hw*2+1,5,i%2?'#2f7d3a':'#2a6f34');P(tx-hw,ty,hw*2+1,1,'#3f9a4a');}
      P(tx-1,by-29,3,3,'#ffd23f');P(tx,by-30,1,1,'#fff3b0');
      P(tx+5,by-4,5,4,'#e8604c');P(tx+7,by-4,1,4,'#ffd23f');P(tx+5,by-3,5,1,'#ffd23f');
      P(tx-10,by-3,4,3,'#3f8efc');P(tx-8,by-3,1,3,'#f3ede0');
    }
    if(r.id==='grow'){                               // the plaque for the best-retention video
      const px=x+56,py=y+12,pl=rewards.plaque,rim=!pl?'#6b5a48':pl.gold?'#e0b64a':'#9a8a6a';
      P(px,py,11,9,rim);P(px+1,py+1,9,7,pl?'#3a2a12':'#4a3d30');
      if(pl){P(px+3,py+3,5,1,pl.gold?'#ffcf6a':'#d8c8a0');P(px+3,py+5,4,1,pl.gold?'#c9a443':'#a89878');
        if(pl.new)sparkle(px+5,py+4,T,7);}
      rewards.medals.forEach((m,i)=>{                // hook mastery (#30): a medal per hook type, under the plaque
        const [c,d,hi]=METAL[m.metal]||METAL.bronze,mx=medalAt(x,y,i);
        P(mx+1,y+22,1,2,'#c0392b');P(mx+3,y+22,1,2,'#3f8efc');
        P(mx,y+24,5,4,c);P(mx+1,y+23,3,1,c);P(mx+1,y+28,3,1,d);P(mx+1,y+24,1,2,hi);
        if(m.new)sparkle(mx+2,y+26,T,11+i);
      });
    }
  }
  const METAL={bronze:['#d08a4a','#8a5528','#f2c08f'],silver:['#d6dde6','#8b95a5','#ffffff'],gold:['#ffcf6a','#b8862a','#fff3b0']};
  function trophy(x,y,T,i,metal){
    const [c,d,hi]=METAL[metal]||METAL.gold;
    P(x,y,6,3,c);P(x-1,y,1,2,c);P(x+6,y,1,2,c);P(x+2,y+3,2,1,d);P(x+1,y+4,4,1,d);P(x+1,y,1,2,hi);
    if(!REDUCED&&Math.floor(T*.7+i*1.3)%6===0)P(x+4,y-1,1,1,'#ffffff');           // a glint now and then
  }
  // A new piece (an unlock not celebrated yet) twinkles for a while after the office first shows it. Not with
  // reduced motion: the Office chatter line says it instead.
  let sparkUntil=0;
  function sparkle(cx,cy,T,seed){
    if(REDUCED||Date.now()>sparkUntil) return;
    for(let k=0;k<4;k++){
      const a=T*2.2+seed*1.7+k*TAU/4,r=5+Math.sin(T*3+k)*1.5,on=Math.floor(T*6+k+seed)%3!==0;
      if(on){const sx=cx+Math.cos(a)*r,sy=cy+Math.sin(a)*r*.7;P(sx,sy,1,1,'#fff3b0');if(k%2)P(sx-1,sy,3,1,'rgba(255,243,176,.45)');}
    }
  }

  /* ---------------- Golden Lantern hooks: a bracket by every room's door, and its lantern once earned ---------------- */
  // setRewards takes progress.py's rewards ({trophies:[{metal,what,new}], lanterns:[{room,what,new}], plaque:{gold,
  // what,new}|null, certificates:[{key,what,done,new}] (the first steps, framed on your office wall)}) or the short preview form ({lanterns:['rvv'], trophies:3, plaque:true}). sparkleFor(ms) makes the
  // new pieces twinkle; rewardHits() gives each piece's box (office pixels) and what it was for, for the tooltips.
  let rewards={lanterns:new Map(),trophies:[],plaque:null,certs:[],medals:[]};
  const medalAt=(x,y,i)=>x+56+i*7;                       // Growth room pixels of hook medal i (y+22 to y+29)
  const SHELF=7,SHELF_GAP=9;                             // trophy spots on your office shelf, and how far apart
  const certAt=(x,y,i)=>({cx:x+27+i*7,cy:y+21});         // office pixels of certificate i: a row under the shelf
  function setRewards(rw){
    rw=rw||{};
    const certs=(Array.isArray(rw.certificates)?rw.certificates:[]).slice(0,9);
    const L=new Map();
    (rw.lanterns||[]).forEach(l=>{const o=typeof l==='string'?{room:l,what:'a golden lantern'}:l;if(o&&RM[o.room])L.set(o.room,o);});
    let tr=rw.trophies;
    if(typeof tr==='number') tr=Array.from({length:Math.max(0,Math.min(SHELF,tr|0))},(_,i)=>({metal:'gold',what:'trophy '+(i+1)}));
    let pl=rw.plaque===true?{gold:true,what:'the best-retention plaque'}:rw.plaque||null;
    let md=rw.medals;                                   // preview form: medals:['gold','bronze']
    md=(Array.isArray(md)?md:[]).map((m,i)=>typeof m==='string'?{hook:'hook '+(i+1),metal:m,what:m+' hook medal'}:m).slice(0,2);
    rewards={lanterns:L,trophies:(Array.isArray(tr)?tr:[]).slice(0,SHELF),plaque:pl,certs,medals:md};
  }
  function sparkleFor(ms){sparkUntil=Date.now()+ms;}
  function rewardHits(){
    const out=[],ceo=RM.ceo,grow=RM.grow;
    if(ceo) rewards.trophies.forEach((t,i)=>out.push({x:ceo.x+26+2+i*SHELF_GAP-1,y:ceo.y+16-7,w:8,h:7,kind:'trophy',piece:t}));
    if(ceo) rewards.certs.forEach((c,i)=>{const {cx,cy}=certAt(ceo.x,ceo.y,i);
      out.push({x:cx,y:cy,w:6,h:5,kind:'cert',piece:Object.assign({},c,{what:c.done?c.what+': done':c.what+': not yet'})});});
    if(grow&&rewards.plaque) out.push({x:grow.x+56,y:grow.y+12,w:11,h:9,kind:'plaque',piece:rewards.plaque});
    if(grow) rewards.medals.forEach((m,i)=>out.push({x:medalAt(grow.x,grow.y,i),y:grow.y+22,w:5,h:7,kind:'medal',piece:m}));
    rewards.lanterns.forEach((l,id)=>{const s=lanternSpot(RM[id]),ly=s.up?s.y-10:s.y+3;
      out.push({x:s.x-3,y:ly-2,w:7,h:10,kind:'lantern',piece:l,room:RM[id]});});
    return out;
  }
  function lanternSpot(r){
    const lx=r.dx+13;
    return r.row===LAST_ROW?{x:lx,y:r.y,up:true}:{x:lx,y:r.y+r.h,up:false};
  }
  function lanterns(T){
    const pv=window.STUDIO_REWARDS; if(pv&&pv!==lanterns._pv){lanterns._pv=pv;setRewards(pv);}
    ROOMS.forEach(r=>{
      const s=lanternSpot(r),brass='#a8823a';
      if(s.up){P(s.x-2,s.y-2,5,1,brass);P(s.x,s.y-2,1,2,brass);}
      else{P(s.x-2,s.y+1,5,1,brass);P(s.x,s.y,1,2,brass);}
      const l=rewards.lanterns.get(r.id); if(!l) return;
      const ly=s.up?s.y-10:s.y+3,fl=REDUCED?0:Math.floor(T*5+r.x)%3;
      P(s.x-1,ly-1,3,1,'#6b4a1a');P(s.x,ly-2,1,1,'#6b4a1a');
      P(s.x-2,ly,5,6,'#b8862a');P(s.x-1,ly+1,3,4,'#ffcf6a');P(s.x,ly+2,1,2,fl?'#fff3b0':'#ffe08a');
      P(s.x-2,ly+6,5,1,'#6b4a1a');
      if(l.new) sparkle(s.x,ly+3,T,r.x);
    });
  }

  /* ---------------- small things that move ---------------- */
  const COOLER={x:W-26,y:CORS[0]-9};
  function snowRoof(){                              // December: snow along the roof edge, and icicles over the top rooms
    P(0,0,W,3,'#eef4ff');
    for(let x=0;x<W;x+=7)P(x+2,0,3,1,'#ffffff');
    for(let x=9;x<W;x+=13){const L=2+((x*7)%3);P(x,3,1,L,'rgba(220,236,255,.9)');P(x,3+L,1,1,'rgba(220,236,255,.5)');}
  }
  function ambientBack(T){                          // drawn under the people
    if(UNDER) return;                                // the basement has no cooler or robot vacuum
    if(season.december&&ROOF) snowRoof();
    // the water cooler at the end of the top corridor, with a bubble now and then
    const {x,y}=COOLER;
    shadow(x-1,y+14,8,.2);
    P(x,y+6,6,8,'#e9ecef');P(x,y+6,6,1,'#ffffff');P(x+1,y+9,1,1,'#3f8efc');P(x+4,y+9,1,1,'#e8604c');
    P(x+1,y,4,6,'rgba(127,208,255,.75)');P(x+1,y,4,1,'#bfe6ff');
    if(!REDUCED){const k=(T*.35)%1;if(k<.5)P(x+2+(Math.floor(T*3)%2),y+5-Math.round(k*10),1,1,'#ffffff');}
    // after hours, a little robot vacuum does the floor's bottom corridor
    if(ph.amb>.32){
      const cy=CORS[CORS.length-1],span=W-60,t=REDUCED?0:(T*9)%(span*2),vx=20+(t<span?t:span*2-t);
      P(vx-4,cy+3,9,4,'#59616e');P(vx-3,cy+2,7,1,'#8b95a5');P(vx-1,cy+3,3,1,'#2b2f36');
      P(vx+(t<span?3:-4),cy+4,1,1,REDUCED||Math.floor(T*2)%2?'#6ee36e':'#2d4a2d');
    }
  }
  function sunShafts(){                              // the shapes light falls in from the windows
    const out=[];
    if(ph.sunA<.02) return out;
    const lean=Math.round((ph.hour-12)*1.6);
    ROOMS.forEach(r=>windowsFor(r).forEach(wx=>{
      const y0=r.y+8,y1=r.y+Math.min(r.h-4,58);
      out.push({r,pts:[[wx,y0],[wx+11,y0],[wx+11+lean+5,y1],[wx+lean-5,y1]]});
    }));
    return out;
  }
  function motes(T){                                 // dust drifting in the sunlight (daytime only)
    if(REDUCED||ph.sunA<.08||ph.amb>.2) return;
    sunShafts().forEach((s,i)=>{
      for(let k=0;k<3;k++){
        const t=(T*.06+k*.33+i*.17)%1,[[ax,ay],,[cx,cy]]=s.pts;
        const px=ax+4+Math.sin(T*.7+k*2+i)*3+(cx-ax-6)*t,py=ay+4+(cy-ay-8)*t;
        P(px,py,1,1,`rgba(255,248,220,${(.7*Math.sin(t*Math.PI)).toFixed(2)})`);
      }
    });
  }

  /* ---------------- the power and the alarm ---------------- */
  // offline = the dashboard server isn't answering (studio.js shows its POWER CUT sign); alarm = the Health page's
  // picture check found new problems in finished videos. When the power comes back, the lights flicker on.
  let env={offline:false,alarm:false},flickUntil=0;
  function setEnv(e){
    if(env.offline&&!e.offline&&!REDUCED) flickUntil=performance.now()+1300;
    env={offline:!!e.offline,alarm:!!e.alarm};
  }
  const FLICK=[1,0,1,1,0,0,1,0,0,0,1,0];            // 1 = still dark, read backwards as the lights come on
  function lightsOut(){
    if(env.offline) return true;
    const t=performance.now(); if(t>=flickUntil) return false;
    return FLICK[Math.floor((flickUntil-t)/110)%FLICK.length]===1;
  }
  const EXITS=CORS.map(cy=>({x:3,y:cy-9}));         // green exit signs at the hall end of each corridor
  const emergency=r=>({x:r.x+5,y:r.y+r.h-3});       // a little emergency lamp set in each room's near wall
  const BEACON=(()=>{const r=RM.study;return r?{r,x:r.x+r.w-20,y:r.y+2}:{r:null,x:0,y:0};})();   // floors without
  const treeAt=()=>{const r=RM.meet;return {x:r.x+8,y:r.y+62};};                                    // them: none
  const TREE=!!RM.meet;

  /* ---------------- lighting ---------------- */
  const dk=mk(),dkc=dk.getContext('2d'),gl=mk(),glc=gl.getContext('2d');
  let lightKey='';
  const QUIET='#0b1026';
  function paintPowerCut(){
    dkc.globalCompositeOperation='source-over';dkc.fillStyle='rgba(4,6,12,.9)';dkc.fillRect(0,0,W,H);
    dkc.globalCompositeOperation='destination-out';
    ROOMS.forEach(r=>{const e=emergency(r);inRoom(dkc,r,()=>blob(dkc,e.x+2,e.y-6,24,'#ffffff',.42));});
    EXITS.forEach(s=>blob(dkc,s.x+5,s.y+2,12,'#ffffff',.5));
    dkc.globalCompositeOperation='source-over';
    ROOMS.forEach(r=>{const e=emergency(r);inRoom(glc,r,()=>blob(glc,e.x+2,e.y-6,18,'#fff2d0',.10));});
    EXITS.forEach(s=>blob(glc,s.x+5,s.y+2,10,'#3dff7a',.22));
  }
  function blob(c,x,y,rad,col,a){
    const gr=c.createRadialGradient(x,y,0,x,y,rad);
    gr.addColorStop(0,rgba(col,a));gr.addColorStop(.55,rgba(col,a*.55));gr.addColorStop(1,rgba(col,0));
    c.fillStyle=gr;c.fillRect(x-rad,y-rad,rad*2,rad*2);
  }
  function inRoom(c,r,fn){c.save();c.beginPath();c.rect(r.x+2,r.y+2,r.w-4,r.h-4);c.clip();fn();c.restore();}
  // st = {lit:Set of room ids, desks:[{x,y,w,on,room}], rendering:bool}
  function paintLights(st){
    const amb=ph.amb,night=ph.lamps;
    dkc.clearRect(0,0,W,H);glc.clearRect(0,0,W,H);
    if(st.out){paintPowerCut();return;}
    // how dark each part is: the night everywhere, and quiet rooms have their lights off
    dkc.globalCompositeOperation='source-over';
    if(amb>0){dkc.fillStyle=rgba(ph.tint,amb*.8);dkc.fillRect(0,0,W,H);}
    ROOMS.forEach(r=>{
      const lit=st.lit.has(r.id);
      dkc.clearRect(r.x,r.y,r.w,r.h);
      dkc.fillStyle=lit?rgba(ph.tint,amb*.55):rgba(QUIET,1-(1-.40)*(1-amb));
      dkc.fillRect(r.x,r.y,r.w,r.h);
    });
    // the lights: holes in the darkness, and a warm glow added on top
    dkc.globalCompositeOperation='destination-out';
    ROOMS.forEach(r=>{
      const lit=st.lit.has(r.id),cx=r.dx,cy=r.y+r.h*.55,rad=Math.max(r.w,r.h)*.62;
      inRoom(dkc,r,()=>{
        if(lit&&amb>0) blob(dkc,cx,cy,rad,'#ffffff',.9);
        st.desks.filter(d=>d.room===r.id&&d.on).forEach(d=>blob(dkc,d.x+d.w/2,d.y+4,lit?12:10,'#ffffff',lit?.5:.75));
        if(r.id==='study'&&night>.2) blob(dkc,r.x+8,r.y+56,16,'#ffffff',.8*night);
        if(r.id==='ceo'&&night>.2) blob(dkc,r.x+r.w-7,r.y+20,16,'#ffffff',.8*night);
        if(r.id==='rvc'&&lit) blob(dkc,r.x+r.w-9,r.y+70,16,'#ffffff',.7);
        if(r.id==='prod'&&st.rendering) blob(dkc,r.x+13,r.y+r.h-22,18,'#ffffff',.7);
      });
    });
    if(night>.2) CORS.forEach(cy=>{for(let x=36;x<W;x+=72)blob(dkc,x,cy,16,'#ffffff',.55*night);});
    ROOMS.forEach(r=>{if(rewards.lanterns.has(r.id)){const s=lanternSpot(r);blob(dkc,s.x,s.up?s.y-7:s.y+6,18,'#ffffff',.85);}});
    if(TREE&&season.december&&amb>.1){const t=treeAt();inRoom(dkc,RM.meet,()=>blob(dkc,t.x,t.y-14,20,'#ffffff',.7));}
    dkc.globalCompositeOperation='source-over';
    if(TREE&&season.december&&amb>.1){const t=treeAt();inRoom(glc,RM.meet,()=>blob(glc,t.x,t.y-14,16,'#ffd9a0',.18));}
    // glow
    ROOMS.forEach(r=>{
      const lit=st.lit.has(r.id);
      inRoom(glc,r,()=>{
        if(lit) blob(glc,r.dx,r.y+r.h*.5,Math.max(r.w,r.h)*.55,'#ffd9a0',.05+.09*night);
        if(r.id==='rvv'&&lit) blob(glc,r.dx,r.y+70,26,'#fff2c0',.16);                // the stage spotlight
        if(r.id==='rvc'&&lit) blob(glc,r.x+r.w-9,r.y+70,12,'#fff3b0',.16);
        st.desks.filter(d=>d.room===r.id&&d.on).forEach(d=>blob(glc,d.x+d.w/2,d.y+3,8,'#7fd0ff',.06+.12*Math.max(night,lit?0:.6)));
        if(r.id==='study'&&night>.2) blob(glc,r.x+8,r.y+54,12,'#ffd23f',.22*night);
        if(r.id==='ceo'&&night>.2) blob(glc,r.x+r.w-7,r.y+18,12,'#ffd23f',.22*night);
        if(r.id==='prod'&&st.rendering) blob(glc,r.x+13,r.y+r.h-22,14,'#7fd0ff',.14);
        // sunlight (or moonlight) through the windows
        sunShafts().filter(s=>s.r===r).forEach(s=>{
          glc.fillStyle=rgba(ph.sun,ph.sunA);glc.beginPath();s.pts.forEach(([px,py],i)=>i?glc.lineTo(px,py):glc.moveTo(px,py));glc.closePath();glc.fill();
        });
      });
    });
    ROOMS.forEach(r=>{if(rewards.lanterns.has(r.id)){const s=lanternSpot(r);blob(glc,s.x,s.up?s.y-7:s.y+6,15,'#ffcf6a',.35);}});
  }
  function lighting(st){
    st.out=lightsOut();
    const key=[Math.round(ph.hour*12),[...st.lit].sort().join(','),st.desks.map(d=>d.on?1:0).join(''),
      st.rendering?1:0,[...rewards.lanterns.keys()].sort().join(','),st.out?1:0,season.december?1:0].join('|');
    if(key!==lightKey){lightKey=key;paintLights(st);}
    g.save();g.imageSmoothingEnabled=false;
    g.drawImage(dk,0,0,W,H);
    g.globalCompositeOperation='lighter';g.drawImage(gl,0,0,W,H);
    g.restore();
  }

  /* ---------------- drawn on top of the lighting: things that give off their own light ---------------- */
  const BULBS=['#ff5a5a','#ffd23f','#6ee36e','#7fd0ff','#d8a7ff'];
  function front(T){
    const out=lightsOut();
    // exit signs are always lit; the emergency lamps only come on in a power cut
    EXITS.forEach(s=>{P(s.x,s.y,10,4,'#123d22');P(s.x+1,s.y+1,8,2,out?'#5dff8f':'#2fbf5c');P(s.x+6,s.y+1,1,2,'#123d22');});
    if(out) ROOMS.forEach(r=>{const e=emergency(r);P(e.x+1,e.y,1,1,'#fff7d6');P(e.x+3,e.y,1,1,'#fff7d6');});
    if(season.december&&!out){
      // string lights along every room's far wall, twinkling slowly
      const step=REDUCED?0:Math.floor(T*1.2);
      ROOMS.forEach(r=>{
        for(let i=0,x=r.x+4;x<r.x+r.w-12;i++,x+=7){
          const sag=(i%2)?1:0;P(x,r.y+2+sag,1,1,'#2a2420');
          if((i+step)%4!==0) P(x,r.y+3+sag,1,1,BULBS[(i+r.row)%BULBS.length]);
        }
      });
      if(TREE){const t=treeAt();                     // and the tree's lights and star
        [[-4,-9],[3,-11],[-2,-15],[2,-19],[-1,-23],[4,-7],[-5,-6]].forEach(([dx,dy],i)=>{
          if(REDUCED||(i+step)%3) P(t.x+dx,t.y+dy,1,1,BULBS[i%BULBS.length]);});
        if(REDUCED||step%2) P(t.x,t.y-30,1,1,'#ffffff');}
    }
    // the Health alarm: a red light turning in the Study
    if(env.alarm&&BEACON.r){
      const {r,x,y}=BEACON,on=REDUCED||Math.floor(T*4)%2===0;
      P(x+1,y+1,3,2,on?'#ff6b5e':'#c0392b');
      g.save();g.beginPath();g.rect(r.x+2,r.y+2,r.w-4,r.h-4);g.clip();g.globalCompositeOperation='lighter';
      if(REDUCED){blob(g,x+2,y+20,40,'#ff3b30',.16);}
      else{
        const a=Math.PI/2+Math.sin(T*2.6)*1.15,L=r.h*1.1,sp=.32,cx=x+2,cy=y+4;
        g.fillStyle='rgba(255,59,48,.16)';g.beginPath();g.moveTo(cx,cy);
        g.lineTo(cx+Math.cos(a-sp)*L,cy+Math.sin(a-sp)*L);g.lineTo(cx+Math.cos(a+sp)*L,cy+Math.sin(a+sp)*L);g.closePath();g.fill();
        blob(g,cx,cy+4,14,'#ff3b30',.3);
      }
      g.restore();
    }
  }
  function overhead(T){                              // above everyone: the New Year banner and the fireworks
    if(season.party) banner();
    if(season.fireworks) fireworks(T);
    celebrations(T);
  }
  function banner(){
    const d=clockNow(),midnight=new Date(season.year,0,1),left=Math.ceil((midnight-d)/60000);
    const txt=left>0?(left>=60?`${Math.floor(left/60)}h ${left%60}m to ${season.year}`:`${left} min to ${season.year}!`):`Happy ${season.year}!`;
    const cy=CORS[0],bw=86,bx=W/2-bw/2,by=cy-8;
    P(bx-2,by-2,1,3,'#8b95a5');P(bx+bw+1,by-2,1,3,'#8b95a5');
    P(bx,by,bw,11,'#7a2e25');P(bx+1,by+1,bw-2,9,'#c94f3d');
    for(let i=0;i<bw;i+=6)P(bx+i,by+11,3,2,BULBS[(i/6)%BULBS.length]);
    const m=g.getTransform();                        // office pixels -> canvas pixels (follows the zoom)
    g.save();g.setTransform(1,0,0,1,0,0);
    g.font=`700 ${Math.round(7*m.a)}px system-ui, -apple-system, "Segoe UI", sans-serif`;
    g.textAlign='center';g.textBaseline='middle';g.fillStyle='#ffe9a8';
    g.fillText(txt,m.a*(W/2)+m.e,m.d*(by+5.5)+m.f,(bw-6)*m.a);
    g.restore();
  }
  // Fireworks for the first half hour of the year: big bursts over the whole office (as if through a glass roof),
  // and each one washes the floors in its colour. With reduced motion, three bursts hold still.
  const FW_COLS=['#ff5a5a','#ffd23f','#6ee36e','#7fd0ff','#d8a7ff','#ff9a76','#ffffff'];
  function fireworks(T){
    const EVERY=.55,LIFE=2.4,now=REDUCED?6.5:T;
    for(let j=0;j<5;j++){
      const k=Math.floor(now/EVERY)-j,t=REDUCED?1.0+j*.25:now-k*EVERY; if(t<0||t>LIFE) continue;
      // k is negative for the first burst or two after the page loads, and a JS % keeps the sign: wrap it up
      const nc=FW_COLS.length,h=((k*2654435761)>>>0)/4294967296,h2=((((k*40503+17)%997)+997)%997)/997;
      const cx=60+h*(W-120),cy=50+h2*(H*.55),col=FW_COLS[((k%nc)+nc)%nc],col2=FW_COLS[(((k+3)%nc)+nc)%nc],R=55+h2*40;
      if(t<.45){                                        // the rocket going up, with a spark trail
        const yy=H-(H-cy)*(t/.45);
        for(let i=0;i<6;i++)P(cx+(i%2),yy+i*4,2,3,`rgba(255,240,200,${(.95-i*.15).toFixed(2)})`);
        continue;
      }
      const e=(t-.45)/(LIFE-.45),rad=R*(1-Math.pow(1-e,2.2)),fade=Math.max(0,1-e*1.05),drop=e*e*22;
      g.save();g.globalCompositeOperation='lighter';
      if(e<.25&&!REDUCED){g.fillStyle=rgba(col,.18*(1-e/.25));g.fillRect(0,0,W,H);}   // the flash on every floor
      blob(g,cx,cy+drop*.5,rad*.75,col,.22*fade);
      g.restore();
      const n=36;
      for(let i=0;i<n;i++){
        const a=i/n*TAU+k,px=cx+Math.cos(a)*rad,py=cy+Math.sin(a)*rad+drop;
        P(px,py,3,3,rgba(i%3?col:col2,fade));P(px+1,py+1,1,1,`rgba(255,255,255,${fade.toFixed(2)})`);
        P(cx+Math.cos(a)*rad*.62,cy+Math.sin(a)*rad*.62+drop*.8,2,2,rgba(col,fade*.7));
        if(e<.6) P(cx+Math.cos(a)*rad*.85,cy+Math.sin(a)*rad*.85+drop*.9,1,1,rgba(col,fade*.5));
      }
    }
  }
  function partyHat(x,hy,seed){                     // New Year's Eve: a paper hat for everyone
    if(!season.party) return;
    const c=BULBS[seed%BULBS.length];
    P(x-3,hy-3,7,2,c);P(x-2,hy-5,5,2,c);P(x-1,hy-7,3,2,c);P(x,hy-9,1,2,c);P(x-1,hy-10,3,1,'#ffffff');
    P(x-3,hy-3,7,1,light(c,.35));
  }

  /* ---------------- little celebrations (#21) ---------------- */
  // celebrate(room, kind, T): 'confetti' falls inside a room for a few seconds (a video marked uploaded, in the
  // Archive); 'bell' rings over a room's sign (a render finished, on the Render floor). studio.js says the line in
  // Office chatter and plays the sound. With reduced motion there's no confetti and the bell hangs still.
  const CONF_LIFE=6,BELL_LIFE=3.2,CONF_COLS=['#ff5a5a','#ffd23f','#6ee36e','#7fd0ff','#d8a7ff','#ff9a76'];
  let parties=[];
  function celebrate(rid,kind,T){
    if(!RM[rid]||(kind==='confetti'&&REDUCED)) return;
    parties=parties.filter(c=>!(c.rid===rid&&c.kind===kind));
    parties.push({rid,kind,t0:T});
  }
  function celebrations(T){
    parties=parties.filter(c=>T-c.t0<(c.kind==='bell'?BELL_LIFE:CONF_LIFE)&&T>=c.t0);
    parties.forEach(c=>{const r=RM[c.rid],t=T-c.t0;if(c.kind==='confetti')confetti(r,t,c.t0);else bell(r,t);});
  }
  function confetti(r,t,seed){
    g.save();g.beginPath();g.rect(r.x+2,r.y+2,r.w-4,r.h-4);g.clip();
    const fade=Math.min(1,(CONF_LIFE-t)/1.2);
    for(let i=0;i<70;i++){
      const h=(((i+1)*2654435761+Math.floor(seed*97))>>>0)/4294967296,h2=((i*40503+17)%997)/997;
      const start=h2*1.6;if(t<start) continue;
      const tt=t-start,fall=tt*(26+h*22),y=r.y-4+fall;if(y>r.y+r.h) continue;
      const x=r.x+4+h*(r.w-8)+Math.sin(tt*(3+h2*3)+i)*4,flip=Math.floor(tt*8+i)%2;
      P(x,y,flip?3:2,flip?2:3,rgba(CONF_COLS[i%CONF_COLS.length],fade));
    }
    g.restore();
  }
  function bell(r,t){
    const swing=REDUCED?0:Math.round(Math.sin(t*14)*2*Math.max(0,1-t/BELL_LIFE)),bx=r.x+r.w-16,by=r.y+5;
    P(bx+3,by-2,1,2,'#6b5a3a');                                         // the bracket it hangs from
    P(bx+swing,by,7,2,'#e0b43c');P(bx-1+swing,by+2,9,3,'#e0b43c');P(bx-2+swing,by+5,11,1,'#b8902a');
    P(bx+1+swing,by,2,3,'#fff0a8');P(bx+3-swing,by+6,2,2,'#7a5e1c');    // a shine, and the clapper
    if(REDUCED?t<1.5:Math.floor(t*6)%2===0){                            // the ring lines either side
      P(bx-5,by+1,1,3,'#fff3b0');P(bx-7,by,1,5,'rgba(255,243,176,.6)');
      P(bx+11,by+1,1,3,'#fff3b0');P(bx+13,by,1,5,'rgba(255,243,176,.6)');
    }
  }

  /* ---------------- each frame ---------------- */
  function update(dt,people,onOpen){
    const now=Date.now();
    if(now-phClock>1000){phClock=now;const d=clockNow();ph=phaseAt(clockHour(d));season=seasonAt(d,ph.hour);followTheme();}
    updateDoors(dt,people,onOpen);
  }

  return {background,walls,mats,chair,mug,plantSway,shadow,identity,lanterns,ambientBack,motes,lighting,update,
    setRewards,sparkleFor,rewardHits,setEnv,front,overhead,partyHat,celebrate,phase:()=>ph,season:()=>season};
}
