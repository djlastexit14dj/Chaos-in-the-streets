(function(){
const media=Array.from(document.querySelectorAll('audio'));
const marked=media.filter(a=>a.hasAttribute('data-start'));
const start=a=>Number(a.dataset.start), end=a=>Number(a.dataset.end);
function seek(a,t){try{a.currentTime=t}catch(e){}}
function stop(a){if(a.currentTime>=end(a)){a.pause();seek(a,end(a));return true}return false}
function guard(a){if(!a.paused&&!stop(a)&&a.currentTime<start(a)-0.1)seek(a,start(a))}
let raf=0;function tick(){raf=0;let playing=false;marked.forEach(a=>{guard(a);if(!a.paused)playing=true});if(playing)raf=requestAnimationFrame(tick)}
media.forEach(a=>a.addEventListener('play',()=>{media.forEach(b=>{if(a!==b&&!b.paused)b.pause()});if(marked.includes(a)){if(a.currentTime<start(a)-0.1||a.currentTime>=end(a)-0.05)seek(a,start(a));if(!raf)raf=requestAnimationFrame(tick)}}));
marked.forEach(a=>{
a.addEventListener('loadedmetadata',()=>{if(a.currentTime<start(a)-0.1||a.currentTime>=end(a))seek(a,start(a))});
a.addEventListener('seeking',()=>{if(a.currentTime<start(a)-0.1)seek(a,start(a));else if(a.currentTime>end(a)+0.1){a.pause();seek(a,end(a))}});
a.addEventListener('timeupdate',()=>{if(!a.paused)guard(a)});
});
})();
