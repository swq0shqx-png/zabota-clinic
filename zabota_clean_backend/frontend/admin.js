(() => {
 const $=s=>document.querySelector(s), tokenKey="zabota_admin_token";
 const token=()=>sessionStorage.getItem(tokenKey);
 const api=async(path,opts={})=>{
   const r=await fetch("/api"+path,{...opts,headers:{"Content-Type":"application/json",...(token()?{Authorization:"Bearer "+token()}:{}),...(opts.headers||{})}});
   const d=await r.json().catch(()=>({detail:"Ошибка ответа"}));
   if(!r.ok)throw new Error(d.detail||"Ошибка запроса"); return d;
 };
 const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
 async function load(){
   $("#loginPanel").hidden=true;$("#appointmentsPanel").hidden=false;$("#listMessage").textContent="Загружаем заявки…";
   try{
    const list=await api("/admin/appointments");
    $("#listMessage").textContent=list.length?`Заявок: ${list.length}`:"Новых заявок пока нет.";
    $("#appointmentRows").innerHTML=list.map(a=>`<tr><td>${a.id}</td><td>${esc(a.patient_name)}</td><td>${esc(a.phone)}</td><td>${new Date(a.preferred_at).toLocaleString("ru-RU")}</td><td>${esc(a.comment)}</td><td>${esc(a.status)}</td><td><select data-status="${a.id}"><option value="new" ${a.status==="new"?"selected":""}>Новая</option><option value="confirmed" ${a.status==="confirmed"?"selected":""}>Подтверждена</option><option value="cancelled" ${a.status==="cancelled"?"selected":""}>Отменена</option><option value="completed" ${a.status==="completed"?"selected":""}>Завершена</option></select><button data-save="${a.id}" type="button">Сохранить</button></td></tr>`).join("");
    document.querySelectorAll("[data-save]").forEach(b=>b.addEventListener("click",async()=>{const id=b.dataset.save;try{await api(`/admin/appointments/${id}`,{method:"PATCH",body:JSON.stringify({status:$(`[data-status="${id}"]`).value})});$("#listMessage").textContent="Статус обновлён.";await load();}catch(e){$("#listMessage").textContent=e.message;}}));
   }catch(e){$("#listMessage").textContent=e.message;if(e.message.toLowerCase().includes("токен"))logout();}
 }
 function logout(){sessionStorage.removeItem(tokenKey);$("#appointmentsPanel").hidden=true;$("#loginPanel").hidden=false;}
 $("#loginForm").addEventListener("submit",async e=>{e.preventDefault();const f=new FormData(e.currentTarget);$("#loginMessage").textContent="Проверяем данные…";try{const body=new URLSearchParams({username:f.get("username"),password:f.get("password")});const r=await fetch("/api/auth/token",{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body});const d=await r.json();if(!r.ok)throw new Error(d.detail||"Не удалось войти");sessionStorage.setItem(tokenKey,d.access_token);await load();}catch(err){$("#loginMessage").textContent=err.message;}});
 $("#logoutButton").addEventListener("click",logout);
 if(token())load();
})();
