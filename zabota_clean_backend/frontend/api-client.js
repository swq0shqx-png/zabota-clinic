
(() => {
  const api = async (path, options={}) => {
    const response = await fetch(`/api${path}`, {
      headers: {"Content-Type":"application/json", ...(options.headers||{})},
      ...options
    });
    const data = await response.json().catch(()=>({detail:"Ошибка ответа сервера"}));
    if (!response.ok) throw new Error(data.detail || "Не удалось выполнить запрос");
    return data;
  };
  const safe = (s) => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  document.addEventListener("DOMContentLoaded", async () => {
    const staffRoot=document.querySelector("[data-api-specialists]");
    if (staffRoot) {
      staffRoot.innerHTML='<p>Загружаем список специалистов…</p>';
      try {
        const people=await api("/specialists");
        staffRoot.innerHTML=people.map(d=>`<div class="staff-card"><h3>${safe(d.full_name || "ФИО уточняется")}</h3><p class="role">${safe(d.position)}</p><details><summary>Образование и документы</summary><p><b>Образование:</b> ${safe(d.education || "Раздел в процессе разработки")}</p><p><b>Квалификация:</b> ${safe(d.qualification || "Раздел в процессе разработки")}</p><p><b>Дополнительно:</b> ${safe(d.additional_documents || "—")}</p></details></div>`).join("");
      } catch(e) { staffRoot.innerHTML=`<p role="alert">Не удалось загрузить список: ${safe(e.message)}</p>`; }
    }
    const priceRoot=document.querySelector("[data-api-services]");
    if (priceRoot) {
      priceRoot.innerHTML="<p>Загружаем прайс-лист…</p>";
      try {
        const list=await api("/services");
        priceRoot.innerHTML=`<div class="table-wrap"><table class="price-table"><thead><tr><th>Код</th><th>Услуга</th><th>Длительность</th><th>Стоимость</th></tr></thead><tbody>${list.map(s=>`<tr><td>${safe(s.code)}</td><td>${safe(s.name)}</td><td>${safe(s.duration)}</td><td>${Number(s.price_rub).toLocaleString("ru-RU")} ₽</td></tr>`).join("")}</tbody></table></div>`;
      } catch(e) { priceRoot.innerHTML=`<p role="alert">Не удалось загрузить прайс-лист: ${safe(e.message)}</p>`; }
    }
    const form=document.querySelector("#appointmentApiForm");
    if (form) {
      try {
        const [doctors,services]=await Promise.all([api("/specialists"),api("/services")]);
        form.querySelector('[name="doctor_id"]').innerHTML='<option value="">Не выбран</option>'+doctors.map(d=>`<option value="${d.id}">${safe(d.full_name || d.position)} — ${safe(d.position)}</option>`).join("");
        form.querySelector('[name="service_id"]').innerHTML='<option value="">Не выбрана</option>'+services.map(s=>`<option value="${s.id}">${safe(s.name)} — ${Number(s.price_rub).toLocaleString("ru-RU")} ₽</option>`).join("");
        form.dataset.ready="1";
      } catch(e) { form.querySelector("[data-form-message]").textContent="Не удалось загрузить справочники. Попробуйте обновить страницу."; }
      form.addEventListener("submit", async ev=>{
        ev.preventDefault();
        const msg=form.querySelector("[data-form-message]");
        const submit=form.querySelector('[type="submit"]');
        msg.textContent="Отправляем заявку…"; submit.disabled=true;
        const fd=new FormData(form);
        const date=new Date(`${fd.get("date")}T${fd.get("time")}:00`);
        const payload={patient_name:fd.get("patient_name"),phone:fd.get("phone"),doctor_id:fd.get("doctor_id")?Number(fd.get("doctor_id")):null,service_id:fd.get("service_id")?Number(fd.get("service_id")):null,preferred_at:date.toISOString(),comment:fd.get("comment")||"",consent:fd.get("consent")==="on"};
        try {
          const result=await api("/appointments",{method:"POST",body:JSON.stringify(payload)});
          msg.textContent=`Заявка №${result.id} отправлена. Администратор свяжется с вами для подтверждения.`;
          form.reset();
        } catch(e) { msg.textContent=e.message; }
        finally { submit.disabled=false; }
      });
    }
  });
})();
