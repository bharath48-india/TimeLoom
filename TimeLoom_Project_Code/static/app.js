let categoryChart, dailyChart, runningTimer=null;
async function api(url,options={}) {
 const r=await fetch(url,{headers:{"Content-Type":"application/json"},...options});
 const d=await r.json(); if(!r.ok) throw new Error(d.error||"Request failed"); return d;
}
function fmt(v){const n=Math.round(v||0),h=Math.floor(n/60),m=n%60;return h?`${h}h ${m}m`:`${m} min`;}
async function loadCategories(){
 const d=await api("/categories");
 document.getElementById("category").innerHTML=d.categories.map(c=>`<option>${c.name}</option>`).join("");
}
async function loadTimer(){
 const d=await api("/timer/current");runningTimer=d.timer;timerUI();
}
function timerUI(){
 document.getElementById("startBtn").disabled=!!runningTimer;
 document.getElementById("stopBtn").disabled=!runningTimer;
 const s=document.getElementById("timerStatus");
 if(!runningTimer)s.textContent="No timer running.";
 else s.textContent=`Running: ${runningTimer.title||runningTimer.category} · ${fmt((Date.now()/1000-runningTimer.start_ts)/60)}`;
}
async function startTimer(){
 try{await api("/timer/start",{method:"POST",body:JSON.stringify({
 category:document.getElementById("category").value,title:document.getElementById("title").value})});
 await loadTimer();}catch(e){alert(e.message);}
}
async function stopTimer(){
 if(!runningTimer)return;
 try{await api(`/timer/${runningTimer.id}/stop`,{method:"POST",body:"{}"});
 runningTimer=null;timerUI();await refresh();}catch(e){alert(e.message);}
}
function drawHeatmap(grid){
 const root=document.getElementById("heatmap"),names=["Mon","Tue","Wed","Thu","Fri","Sat","Sun"],max=Math.max(1,...grid.flat());
 root.innerHTML="<div></div>"+Array.from({length:24},(_,h)=>`<div class="heat-label">${h%3===0?h+":00":""}</div>`).join("");
 grid.forEach((row,i)=>{root.insertAdjacentHTML("beforeend",`<div class="heat-label">${names[i]}</div>`);
 row.forEach(v=>{const cell=document.createElement("div");cell.className="heat-cell";
 cell.style.background=v?`rgba(40,104,170,${.15+.85*v/max})`:"#edf2f8";cell.title=`${names[i]}: ${v} minutes`;root.appendChild(cell);});});
}
async function refresh(){
 const days=document.getElementById("period").value;
 const [s,g,i,h]=await Promise.all([api(`/summary?days=${days}`),api("/goal"),api("/insights"),api("/heatmap")]);
 document.getElementById("score").textContent=s.score+"%";
 document.getElementById("total").textContent=fmt(s.total_minutes);
 document.getElementById("goal").textContent=`${g.progress}% (${g.focus_minutes}/${g.target} min)`;
 if(categoryChart)categoryChart.destroy();
 categoryChart=new Chart(document.getElementById("categoryChart"),{type:"doughnut",
 data:{labels:Object.keys(s.breakdown),datasets:[{data:Object.values(s.breakdown)}]},
 options:{responsive:true,maintainAspectRatio:false}});
 if(dailyChart)dailyChart.destroy();
 dailyChart=new Chart(document.getElementById("dailyChart"),{type:"bar",
 data:{labels:Object.keys(s.daily),datasets:[{label:"Hours",data:Object.values(s.daily).map(v=>+(v/60).toFixed(2))}]},
 options:{responsive:true,maintainAspectRatio:false,scales:{y:{beginAtZero:true}}}});
 document.getElementById("insights").innerHTML=i.tips.map(t=>`<li>${t}</li>`).join("");
 drawHeatmap(h.grid);
}
document.getElementById("startBtn").addEventListener("click",startTimer);
document.getElementById("stopBtn").addEventListener("click",stopTimer);
document.getElementById("period").addEventListener("change",refresh);
(async()=>{try{await loadCategories();await loadTimer();await refresh();setInterval(timerUI,1000);}
catch(e){alert("Could not load TimeLoom: "+e.message);}})();
