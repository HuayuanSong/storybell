const root = element.querySelector("#storybell");
const el = id => root.querySelector("#"+id);
const action = name => root.querySelector('[data-do="'+name+'"]');
const icons = {
  sound:'<path d="M11 4 5 9H2v6h3l6 5zM15 8c2.5 2 2.5 6 0 8M18 5c4.5 3.5 4.5 10.5 0 14"/>',
  books:'<path d="M3 4v16M7 4v16M11 6v14M15 4l5 16M2 8h6M2 17h6M16 8l4-1M19 17l3-.8"/>',
  book:'<path d="M12 6C9 4 5 3 2 4v15c3-1 7 0 10 2 3-2 7-3 10-2V4c-3-1-7 0-10 2v15"/>',
  globe:'<circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4" ry="9.5"/><path d="M3 12h18"/>',
  bear:'<path d="M5 10a4 4 0 1 1 5-5h4a4 4 0 1 1 5 5c5 14-19 14-14 0ZM9 11v1m6-1v1m-4 3h2l-1 1Z"/>',
  dice:'<rect x="3" y="3" width="18" height="18" rx="4"/><path stroke-width="2.9" d="M8 8h.1M16 8h.1M12 12h.1M8 16h.1M16 16h.1"/>',
  magic:'<path d="M10 3c1 6 2 8 8 9-6 1-7 3-8 9-1-6-2-8-8-9 6-1 7-3 8-9Z" fill="currentColor"/><path d="M19 2v6m-3-3h6m-3 12v4m-2-2h4"/>',
  chevron:'<path d="m6 9 6 6 6-6"/>',
  right:'<path d="M4 12h16m-7-7 7 7-7 7"/>',
  left:'<path d="M20 12H4m7-7-7 7 7 7"/>',
  close:'<path d="M6 6l12 12M6 18 18 6"/>',
  bookmark:'<path d="M6 3h12v18l-6-4-6 4z"/>',
  play:'<path d="M6 4v16l13-8z" fill="currentColor"/>',
  pause:'<path stroke-width="4" d="M8 5v14m8-14v14"/>',
  download:'<path d="M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4"/>',
  info:'<circle cx="12" cy="12" r="9"/><path d="M12 16v-5m0-4v.5"/>'
};
function icon(node,name){
  node.innerHTML = '<svg aria-hidden="true" viewBox="0 0 24 24">'+icons[name]+'</svg>';
}
root.querySelectorAll("i[data-icon]").forEach(node => icon(node,node.dataset.icon));
const ideas = [
  "A tiny dragon who sneezes bubbles wants to light the birthday candles.",
  "A mouse finds a red mitten in the forest. Who could it belong to?",
  "An astronomer and a sleepy whale search for the moon’s lost lullaby.",
  "A shy lion opens a bakery that makes bread in the shape of dreams.",
  "Two little penguins build a secret library inside an iceberg.",
  "A brave girl makes a paper boat big enough to carry a cloud."
];
let book, latest, page = 0, pending = false, autoPlay = false, toastTimer;
const narration = new Audio();
const santa = new Audio("/gradio_api/file=assets/santa.wav");
santa.preload="none";
const idea = el("story-idea");
if(!CSS.supports("field-sizing","content"))idea.style.resize="vertical";
const about = el("about-storybell");
const language = el("book-language");
function updateCover(){
  const title=el("sample-title");
  title.lang=language.value;
  title.textContent=language.selectedOptions[0].dataset.title;
}
language.addEventListener("change",updateCover);
updateCover();
const views=["create","read","shelf","progress"];
const showToast = message => {
  clearTimeout(toastTimer);
  const t = el("toast");
  t.hidden=false;
  t.textContent=message;
  toastTimer=setTimeout(()=>{t.hidden=true},3800);
};
function view(name){
  stop();
  views.forEach(id=>el(id+"-view").hidden=id!==name);
  const heading=el(name+"-view").querySelector("h1,h2");
  if(heading) heading.focus({preventScroll:true});
  if(root.getBoundingClientRect().top < -15) root.scrollIntoView({block:"start"});
  action("home").disabled = pending;
  action("shelf").disabled = pending;
}
action("voice").setAttribute("aria-label","Hear Santa");
function voiceUI(){
  const playing=!santa.paused;
  icon(action("voice").querySelector("i"),playing?"pause":"sound");
  action("voice").querySelector("span").textContent=playing?"Pause Santa":"Hear Santa";
  action("voice").setAttribute("aria-label",playing?"Pause Santa":"Hear Santa");
}
santa.onplay = santa.onpause = santa.onended = voiceUI;
function soundUI(){
  const button=action("listen");
  icon(button.querySelector("i"),autoPlay?"pause":"play");
  button.querySelector("span").textContent=autoPlay?"Pause":"Read aloud";
}
function stop(){
  autoPlay=false;
  narration.pause();
  santa.pause();
  soundUI();
}
function read(){
  santa.pause();
  autoPlay=true;
  soundUI();
  narration.play().catch(e=>{
    if(e.name==="AbortError")return;
    stop();
    showToast("Press Read aloud to start the audio.");
  });
}
function display(index, speak=false){
  if(index<0||index>=book.pages.length) return;
  stop();
  page=index;
  const item=book.pages[page];
  el("page-words").textContent=item.text;
  const img=el("page-picture");
  img.alt=item.alt||"Story illustration, page "+(page+1);
  img.src=item.image;
  el("position").textContent="Page "+(page+1)+" of "+book.pages.length;
  action("prev").disabled=page===0;
  action("next").disabled=page===book.pages.length-1;
  action("listen").hidden=!item.audio;
  if(item.audio) narration.src=item.audio;
  else narration.removeAttribute("src");
  if(speak&&item.audio)read();
}
narration.onended=()=>{
  if(!autoPlay)return;
  if(page+1<book.pages.length)display(page+1,true);
  else { stop(); narration.currentTime=0; }
};
function openBook(value,saved=false){
  book=value;
  if(!saved && !book.id.startsWith("sample"))latest=book;
  for(const id of ["book-title","page-words"]) el(id).lang=book.lang;
  el("book-title").textContent=book.title;
  el("read-warning").textContent=book.warning||"";
  el("read-warning").hidden=!book.warning;
  action("save").disabled=saved;
  action("save").querySelector("span").textContent=saved?"Saved":"Save book";
  display(0);
  view("read");
}
// IndexedDB stores copies on the reader's own device, including MP3 and WebP data.
async function library(method,item){
  const db=await new Promise((ok,fail)=>{
    const req=indexedDB.open("storybell",1);
    req.onupgradeneeded=()=>req.result.createObjectStore("stories",{keyPath:"id"});
    req.onsuccess=()=>ok(req.result);
    req.onerror=()=>fail(req.error);
  });
  return new Promise((ok,fail)=>{
    const tx=db.transaction("stories",method==="getAll"?"readonly":"readwrite");
    const store=tx.objectStore("stories");
    const req=method==="getAll"?store.getAll():store[method](item);
    tx.oncomplete=()=>{db.close();ok(req.result)};
    tx.onabort=()=>{db.close();fail(tx.error)};
  });
}
function node(tag,text){
  const result=document.createElement(tag);
  if(text!==undefined)result.textContent=text;
  return result;
}
async function shelf(){
  const holder=el("saved-books");
  holder.replaceChildren();
  action("resume").hidden=!latest;
  view("shelf");
  const entries=await library("getAll");
  if(!entries.length){
    const empty=node("div");
    empty.className="empty";
    empty.append(node("p",latest?"This book is open for this session. Choose Save book to keep it.":"Your shelf is waiting for its first book."));
    const create=node("button","Make a storybook");
    create.className="primary";
    create.dataset.do="home";
    empty.append(create);
    holder.append(empty);
  }
  for(const entry of entries.reverse()){
    const article=node("article"), cover=node("button"),img=node("img");
    img.alt="";
    img.src=entry.pages[0].image;
    cover.append(img,node("span",entry.title));
    cover.onclick=()=>openBook(entry,true);
    const meta=node("div"), remove=node("button","Remove");
    meta.className="book-info";
    remove.onclick=async()=>{
      if(remove.textContent==="Remove"){
        remove.textContent="Confirm removal";
        setTimeout(()=>remove.textContent="Remove",3500);
      }else{
        await library("delete",entry.id);
        await shelf();
      }
    };
    meta.append(node("span",entry.pages.length+" pages · "+entry.lang.toUpperCase()),remove);
    article.append(cover,meta);
    holder.append(article);
  }
}
// Create a standalone book using DOM text nodes. No generated prose is interpreted as HTML.
async function download(){
  const doc=document.implementation.createHTMLDocument(book.title);
  doc.documentElement.lang=book.lang;
  const viewport=node("meta");viewport.name="viewport";viewport.content="width=device-width, initial-scale=1";
  const charset=node("meta");charset.setAttribute("charset","utf-8");
  doc.head.prepend(charset,viewport);
  doc.head.append(node("style", "body{font:22px/1.55 Georgia,serif;background:#fcf7ed;color:#172f40;margin:4vw;text-align:center}h1{line-height:1.1}section{max-width:680px;margin:50px auto}img{border-radius:16px;width:100%}audio{max-width:100%}button{padding:12px 24px;border:0;border-radius:20px;background:#a6342b;color:white;cursor:pointer;font:16px system-ui}@media print{body{font-size:16pt;margin:0}section{break-before:page;margin:0 auto}section:first-of-type{break-before:auto}img{width:auto;max-height:53vh;max-width:90%}audio,button{display:none}}"));
  const printBook=node("button","Print / PDF");
  printBook.setAttribute("onclick","window.print()");
  doc.body.append(node("h1",book.title),printBook);
  for(const page of book.pages){
    const sec=node("section"),img=node("img");
    img.src=page.image;img.alt=page.alt||"";
    sec.append(img,node("p",page.text));
    if(page.audio){
      const a=node("audio");a.controls=true;a.src=page.audio;sec.append(a);
    }
    doc.body.append(sec);
  }
  const link=node("a");
  link.href=URL.createObjectURL(new Blob(["<!doctype html>",doc.documentElement.outerHTML],{type:"text/html;charset=utf-8"}));
  link.download=(book.title.replace(/[^\p{L}\p{N} -]/gu,"").trim()||"Storybell")+".html";
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
idea.oninput=()=>{
  idea.setCustomValidity("");
  el("char-count").textContent=idea.value.length+" / 400";
};
async function sampleBook(language){
  const load=async suffix=>{
    const response=await fetch("/gradio_api/file=assets/sample"+suffix+".json");
    if(!response.ok)throw Error("Sample unavailable");
    return response.json();
  };
  if(language==="en")return load("");
  const [book, edition]=await Promise.all([load(""), load("-"+language)]);
  book.lang=language;
  book.id="sample-"+language;
  book.title=edition.title;
  book.pages.forEach((page,i)=>Object.assign(page,edition.pages[i]));
  return book;
}
root.addEventListener("click",async ev=>{
  const btn=ev.target.closest("button[data-do]");
  if(!btn||btn.disabled)return;
  try {
    switch(btn.dataset.do){
      case "voice":
        if(!santa.paused)santa.pause();
        else {stop();await santa.play()}
        break;
      case "about":about.showModal();break;
      case "close":about.close();break;
      case "home":if(!pending)view("create");break;
      case "resume":if(latest)openBook(latest);break;
      case "shelf":if(!pending)await shelf();break;
      case "shuffle":{
        const options=ideas.filter(v=>v!==idea.value);
        idea.value=options[Math.floor(Math.random()*options.length)];
        idea.oninput();idea.focus();break;
      }
      case "sample":{
        btn.disabled=true;
        btn.setAttribute("aria-busy","true");
        const example=await sampleBook(language.value);
        if(!pending && !el("create-view").hidden && example.lang===language.value)openBook(example);
        break;
      }
      case "prev":display(page-1,autoPlay);break;
      case "next":display(page+1,autoPlay);break;
      case "listen":if(autoPlay)stop();else read();break;
      case "save":
        btn.disabled=true;
        const savedBook=book;
        await library("put",savedBook);
        if(latest===savedBook)latest=undefined;
        action("resume").hidden=!latest;
        if(book!==savedBook)break;
        btn.querySelector("span").textContent="Saved";
        showToast("Saved to My books on this device.");
        break;
      case "download":await download();break;
    }
  } catch(e) {
    btn.disabled=false;
    showToast(["save","shelf"].includes(btn.dataset.do)?"Browser storage is unavailable. Try Download instead.":"Couldn’t open this item. Please try again.");
  } finally {
    if(btn.dataset.do==="sample"){
      btn.disabled=false;
      btn.removeAttribute("aria-busy");
    }
  }
});
document.addEventListener("keydown",ev=>{
  if(el("read-view").hidden||about.open||ev.metaKey||ev.altKey||ev.ctrlKey)return;
  if(ev.key==="ArrowLeft")display(page-1,autoPlay);
  if(ev.key==="ArrowRight")display(page+1,autoPlay);
});
const stages=[
  ["Writing your story…","Finding the right words for your adventure."],
  ["Painting the pictures…","Giving each page its own illustration."],
  ["Warming up Santa’s voice…","Recording a reading for every page."]
];
function stage(i){
  el("stage-title").textContent=stages[i][0];
  el("stage-detail").textContent=stages[i][1];
  root.querySelectorAll(".steps span").forEach((item,j)=>item.className=j===i?"active":j<i?"done":"");
}
function fail(message){
  pending=false;
  view("create");
  el("request-error").textContent=message;
  el("request-error").hidden=false;
  el("request-error").scrollIntoView({block:"nearest"});
  el("create-story").disabled=false;
}
window.storybellResult = data => {
  if(!pending)return;
  if(data.error)fail(data.error);
  else if(data.book){
    pending=false;
    el("create-story").disabled=false;
    openBook(data.book);
  }else if(Number.isInteger(data.stage))stage(data.stage);
};
el("story-form").onsubmit=ev=>{
  ev.preventDefault();
  if(pending)return;
  if(!idea.value.trim()){idea.setCustomValidity("Add an idea to begin.");idea.reportValidity();return}
  window.storybellInput=JSON.stringify({
    idea:idea.value.trim(),language:language.value,
    age:el("book-age").value,length:Number(el("book-length").value)
  });
  el("request-error").hidden=true;
  el("create-story").disabled=true;
  pending=true;
  view("progress");
  stage(0);
  trigger("submit");
};
