// Dialogs (#25): one small helper for the boxes that sit over the page (the shortcuts box, Help, the picture
// viewer, the mini player and the Studio guide). dialog(el, options) gives the box role="dialog", aria-modal and a
// name, and returns {open(opener), close(opts), isOpen()}:
//   open   shows it, remembers what had focus (or `opener`) and moves focus in (`focus`: a selector or a function
//          giving the element; else the first control; else the box itself)
//   Tab    and Shift+Tab stay inside while it's the top one; Esc closes it (before any page or canvas key, so the
//          Studio guide's Esc doesn't also zoom the office out)
//   close  hides it, runs `onClose` and puts focus back on what opened it (`back`: a fallback when that is gone);
//          close({restore:false}) when the page itself moves on
// Options: label / labelledby (the name), box (the element that gets the role, when el is only the backdrop),
// show / hide / shown (how it's shown, default style.display = display or "flex"), focus, onClose, back.

const FOCUSABLE='a[href],button:not([disabled]),input:not([disabled]):not([type=hidden]),select:not([disabled]),'
  +'textarea:not([disabled]),video[controls],audio[controls],summary,[tabindex]:not([tabindex="-1"])';
const seen=e=>!!(e.offsetWidth||e.offsetHeight||e.getClientRects().length);
const tabbables=box=>[...box.querySelectorAll(FOCUSABLE)].filter(e=>seen(e)&&!e.closest("[hidden],[inert]"));
const stack=[];                                       // open dialogs, the top one last
const prune=()=>{while(stack.length&&!stack[stack.length-1].isOpen()) stack.pop()};

function dialog(el,o={}){
  if(!el) return null;
  const box=o.box||el;
  box.setAttribute("role","dialog"); box.setAttribute("aria-modal","true");
  if(o.labelledby) box.setAttribute("aria-labelledby",o.labelledby); else if(o.label) box.setAttribute("aria-label",o.label);
  if(!box.hasAttribute("tabindex")) box.tabIndex=-1;      // somewhere to put focus when there's no control
  const show=o.show||(()=>{el.style.display=o.display||"flex"});
  const hide=o.hide||(()=>{el.style.display="none"});
  const shown=o.shown||(()=>el.style.display!==""&&el.style.display!=="none");
  let back=null;
  const d={box,
    isOpen:()=>el.isConnected&&shown(),
    open(opener){
      const was=d.isOpen()&&stack.includes(d);
      if(!was){const a=opener||document.activeElement; back=a&&a!==document.body&&!box.contains(a)?a:null}
      show();
      const i=stack.indexOf(d); if(i>=0) stack.splice(i,1); stack.push(d);
      const f=typeof o.focus==="function"?o.focus():o.focus?box.querySelector(o.focus):null;
      (f&&seen(f)?f:tabbables(box)[0]||box).focus({preventScroll:true});
    },
    close(c={}){
      const i=stack.indexOf(d); if(i>=0) stack.splice(i,1);
      if(!d.isOpen()&&i<0) return;
      hide(); if(o.onClose) o.onClose();
      const to=back; back=null;
      if(c.restore===false) return;
      const t=to&&to.isConnected&&seen(to)?to:o.back?o.back():null;
      if(t) t.focus({preventScroll:true});
    }};
  return d;
}

addEventListener("keydown",e=>{
  prune(); const d=stack[stack.length-1]; if(!d) return;
  if(e.key==="Escape"){e.preventDefault(); e.stopImmediatePropagation(); d.close(); return}
  if(e.key!=="Tab") return;
  const t=tabbables(d.box), a=document.activeElement;
  if(!t.length){e.preventDefault(); d.box.focus(); return}
  const first=t[0], last=t[t.length-1];
  if(!d.box.contains(a)){e.preventDefault(); (e.shiftKey?last:first).focus(); return}
  if(e.shiftKey&&(a===first||a===d.box)){e.preventDefault(); last.focus()}
  else if(!e.shiftKey&&a===last){e.preventDefault(); first.focus()}
},true);

// is any dialog open? (the page's shortcut keys wait while one is)
const dialogOpen=()=>{prune(); return stack.length>0};

export {dialog, dialogOpen};
