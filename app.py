import os
import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse

app = FastAPI(title="SmartRestaurant", version="0.1.81-dev")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/preflight")
async def preflight():
    url = os.environ.get("ERPNEXT_URL", "").rstrip("/")
    stage = "login"
    result = {}
    try:
        async with httpx.AsyncClient(base_url=url, timeout=20) as client:
            response = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            response.raise_for_status()
            stage = "verify session"
            response = await client.get("/api/method/frappe.auth.get_logged_user")
            response.raise_for_status()
            user = response.json().get("message")
            if not user or user == "Guest":
                raise ValueError("Invalid session")
            for name in ("Company", "Branch", "Warehouse", "POS Profile"):
                stage = name
                response = await client.get("/api/resource/" + name, params={"fields": '["name"]', "limit_page_length": 100})
                response.raise_for_status()
                result[name] = response.json()["data"]
            return {"connected": True, "records": result}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code, "error": "ERPNext rejected request", "completed_checks": list(result)})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage": stage, "error_type": type(exc).__name__, "completed_checks": list(result)})


@app.get("/", response_class=HTMLResponse)
def index():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant</title><style>body{font:16px system-ui;max-width:760px;margin:60px auto;padding:24px;background:#f4f5f7;color:#18202a}main{background:white;padding:28px;border-radius:16px}button{padding:12px 20px;border:0;border-radius:8px;background:#245b46;color:white;cursor:pointer}pre{white-space:pre-wrap}</style><main><h1>SmartRestaurant</h1><p><a href="/workspace">Рабочие интерфейсы</a> · <a href="/catalog">Каталог блюд (проверка)</a></p><label>Ключ настройки (один раз на сессию)<input type="password" id="sessionKey" autocomplete="off"></label><button type="button" id="sessionConnect">Подключиться</button><button type="button" id="sessionLogout">Завершить сессию</button><style>body{max-width:1250px;margin:20px auto;padding:16px}main{padding:20px}#adminNav{display:flex;flex-wrap:wrap;gap:6px;margin:18px 0}#adminNav button{background:#e8eeeb;color:#18202a;padding:9px 14px}#adminNav button.active{background:#245b46;color:white}#adminTable{overflow:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:10px;border-bottom:1px solid #e1e5e3}th{background:#f4f6f5}dialog{border:0;border-radius:12px;width:min(540px,90vw);max-height:85vh;overflow:auto;padding:24px}dialog::backdrop{background:#0007}select{width:100%;padding:8px}#adminHeader{display:flex;align-items:center;justify-content:space-between;gap:12px}#adminStatus{font-size:13px;color:#52645a}#legacyForms{display:none}#sessionKey{max-width:320px}details pre{font-size:12px;overflow-wrap:anywhere}</style><section id="adminPanel"><p id="adminStatus">Подключитесь для загрузки данных</p><nav id="adminNav"></nav><div id="adminHeader"><h2 id="adminTitle"></h2><button id="adminAdd">+ Добавить</button></div><div id="adminTable"></div></section><dialog id="adminDialog"><div id="adminHeader"><h2 id="modalTitle"></h2><button type="button" id="modalClose">Закрыть</button></div><div id="modalBody"></div><p id="modalStatus" role="status"></p><details id="modalDetails" hidden><summary>Технические подробности</summary><pre id="modalError"></pre></details></dialog><div id="legacyForms"><section id="readinessPanel"><div id="readinessRows"></div><p>Фактические разрешения и авторизация ещё не проверены. Активация пока недоступна.</p></section><form id="workplaceForm"><label>Email<input name="employee" readonly></label><div id="workplaceChoices"></div><p>Расширенные назначения SmartRestaurant. Штатные права URY не изменяются.</p><button>Сохранить</button></form><pre id="workplaceFormResult"></pre><form id="employeeRoles"><label>Email<input name="employee" readonly></label><label><input type="checkbox" name="cashier"> Кассир</label><label><input type="checkbox" name="cook"> Повар</label><p>После сохранения ролей учётная запись будет отключена до проверки разрешений.</p><button>Сохранить роли</button></form><pre id="employeeRolesResult"></pre><form id="editEmployee"><label>Email<input name="employee" readonly></label><label>Имя<input name="first_name" required></label><label>Фамилия<input name="last_name"></label><label>Имя пользователя<input name="username"></label><label><input type="checkbox" name="block"> Заблокировать учётную запись</label><button>Сохранить</button></form><pre id="editEmployeeResult"></pre><form id="newRoom"><label>Название зала<input name="name" required></label><label>Филиал<select name="branch" required></select></label><button>Создать зал</button></form><pre id="newRoomResult"></pre><form id="newWarehouse"><label>Название склада<input name="name" required></label><label>Компания<select name="company" required></select></label><label>Родительская группа<select name="parent" required></select></label><label><input type="checkbox" name="is_group"> Группа складов</label><button>Создать склад</button></form><pre id="newWarehouseResult"></pre><h2>Проверка подключения</h2><p>Проверка существующих записей ERPNext без изменения данных.</p><button id="check">Проверить</button><pre id="result"></pre><hr><h2>Первоначальная настройка ERPNext</h2><p>Первый этап: создание компании. Ресторан и касса будут настроены отдельно.</p><form id="setup"><label>Название компании<input name="company_name" required value="Restaurant"></label><label>Сокращение<input name="company_abbr" required pattern="[A-Z0-9]{2,5}" value="REST"></label><label>Название банковского счёта<input name="bank_account" required value="Bank"></label><label>План счетов (точное название ERPNext)<input name="chart_of_accounts" required value="Standard"></label><label>Начало финансового года<input type="date" name="fy_start_date" required></label><label>Конец финансового года<input type="date" name="fy_end_date" required></label><p>Люксембург · EUR · Europe/Luxembourg · English</p><input type="hidden" id="key"><label><input type="checkbox" name="confirm" required> Подтверждаю создание компании в чистой системе</label><button id="submit" type="submit">Создать компанию</button></form><pre id="setupResult"></pre><style>label{display:block;margin:14px 0}input:not([type=checkbox]){display:block;width:100%;box-sizing:border-box;padding:10px;margin-top:5px;border:1px solid #bbb;border-radius:6px}button:disabled{opacity:.5}</style><script>const f=document.getElementById('setup');const y=new Date().getFullYear();f.elements.fy_start_date.value=y+'-01-01';f.elements.fy_end_date.value=y+'-12-31';f.onsubmit=async e=>{e.preventDefault();const b=document.getElementById('submit'),o=document.getElementById('setupResult');b.disabled=true;o.textContent='Настройка…';const data=Object.fromEntries(new FormData(f));data.confirm=f.elements.confirm.checked;try{const r=await fetch('/api/setup/company',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(document.getElementById('key').value)},body:JSON.stringify(data)});o.textContent=JSON.stringify(await r.json(),null,2)}catch(e){o.textContent='Ошибка связи. Проверьте состояние ERPNext перед повтором.'}finally{b.disabled=false}}</script><hr><h2>Рабочие пользователи</h2><form id="employee"><label>Имя<input name="first_name" required></label><label>Email<input name="email" type="email" required></label><label>Пароль<input name="password" type="password" minlength="12" required autocomplete="new-password"></label><label><input type="checkbox" name="cashier" checked> Кассир</label><label><input type="checkbox" name="cook" checked> Повар</label><input type="hidden" id="employeeKey"><button>Создать пользователя</button></form><pre id="employeeResult"></pre><script>document.getElementById('employee').onsubmit=async e=>{e.preventDefault();const f=e.target,b=f.querySelector('button'),o=document.getElementById('employeeResult');b.disabled=true;try{const d=Object.fromEntries(new FormData(f));d.roles=['cashier','cook'].filter(x=>f.elements[x].checked);delete d.cashier;delete d.cook;const r=await fetch('/api/setup/employee',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(document.getElementById('employeeKey').value)},body:JSON.stringify(d)});o.textContent=JSON.stringify(await r.json(),null,2);if(r.ok)f.elements.password.value=''}catch(e){o.textContent='Ошибка связи'}finally{b.disabled=false}}</script><hr><h2>Добавить филиал</h2><form id="branchForm"><label>Филиал<input name="branch" value="Restaurant" required></label><label>Зал<input name="room" value="Main Hall" required></label><label>Кассир<select name="employee" required></select></label><input type="hidden" id="branchKey"><button>Создать филиал и зал</button></form><pre id="branchResult"></pre><script>document.getElementById('branchForm').onsubmit=async e=>{e.preventDefault();const f=e.target,b=f.querySelector('button'),o=document.getElementById('branchResult');b.disabled=true;try{const r=await fetch('/api/setup/branch',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(document.getElementById('branchKey').value)},body:JSON.stringify(Object.fromEntries(new FormData(f)))});o.textContent=JSON.stringify(await r.json(),null,2)}catch(e){o.textContent='Ошибка связи'}finally{b.disabled=false}}</script><hr><h2>Настройка ресторана URY</h2><form id="restaurantForm"><input type="hidden" id="restaurantKey"><button type="button" id="loadRestaurantOptions">Загрузить существующие значения</button><label>Компания<select name="company" required></select></label><label>Филиал<select name="branch" required></select></label><label>Зал<select name="room" required></select></label><label>Ресторан<input name="restaurant" required></label><label>Префикс счетов<input name="prefix" required pattern="[A-Z0-9]{2,12}"></label><button type="submit" disabled>Создать ресторан</button></form><pre id="restaurantResult"></pre><script>(()=>{const f=document.getElementById('restaurantForm'),o=document.getElementById('restaurantResult'),b=f.querySelector('[type=submit]'),load=document.getElementById('loadRestaurantOptions'),key=document.getElementById('restaurantKey');let rooms=[];const field=n=>f.elements.namedItem(n);function fill(n,rows){const s=field(n);s.replaceChildren();for(const row of rows){const opt=document.createElement('option');opt.value=row.name;opt.textContent=row.name;s.append(opt)}}function branchChanged(){fill('room',rooms.filter(x=>x.branch===field('branch').value));field('restaurant').value=field('branch').value;field('prefix').value=field('branch').value.toUpperCase().replace(/[^A-Z0-9]/g,'').slice(0,12);b.disabled=!(field('company').value&&field('branch').value&&field('room').value)}field('branch').onchange=branchChanged;key.oninput=()=>{b.disabled=true};load.onclick=async()=>{b.disabled=true;load.disabled=true;try{const r=await fetch('/api/setup/restaurant/options',{headers:{'X-Setup-Key':encodeURIComponent(key.value)}}),d=await r.json();if(!r.ok){o.textContent=JSON.stringify(d,null,2);return}rooms=d.rooms;fill('company',d.companies);fill('branch',d.branches);branchChanged();o.textContent=b.disabled?'Нет необходимых записей':'Значения загружены'}catch(e){o.textContent='Ошибка связи'}finally{load.disabled=false}};f.onsubmit=async e=>{e.preventDefault();b.disabled=true;try{const r=await fetch('/api/setup/restaurant',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(Object.fromEntries(new FormData(f)))});o.textContent=JSON.stringify(await r.json(),null,2)}catch(e){o.textContent='Ошибка связи'}finally{b.disabled=false}}})();</script><hr><h2>Настройка кассы — проверка параметров</h2><form id="posOptionsForm"><input type="hidden" id="posKey"><button type="button" id="posCompanies">Загрузить компании</button><label>Компания<select id="posCompany" required></select></label><button type="submit">Загрузить параметры кассы</button></form><pre id="posOptionsResult"></pre><script>(()=>{const f=document.getElementById('posOptionsForm'),s=document.getElementById('posCompany'),o=document.getElementById('posOptionsResult'),headers=()=>({'X-Setup-Key':encodeURIComponent(document.getElementById('posKey').value)});document.getElementById('posCompanies').onclick=async()=>{try{const r=await fetch('/api/setup/restaurant/options',{headers:headers()}),d=await r.json();if(!r.ok){o.textContent=JSON.stringify(d,null,2);return}s.replaceChildren();for(const x of d.companies){const p=document.createElement('option');p.value=x.name;p.textContent=x.name;s.append(p)}}catch(e){o.textContent='Ошибка связи'}};f.onsubmit=async e=>{e.preventDefault();try{const r=await fetch('/api/setup/pos/options?company='+encodeURIComponent(s.value),{headers:headers()});const d=await r.json();o.textContent=JSON.stringify(d,null,2);window.fillPOS(r.ok?d:{})}catch(e){o.textContent='Ошибка связи'}}})();</script><hr><h2>Создание кассы</h2><form id="createPOS"><label>Ресторан<select name="restaurant" required></select></label><label>Название кассы<input name="name" required></label><label>Склад<select name="warehouse" required></select></label><label>Прайс-лист<select name="price_list" required></select></label><div id="posPayments"></div><div id="paymentAccountChoices"></div><button type="submit" disabled>Создать кассу</button></form><pre id="createPOSResult"></pre><script>(()=>{const f=document.getElementById('createPOS'),b=f.querySelector('button'),o=document.getElementById('createPOSResult');let company='';const choices=document.getElementById('paymentAccountChoices');window.fillPOS=d=>{b.disabled=true;choices.replaceChildren();if(!d.company)return;company=d.company;for(const [n,rows] of [['restaurant',d.restaurants],['warehouse',d.warehouses],['price_list',d.price_lists.filter(x=>x.currency===d.currency)]]){const s=f.elements.namedItem(n);s.replaceChildren();for(const x of rows){const p=document.createElement('option');p.value=x.name;p.textContent=x.name;s.append(p)}if(n==='warehouse'){const match=rows.find(x=>x.name.startsWith('Stores - '));if(match)s.value=match.name}}const rename=()=>{f.elements.namedItem('name').value=f.elements.namedItem('restaurant').value+' POS'};f.elements.namedItem('restaurant').onchange=rename;rename();const p=document.getElementById('posPayments');p.replaceChildren();for(const x of d.payment_methods){const l=document.createElement('label'),i=document.createElement('input');i.type='checkbox';i.name='payments';i.value=x.name;i.checked=['Cash','Credit Card'].includes(x.name);l.append(i,document.createTextNode(x.name));p.append(l)}b.disabled=!d.restaurants.length||!d.warehouses.length};f.onsubmit=async e=>{e.preventDefault();b.disabled=true;try{const fd=new FormData(f),data=Object.fromEntries(fd);data.company=company;data.payments=fd.getAll('payments');data.payment_accounts=Object.fromEntries(Array.from(choices.querySelectorAll('select')).filter(s=>data.payments.includes(s.dataset.method)).map(s=>[s.dataset.method,s.value]));const r=await fetch('/api/setup/pos',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(document.getElementById('posKey').value)},body:JSON.stringify(data)});const result=await r.json();o.textContent=JSON.stringify(result,null,2);if(result.detail?.proposals){choices.replaceChildren();for(const [method,p] of Object.entries(result.detail.proposals)){const l=document.createElement('label'),s=document.createElement('select');s.dataset.method=method;s.required=true;l.textContent=method+' — подтвердите бухгалтерский счёт';for(const a of p.accounts){const opt=document.createElement('option');opt.value=a;opt.textContent=a;s.append(opt)}if(p.accounts.includes(p.suggested))s.value=p.suggested;l.append(s);choices.append(l)}b.textContent='Подтвердить счета и создать кассу'}else if(r.ok){choices.replaceChildren();b.textContent='Создать кассу'}}catch(e){o.textContent='Ошибка связи'}finally{b.disabled=false}}})();</script><hr><h2>Сотрудники — проверка назначений</h2><pre id="employeesOverview"></pre><form id="employeeRoom"><label>Сотрудник<select name="employee" required></select></label><label>Филиал<select name="branch" required></select></label><label>Зал<select name="room" required></select></label><button disabled>Сохранить назначение зала</button></form><pre id="employeeRoomResult"></pre><script>(()=>{const f=document.getElementById('employeeRoom'),b=f.querySelector('button'),field=n=>f.elements.namedItem(n);let employees=[],rooms=[];function fill(n,rows){const s=field(n);s.replaceChildren();for(const x of rows){const o=document.createElement('option');o.value=x;o.textContent=x;s.append(o)}}function room(){fill('room',rooms.filter(x=>x.branch===field('branch').value).map(x=>x.name));b.disabled=!field('employee').value||!field('room').value}function branch(){fill('branch',(employees.find(x=>x.name===field('employee').value)?.branches||[]).map(x=>x.branch));room()}field('employee').onchange=branch;field('branch').onchange=room;window.fillEmployeeRooms=async d=>{employees=d.employees||[];const r=await fetch('/api/setup/restaurant/options',{headers:{'X-Setup-Key':encodeURIComponent(document.getElementById('sessionKey').value)}});if(!r.ok)return;rooms=(await r.json()).rooms;fill('employee',employees.map(x=>x.name));branch()};f.onsubmit=async e=>{e.preventDefault();b.disabled=true;try{const r=await fetch('/api/setup/employee/room',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(document.getElementById('sessionKey').value)},body:JSON.stringify(Object.fromEntries(new FormData(f)))});document.getElementById('employeeRoomResult').textContent=JSON.stringify(await r.json(),null,2);if(r.ok)document.getElementById('sessionConnect').click()}finally{b.disabled=false}}})();</script></div></main><script>document.getElementById('check').onclick=async()=>{const out=document.getElementById('result');out.textContent='Проверка…';try{const r=await fetch('/api/preflight');out.textContent=JSON.stringify(await r.json(),null,2)}catch(e){out.textContent='Ошибка подключения'}}</script><script>(()=>{const key=document.getElementById('sessionKey');const ids=['key','employeeKey','branchKey','restaurantKey','posKey'];const pos=document.getElementById('posCompany');const form=document.getElementById('posOptionsForm');for(const id of ['check','loadRestaurantOptions','posCompanies'])document.getElementById(id).hidden=true;form.querySelector('[type=submit]').hidden=true;async function refresh(){if(!key.value&&!window.localTest)return;for(const id of ids)document.getElementById(id).value=key.value;await document.getElementById('check').onclick();await document.getElementById('loadRestaurantOptions').onclick();await document.getElementById('posCompanies').onclick();if(pos.value)await form.onsubmit({preventDefault(){}});try{const r=await fetch('/api/setup/employees',{headers:{'X-Setup-Key':encodeURIComponent(key.value)}}),d=await r.json();document.getElementById('employeesOverview').textContent=JSON.stringify(d,null,2);if(r.ok)await window.fillEmployeeRooms(d);const s=document.getElementById('branchForm').elements.namedItem('employee');s.replaceChildren();if(r.ok)for(const u of d.employees.filter(x=>x.roles.includes('URY Cashier'))){const o=document.createElement('option');o.value=u.name;o.textContent=u.first_name+' — '+u.name;s.append(o)}}catch(e){document.getElementById('employeesOverview').textContent='Ошибка загрузки сотрудников'}}pos.onchange=()=>form.onsubmit({preventDefault(){}});document.getElementById('sessionConnect').onclick=()=>{sessionStorage.setItem('srSetupKey',key.value);refresh()};document.getElementById('sessionLogout').onclick=()=>{sessionStorage.removeItem('srSetupKey');location.reload()};key.value=sessionStorage.getItem('srSetupKey')||'';for(const id of ['setup','employee','branchForm','restaurantForm']){const f=document.getElementById(id),old=f.onsubmit;f.onsubmit=async e=>{await old(e);await refresh()}}window.refreshSetup=refresh})();</script><script>(()=>{const $=id=>document.getElementById(id),key=$('sessionKey'),dialog=$('adminDialog');const specs={companies:['Компании',['Название','Код','Валюта'],['name','abbr','default_currency'],'setup'],branches:['Филиалы',['Название'],['name'],'branchForm'],rooms:['Залы',['Название','Филиал'],['name','branch'],'newRoom'],warehouses:['Склады',['Название','Компания','Тип'],['name','company',x=>x.is_group?'Группа':'Склад'],'newWarehouse'],restaurants:['Рестораны',['Название','Компания','Филиал','Зал'],['name','company','branch','default_room'],'restaurantForm'],pos_profiles:['Кассы',['Название','Компания','Филиал','Склад','Валюта'],['name','company','branch','warehouse','currency'],'createPOS'],employees:['Сотрудники',['Имя','Email','Роли','Филиалы / залы','Кассы','Статус'],['full_name','email',x=>x.roles.map(r=>({'URY Cashier':'Кассир','SmartRestaurant Cook':'Повар'}[r]||r)).join(', '),x=>x.workplaces.map(b=>b.branch+' / '+(b.rooms.join(', ')||'—')).join('; '),x=>x.pos_profiles.map(p=>p.name+(p.default?' ★':'')).join(', '),x=>x.enabled?'Активен':'Неактивен'],'employee']};let active='companies',data={},moved=[];function render(){const [title,heads,fields,form]=specs[active];$('adminTitle').textContent=title;$('adminAdd').hidden=!form;$('adminAdd').disabled=!key.value;for(const b of $('adminNav').children)b.classList.toggle('active',b.dataset.tab===active);const t=document.createElement('table'),h=t.createTHead().insertRow();for(const x of heads){const th=document.createElement('th');th.textContent=x;h.append(th)}if(active==='employees'){const th=document.createElement('th');th.textContent='Действия';h.append(th)}const body=t.createTBody();for(const x of data[active]||[]){const row=body.insertRow();for(const f of fields)row.insertCell().textContent=(typeof f==='function'?f(x):x[f])??'—';if(active==='employees'){const b=document.createElement('button');b.textContent='Назначить зал';b.onclick=()=>open('employeeRoom','Назначение зала',x.name);const edit=document.createElement('button');edit.textContent='Редактировать';edit.onclick=()=>{open('editEmployee','Редактирование сотрудника');const f=$('editEmployee');for(const n of ['first_name','last_name','username'])f.elements.namedItem(n).value=x[n]||'';f.elements.namedItem('employee').value=x.name;f.elements.namedItem('block').checked=false};const roles=document.createElement('button');roles.textContent='Роли';roles.onclick=()=>{open('employeeRoles','Рабочие роли');const f=$('employeeRoles');f.elements.namedItem('employee').value=x.name;f.elements.namedItem('cashier').checked=x.roles.includes('URY Cashier');f.elements.namedItem('cook').checked=x.roles.includes('SmartRestaurant Cook')};const work=document.createElement('button');work.textContent='Рабочие места';work.onclick=()=>{open('workplaceForm','Рабочие места');fillWorkplaces(x)};const access=document.createElement('button');access.textContent='Доступ';access.onclick=async()=>{open('readinessPanel','Управление доступом');const root=$('readinessRows');root.textContent='Загрузка…';try{const get=async path=>{const r=await fetch('/api/setup/employee/'+path+'?employee='+encodeURIComponent(x.name),{headers:{'X-Setup-Key':encodeURIComponent(key.value)}});if(!r.ok)throw Error('Ошибка: '+r.status);return await r.json()};if(x.system_admin){root.textContent='Системный администратор. Рабочие роли и места используются для тестирования; системные права не изменяются.';return}const d=await get('readiness'),s=await get('sync-preview');root.replaceChildren();const add=t=>{const p=document.createElement('p');p.textContent=t;root.append(p)};add(d.enabled?'Учётная запись активна':'Учётная запись отключена');for(const v of d.checks)add((v.ok?'✓ ':'✗ ')+v.label);add(s.in_sync?'✓ Назначения синхронизированы':'Требуется синхронизация');for(const v of s.changes)add(({branch:'Настроить филиал',branch_remove:'Снять филиал',pos_add:'Назначить кассу',pos_remove:'Снять кассу'}[v.type])+': '+(v.name||v.branch));for(const w of s.warnings)add('⚠ '+w);if(!d.enabled){for(const v of s.changes.filter(v=>v.type==='branch'&&v.room_options.length)){const select=document.createElement('select');for(const room of v.room_options){const o=document.createElement('option');o.value=room;o.textContent=room;select.append(o)}const save=document.createElement('button');save.textContent='Синхронизировать зал: '+v.branch;save.onclick=async()=>{if(!confirm('Назначить штатный зал '+select.value+'?'))return;save.disabled=true;try{const r=await fetch('/api/setup/employee/sync-room',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:x.name,branch:v.branch,room:select.value})});if(!r.ok)throw Error('Ошибка: '+r.status);await load();add('✓ Зал синхронизирован. Откройте окно повторно для проверки.')}catch(e){add(e.message);save.disabled=false}};root.append(select,save)}}if(!d.enabled){for(const v of s.changes.filter(v=>v.type==='pos_add')){const save=document.createElement('button');save.textContent='Назначить кассу: '+v.name;save.onclick=async()=>{if(!confirm('Назначить кассу '+v.name+'?'))return;save.disabled=true;try{const r=await fetch('/api/setup/employee/sync-pos',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:x.name,pos_profile:v.name})});if(!r.ok)throw Error('Ошибка: '+r.status);await load();add('✓ Касса назначена. Откройте окно повторно.')}catch(e){add(e.message);save.disabled=false}};root.append(save)}}if(!d.enabled){for(const v of s.changes.filter(v=>['branch_remove','pos_remove'].includes(v.type))){const name=v.name||v.branch;const save=document.createElement('button');save.textContent='Снять назначение: '+name;save.onclick=async()=>{if(!confirm('Снять назначение '+name+'?'))return;save.disabled=true;try{const r=await fetch('/api/setup/employee/sync-remove',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:x.name,kind:v.type,name})});const result=await r.json();if(!r.ok)throw Error(typeof result.detail==='string'?result.detail:'Ошибка: '+r.status);await load();add('✓ Назначение снято. Откройте окно повторно.')}catch(e){add(e.message);save.disabled=false}};root.append(save)}}if(!d.enabled&&d.configuration_ready&&s.in_sync&&x.roles.includes('URY Cashier')){const activate=document.createElement('button');activate.textContent='Активировать для тестирования URY';activate.onclick=async()=>{if(!confirm('Учётная запись будет реально активирована в ERPNext. Права ещё не проверены. Продолжить только в тестовой среде?'))return;activate.disabled=true;try{const r=await fetch('/api/setup/employee/activate-test',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:x.name,confirm_test:true})});if(!r.ok)throw Error('Ошибка: '+r.status);await load();add('✓ Учётная запись активирована. Проверьте вход в URY и ограничения доступа.')}catch(e){add(e.message);activate.disabled=false}};root.append(activate)}if(d.enabled&&!x.system_admin){const disable=document.createElement('button');disable.textContent='Отключить сотрудника';disable.onclick=async()=>{if(!confirm('Отключить учётную запись?'))return;disable.disabled=true;try{const r=await fetch('/api/setup/employee/edit',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:x.name,first_name:x.first_name,last_name:x.last_name||'',username:x.username||'',block:true})});if(!r.ok)throw Error('Ошибка: '+r.status);await load();add('Учётная запись отключена')}catch(e){add(e.message);disable.disabled=false}};root.append(disable)}}catch(e){root.textContent=e.message}};const password=document.createElement('button');password.textContent='Сменить пароль';password.onclick=()=>{open('readinessPanel','Смена пароля — '+x.full_name);const root=$('readinessRows');root.replaceChildren();const f=document.createElement('form');const p=document.createElement('input'),q=document.createElement('input');for(const [el,label] of [[p,'Новый пароль (минимум 12 символов)'],[q,'Повторите пароль']]){const l=document.createElement('label');l.textContent=label;el.type='password';el.autocomplete='new-password';el.required=true;el.minLength=12;l.append(el);f.append(l)}const save=document.createElement('button');save.textContent='Сохранить пароль';const status=document.createElement('p');f.append(save,status);root.append(f);f.onsubmit=async e=>{e.preventDefault();if(p.value!==q.value){status.textContent='Пароли не совпадают';return}save.disabled=true;try{const r=await fetch('/api/setup/employee/password',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:x.name,password:p.value})});status.textContent=r.ok?'Пароль изменён':'Не удалось изменить пароль. Проверьте требования ERPNext. Код: '+r.status;if(r.ok){p.value='';q.value=''}}catch(e){status.textContent='Ошибка подключения'}finally{save.disabled=false}}};row.insertCell().append(...(x.system_admin?[roles,work,access]:[b,edit,roles,work,access,password]))}}$('adminTable').replaceChildren(t);if(!(data[active]||[]).length){const p=document.createElement('p');p.textContent='Нет записей';$('adminTable').append(p)}}for(const [id,s] of Object.entries(specs)){const b=document.createElement('button');b.dataset.tab=id;b.textContent=s[0];b.onclick=()=>{active=id;render()};$('adminNav').append(b)}async function load(){if(!key.value&&!window.localTest)return;try{const r=await fetch('/api/setup/dashboard',{headers:{'X-Setup-Key':encodeURIComponent(key.value)}}),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));data=d;prepareNew();$('adminStatus').textContent='ERPNext подключён';render()}catch(e){$('adminStatus').textContent='Не удалось загрузить данные: '+e.message.slice(0,200)}}$('editEmployee').onsubmit=async e=>{e.preventDefault();const f=$('editEmployee'),d=Object.fromEntries(new FormData(f));d.block=f.elements.namedItem('block').checked;try{const r=await fetch('/api/setup/employee/edit',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(d)});$('editEmployeeResult').textContent=JSON.stringify(await r.json())}catch(e){$('editEmployeeResult').textContent='Ошибка связи'}};$('employeeRoles').onsubmit=async e=>{e.preventDefault();const f=$('employeeRoles'),roles=['cashier','cook'].filter(n=>f.elements.namedItem(n).checked);if(!roles.length){$('employeeRolesResult').textContent=JSON.stringify({detail:'Выберите хотя бы одну роль'});return}try{const r=await fetch('/api/setup/employee/roles',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:f.elements.namedItem('employee').value,roles})});$('employeeRolesResult').textContent=JSON.stringify(await r.json())}catch(e){$('employeeRolesResult').textContent='Ошибка связи'}};function fillWorkplaces(x){const f=$('workplaceForm'),root=$('workplaceChoices');f.elements.namedItem('employee').value=x.name;root.replaceChildren();function check(parent,label,value,kind,checked){const l=document.createElement('label'),i=document.createElement('input');i.type='checkbox';i.value=value;i.dataset.kind=kind;i.checked=checked;l.append(i,document.createTextNode(' '+label));parent.append(l);return i}for(const branch of data.branches||[]){const group=document.createElement('fieldset'),saved=x.workplaces.find(w=>w.branch===branch.name),head=check(group,branch.name+' — '+(data.restaurants||[]).filter(r=>r.branch===branch.name).map(r=>r.name).join(', '),branch.name,'branch',!!saved),children=document.createElement('div');for(const room of (data.rooms||[]).filter(r=>r.branch===branch.name))check(children,room.name,room.name,'room',saved?.rooms.includes(room.name)||false);if(x.roles.includes('URY Cashier'))for(const pos of (data.pos_profiles||[]).filter(p=>p.branch===branch.name))check(children,'POS: '+pos.name,pos.name,'pos',saved?.pos_profiles.includes(pos.name)||false);group.append(children);head.onchange=()=>{children.hidden=!head.checked};head.onchange();root.append(group)}}$('workplaceForm').onsubmit=async e=>{e.preventDefault();const f=$('workplaceForm'),workplaces=[];for(const g of $('workplaceChoices').querySelectorAll('fieldset')){const b=g.querySelector('[data-kind=branch]');if(b.checked)workplaces.push({branch:b.value,rooms:[...g.querySelectorAll('[data-kind=room]:checked')].map(x=>x.value),pos_profiles:[...g.querySelectorAll('[data-kind=pos]:checked')].map(x=>x.value)})}try{const r=await fetch('/api/setup/employee/workplaces',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({employee:f.elements.namedItem('employee').value,workplaces})});$('workplaceFormResult').textContent=JSON.stringify(await r.json())}catch(e){$('workplaceFormResult').textContent='Ошибка связи'}};function fillNew(s,rows){s.replaceChildren();for(const x of rows){const o=document.createElement('option');o.value=x.name;o.textContent=x.name;s.append(o)}}function prepareNew(){const room=$('newRoom'),w=$('newWarehouse');fillNew(room.elements.namedItem('branch'),data.branches||[]);const company=w.elements.namedItem('company');fillNew(company,data.companies||[]);company.onchange=()=>fillNew(w.elements.namedItem('parent'),(data.warehouses||[]).filter(x=>x.is_group&&x.company===company.value));company.onchange()}for(const [id,endpoint] of [['newRoom','room'],['newWarehouse','warehouse']]){$(id).onsubmit=async e=>{e.preventDefault();const f=$(id),b=f.querySelector('button');b.disabled=true;try{const d=Object.fromEntries(new FormData(f));if(id==='newWarehouse')d.is_group=f.elements.namedItem('is_group').checked;const r=await fetch('/api/setup/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(d)});$(id+'Result').textContent=JSON.stringify(await r.json());if(r.ok)f.elements.namedItem('name').value=''}catch(e){$(id+'Result').textContent='Ошибка связи'}finally{b.disabled=false}}}const outputs={workplaceForm:'workplaceFormResult',employeeRoles:'employeeRolesResult',editEmployee:'editEmployeeResult',newRoom:'newRoomResult',newWarehouse:'newWarehouseResult',setup:'setupResult',employee:'employeeResult',branchForm:'branchResult',restaurantForm:'restaurantResult',createPOS:'createPOSResult',employeeRoom:'employeeRoomResult'};function open(id,title,employee){$('modalTitle').textContent=title;$('modalStatus').textContent='';$('modalDetails').hidden=true;for(const n of (id==='createPOS'?['posOptionsForm',id]:[id])){const el=$(n),marker=document.createComment(n);el.before(marker);moved.push([el,marker]);$('modalBody').append(el)}if(employee){const s=$(id).elements.namedItem('employee');s.value=employee;s.dispatchEvent(new Event('change'))}dialog.showModal()}dialog.addEventListener('close',()=>{for(const [el,marker] of moved)marker.replaceWith(el);moved=[]});$('modalClose').onclick=()=>dialog.close();$('adminAdd').onclick=()=>open(specs[active][3],'Добавить: '+specs[active][0]);for(const [id,out] of Object.entries(outputs)){const f=$(id),old=f.onsubmit;f.onsubmit=async e=>{await old(e);const raw=$(out).textContent;try{const d=JSON.parse(raw);if(d.detail){$('modalStatus').textContent=d.detail.proposals?'Выберите бухгалтерские счета и подтвердите.':'Не удалось сохранить';$('modalError').textContent=JSON.stringify(d,null,2);$('modalDetails').hidden=false}else{$('modalStatus').textContent='Сохранено';await load();if(dialog.open)dialog.close()}}catch(e){$('modalStatus').textContent=raw||'Ошибка связи'}}}const connect=$('sessionConnect');let busy=false;async function initialize(){if(busy||(!key.value&&!window.localTest))return;busy=true;connect.disabled=true;try{sessionStorage.setItem('srSetupKey',key.value);await load();await window.refreshSetup()}finally{busy=false;connect.disabled=false}}connect.onclick=initialize;render();initialize()})();</script></html>"""

from pydantic import BaseModel, Field
from datetime import date
import secrets
from fastapi import Header

class SetupInput(BaseModel):
    company_name: str = Field(min_length=1, max_length=100)
    company_abbr: str = Field(pattern=r"^[A-Z0-9]{2,5}$")
    bank_account: str = Field(min_length=1, max_length=100)
    chart_of_accounts: str = Field(min_length=1)
    fy_start_date: date
    fy_end_date: date
    confirm: bool = False

@app.post("/api/setup/company")
async def setup_company(data: SetupInput, x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    if not data.confirm or data.fy_end_date <= data.fy_start_date:
        raise HTTPException(400, "Confirmation and valid fiscal dates required")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=180) as client:
            response = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            response.raise_for_status()
            stage = "existing companies"
            response = await client.get("/api/resource/Company", params={"fields": '["name"]', "limit_page_length": 1})
            response.raise_for_status()
            if response.json()["data"]:
                raise HTTPException(409, "Company already exists; inspect current setup before retrying")
            stage = "ERPNext setup wizard"
            args = data.model_dump(mode="json", exclude={"confirm"})
            args.update(country="Luxembourg", currency="EUR", timezone="Europe/Luxembourg", language="English", lang="English", domain="Retail", setup_demo=0, enable_telemetry=0)
            response = await client.post("/api/method/frappe.desk.page.setup_wizard.setup_wizard.setup_complete", json={"args": args})
            response.raise_for_status()
            return {"wizard": response.json().get("message"), "next": "Run preflight again before URY configuration"}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage": stage, "error_type": type(exc).__name__})

from typing import Literal
from pydantic import SecretStr

class EmployeeInput(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=140)
    password: SecretStr
    roles: list[Literal["cashier", "cook"]] = Field(min_length=1, max_length=2)

@app.post("/api/setup/employee")
async def setup_employee(data: EmployeeInput, x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    if len(data.password.get_secret_value()) < 12:
        raise HTTPException(400, "Password must have at least 12 characters")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            response = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            response.raise_for_status()
            stage = "role discovery"
            response = await client.get("/api/resource/Role", params={"fields": '["name"]', "filters": '[["name","like","URY%"]]', "limit_page_length": 100})
            response.raise_for_status()
            available = {x["name"] for x in response.json()["data"]}
            # Do not guess kitchen privileges or assign an administrative role.
            mapping = {"cashier": "URY Cashier", "cook": "SmartRestaurant Cook"}
            if "cook" in data.roles:
                stage = "discover kitchen role"
                response = await client.get("/api/resource/Role/SmartRestaurant%20Cook")
                if response.status_code == 404:
                    stage = "create kitchen role"
                    response = await client.post("/api/resource/Role", json={"role_name": "SmartRestaurant Cook", "desk_access": 0})
                response.raise_for_status()
                available.add("SmartRestaurant Cook")
            stage = "role discovery"
            roles = sorted({mapping[x] for x in data.roles})
            if not set(roles).issubset(available):
                raise HTTPException(409, {"stage": stage, "missing_roles": sorted(set(roles)-available), "available_ury_roles": sorted(available)})
            stage = "create disabled employee"
            response = await client.post("/api/resource/User", json={"email": data.email.lower(), "first_name": data.first_name, "enabled": 0, "user_type": "System User", "send_welcome_email": 0, "new_password": data.password.get_secret_value(), "roles": [{"role": x} for x in roles]})
            response.raise_for_status()
            return {"user": response.json()["data"]["name"], "roles": roles, "enabled": False, "next": "Assign branch and verify permissions before enabling"}
    except httpx.HTTPStatusError as exc:
        try:
            payload = exc.response.json()
        except ValueError:
            payload = {}
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code, "exception_type": payload.get("exc_type"), "server_messages": str(payload.get("_server_messages", ""))[:2000].replace(data.password.get_secret_value(), "[redacted]")})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage": stage, "error_type": type(exc).__name__})

from urllib.parse import quote

class BranchSetup(BaseModel):
    branch: str = Field(min_length=1, max_length=100)
    room: str = Field(min_length=1, max_length=100)
    employee: str = Field(min_length=1, max_length=140)

@app.post("/api/setup/branch")
async def branch_setup(data: BranchSetup, x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    stage = "login"
    completed = []
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            res = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            def path(dt, name=None):
                return "/api/resource/" + quote(dt, safe="") + ("/" + quote(name, safe="") if name else "")
            async def get(dt, name):
                res = await client.get(path(dt, name))
                if res.status_code == 404:
                    return None
                res.raise_for_status()
                return res.json()["data"]
            async def create(dt, values):
                res = await client.post(path(dt), json=values)
                res.raise_for_status()
                return res.json()["data"]
            stage = "validate employee"
            employee = await get("User", data.employee.lower())
            if not employee or "URY Cashier" not in {x["role"] for x in employee.get("roles", [])}:
                raise HTTPException(409, "Existing cashier required")
            stage = "check existing records"
            branch = await get("Branch", data.branch)
            room = await get("URY Room", data.room)
            if room and room.get("branch") != data.branch:
                raise HTTPException(409, "Room belongs to another branch")
            if branch and not any(x.get("user") == employee["name"] for x in branch.get("user", [])):
                raise HTTPException(409, "Existing branch has different staff")
            stage = "create branch"
            if not branch:
                branch = await create("Branch", {"branch": data.branch, "user": [{"user": employee["name"]}]})
            completed.append(branch["name"])
            stage = "create room"
            if not room:
                room = await create("URY Room", {"name": data.room, "__newname": data.room, "branch": branch["name"]})
            completed.append(room["name"])
            return {"branch": branch["name"], "room": room["name"], "employee": employee["name"], "next": "Restaurant and POS configuration"}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code, "completed": completed})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage": stage, "error_type": type(exc).__name__, "completed": completed})

class RestaurantSetup(BaseModel):
    company: str
    branch: str
    room: str
    restaurant: str
    prefix: str = Field(pattern=r"^[A-Z0-9]{2,12}$")

@app.post("/api/setup/restaurant")
async def restaurant_setup(data: RestaurantSetup, x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            res = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            def path(dt, name):
                return "/api/resource/" + quote(dt, safe="") + "/" + quote(name, safe="")
            stage = "validate company and branch"
            for dt, name in [("Company", data.company), ("Branch", data.branch)]:
                res = await client.get(path(dt, name))
                res.raise_for_status()
            stage = "validate room"
            res = await client.get(path("URY Room", data.room))
            res.raise_for_status()
            if res.json()["data"].get("branch") != data.branch:
                raise HTTPException(409, "Room belongs to another branch")
            stage = "check restaurant"
            res = await client.get(path("URY Restaurant", data.restaurant))
            if res.status_code == 404:
                stage = "create restaurant"
                res = await client.post("/api/resource/URY%20Restaurant", json={"name": data.restaurant, "__newname": data.restaurant, "company": data.company, "branch": data.branch, "default_room": data.room, "invoice_series_prefix": data.prefix})
            res.raise_for_status()
            doc = res.json()["data"]
            if any(doc.get(k) != v for k,v in {"company": data.company, "branch": data.branch, "default_room": data.room, "invoice_series_prefix": data.prefix}.items()):
                raise HTTPException(409, "Restaurant configuration differs from requested values")
            return {"restaurant": doc["name"], "branch": data.branch, "room": data.room, "next": "POS configuration"}
    except httpx.HTTPStatusError as exc:
        try:
            payload = exc.response.json()
        except ValueError:
            payload = {}
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code, "exception_type": payload.get("exc_type"), "server_messages": str(payload.get("_server_messages", ""))[:2000]})

@app.get("/api/setup/restaurant/options")
async def restaurant_options(x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            res = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            result = {}
            for label, dt, fields in [("companies", "Company", '["name"]'), ("branches", "Branch", '["name"]'), ("rooms", "URY Room", '["name","branch"]')]:
                stage = "load " + label
                rows = []
                while True:
                    res = await client.get("/api/resource/" + quote(dt, safe=""), params={"fields": fields, "limit_start": len(rows), "limit_page_length": 100, "order_by": "name asc"})
                    res.raise_for_status()
                    page = res.json()["data"]
                    rows.extend(page)
                    if len(page) < 100:
                        break
                result[label] = rows
            return result
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, {"stage": stage, "upstream_status": exc.response.status_code})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage": stage, "error_type": type(exc).__name__})

@app.get("/api/setup/pos/options")
async def pos_options(company: str, x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            res = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage = "company"
            res = await client.get("/api/resource/Company/" + quote(company, safe=""))
            res.raise_for_status()
            doc = res.json()["data"]
            result = {"company": company, "currency": doc.get("default_currency"), "defaults": {k: doc.get(k) for k in ["write_off_account", "cost_center", "default_cash_account", "default_bank_account"]}}
            import json
            for label, dt, fields, filters in [
                ("restaurants", "URY Restaurant", ["name","branch","default_room"], [["company","=",company]]),
                ("warehouses", "Warehouse", ["name"], [["company","=",company],["is_group","=",0]]),
                ("accounts", "Account", ["name","account_type","root_type"], [["company","=",company],["is_group","=",0]]),
                ("cost_centers", "Cost Center", ["name"], [["company","=",company],["is_group","=",0]]),
                ("payment_methods", "Mode of Payment", ["name","type"], [["enabled","=",1]]),
                ("price_lists", "Price List", ["name","currency"], [["selling","=",1],["enabled","=",1]])
            ]:
                stage = "load " + label
                rows = []
                while True:
                    res = await client.get("/api/resource/" + quote(dt, safe=""), params={"fields":json.dumps(fields),"filters":json.dumps(filters),"limit_start":len(rows),"limit_page_length":100,"order_by":"name asc"})
                    res.raise_for_status()
                    page = res.json()["data"]
                    rows.extend(page)
                    if len(page) < 100:
                        break
                result[label] = rows
            return result
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502, {"stage":stage,"upstream_status":exc.response.status_code})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage":stage,"error_type":type(exc).__name__})

class POSSetup(BaseModel):
    company: str
    restaurant: str
    name: str
    warehouse: str
    price_list: str
    payments: list[str] = Field(min_length=1)
    payment_accounts: dict[str, str] = Field(default_factory=dict)

@app.post("/api/setup/pos")
async def setup_pos(data: POSSetup, x_setup_key: str = Header(default="")):
    options = await pos_options(data.company, x_setup_key)
    restaurant = next((x for x in options["restaurants"] if x["name"] == data.restaurant), None)
    if not restaurant or data.warehouse not in {x["name"] for x in options["warehouses"]} or data.price_list not in {x["name"] for x in options["price_lists"] if x["currency"] == options["currency"]}:
        raise HTTPException(400, "Invalid restaurant, warehouse or price list")
    defaults = options["defaults"]
    if not defaults["write_off_account"] or not defaults["cost_center"]:
        raise HTTPException(409, "Company accounting defaults missing")
    if len(set(data.payments)) != len(data.payments) or not set(data.payments).issubset({x["name"] for x in options["payment_methods"]}):
        raise HTTPException(400, "Invalid payment methods")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            res = await client.post("/api/method/login", data={"usr": os.environ.get("ERPNEXT_USER", "Administrator"), "pwd": os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            def path(dt, name):
                return "/api/resource/" + quote(dt, safe="") + "/" + quote(name, safe="")
            stage = "validate payment accounts"
            missing = []
            proposals = {}
            pending = []
            for method in data.payments:
                res = await client.get(path("Mode of Payment", method))
                res.raise_for_status()
                if not any(x.get("company") == data.company and x.get("default_account") in {a["name"] for a in options["accounts"]} for x in res.json()["data"].get("accounts", [])):
                    doc = res.json()["data"]
                    rows = doc.get("accounts", [])
                    if any(x.get("company") == data.company for x in rows):
                        raise HTTPException(409, "Existing invalid payment account requires review")
                    kind = doc.get("type")
                    allowed = [a["name"] for a in options["accounts"] if a["account_type"] == kind and kind in ("Cash", "Bank")]
                    selected = data.payment_accounts.get(method)
                    if selected not in allowed:
                        missing.append(method)
                        proposals[method] = {"accounts": allowed, "suggested": defaults.get("default_cash_account" if kind == "Cash" else "default_bank_account")}
                    else:
                        pending.append((method, rows, selected))
            if missing:
                raise HTTPException(409, {"stage":stage,"missing_payment_accounts":missing,"proposals":proposals})
            stage = "load branch users"
            res = await client.get(path("Branch", restaurant["branch"]))
            res.raise_for_status()
            users = []
            for row in res.json()["data"].get("user", []):
                res = await client.get(path("User", row["user"]))
                res.raise_for_status()
                if "URY Cashier" in {x["role"] for x in res.json()["data"].get("roles", [])}:
                    import json
                    stage = "check cashier default POS"
                    existing = await client.get("/api/resource/POS%20Profile%20User", params={"fields":json.dumps(["parent"]),"filters":json.dumps([["user","=",row["user"]],["default","=",1],["parenttype","=","POS Profile"]]),"parent":"POS Profile","limit_page_length":1})
                    existing.raise_for_status()
                    users.append({"user":row["user"],"default":int(not existing.json()["data"])})
            if not users:
                raise HTTPException(409, "No assigned cashier")
            stage = "check POS profile"
            res = await client.get(path("POS Profile", data.name))
            if res.status_code != 404:
                res.raise_for_status()
                raise HTTPException(409, "POS profile already exists; no changes made")
            stage = "save confirmed payment accounts"
            for method, rows, selected in pending:
                res = await client.put(path("Mode of Payment", method), json={"accounts": rows + [{"company":data.company,"default_account":selected}]})
                res.raise_for_status()
            stage = "create POS profile"
            res = await client.post("/api/resource/POS%20Profile", json={"name":data.name,"__newname":data.name,"company":data.company,"branch":restaurant["branch"],"restaurant":data.restaurant,"warehouse":data.warehouse,"currency":options["currency"],"selling_price_list":data.price_list,"write_off_account":defaults["write_off_account"],"write_off_cost_center":defaults["cost_center"],"cost_center":defaults["cost_center"],"write_off_limit":1,"payments":[{"mode_of_payment":m,"default":int(i==0),"allow_in_returns":1} for i,m in enumerate(data.payments)],"applicable_for_users":users})
            res.raise_for_status()
            return {"pos_profile":res.json()["data"]["name"],"users":users,"next":"Verify permissions and activate employee"}
    except httpx.HTTPStatusError as exc:
        try:
            payload = exc.response.json()
        except ValueError:
            payload = {}
        raise HTTPException(502, {"stage":stage,"upstream_status":exc.response.status_code,"exception_type":payload.get("exc_type"),"server_messages":str(payload.get("_server_messages",""))[:2000]})
    except (httpx.RequestError, KeyError, ValueError) as exc:
        raise HTTPException(502, {"stage":stage,"error_type":type(exc).__name__})

@app.get("/api/setup/employees")
async def list_employees(x_setup_key: str = Header(default="")):
    key = os.environ.get("SETUP_KEY", "")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403, "Invalid setup key")
    import json
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"), timeout=30) as client:
            res = await client.post("/api/method/login", data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            async def records(dt, fields):
                nonlocal stage
                stage = "list " + dt
                rows = []
                while True:
                    res = await client.get("/api/resource/"+quote(dt,safe=""),params={"fields":json.dumps(fields),"limit_start":len(rows),"limit_page_length":100,"order_by":"name asc"})
                    res.raise_for_status()
                    page = res.json()["data"]
                    rows.extend(page)
                    if len(page)<100:
                        return rows
            async def doc(dt,name):
                nonlocal stage
                stage = "read " + dt
                res = await client.get("/api/resource/"+quote(dt,safe="")+"/"+quote(name,safe=""))
                res.raise_for_status()
                return res.json()["data"]
            employees = []
            for row in await records("User",["name","first_name","enabled"]):
                if row["name"] == "Guest":
                    continue
                user = await doc("User",row["name"])
                roles = sorted(x["role"] for x in user.get("roles",[]))
                if row["name"] != "Administrator" and not set(roles).intersection({"URY Cashier","SmartRestaurant Cook"}):
                    continue
                if row["name"] == "Administrator":
                    roles=admin_test_roles()
                employees.append({**row,"system_admin":row["name"]=="Administrator","id":row["name"],"email":user.get("email",row["name"]),"last_name":user.get("last_name") or "","username":user.get("username") or "","full_name":user.get("full_name") or row["first_name"],"roles":roles,"branches":[],"pos_profiles":[]})
            by_name = {x["name"]:x for x in employees}
            for row in await records("Branch",["name"]):
                branch = await doc("Branch",row["name"])
                for member in branch.get("user",[]):
                    if member.get("user") in by_name:
                        by_name[member["user"]]["branches"].append({"branch":row["name"],"room":member.get("room")})
            for row in await records("POS Profile",["name"]):
                profile = await doc("POS Profile",row["name"])
                for member in profile.get("applicable_for_users",[]):
                    if member.get("user") in by_name:
                        by_name[member["user"]]["pos_profiles"].append({"name":row["name"],"branch":profile.get("branch"),"default":member.get("default",0)})
            for employee in employees:
                saved=stored_assignments(employee["name"])
                employee["workplaces"]=saved if saved is not None else [{"branch":b["branch"],"rooms":[b["room"]] if b.get("room") else [],"pos_profiles":[p["name"] for p in employee["pos_profiles"] if p["branch"]==b["branch"]]} for b in employee["branches"]]
            return {"employees":employees}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except (httpx.RequestError,KeyError,ValueError) as exc:
        raise HTTPException(502,{"stage":stage,"error_type":type(exc).__name__})

class EmployeeRoom(BaseModel):
    employee: str
    branch: str
    room: str

@app.post("/api/setup/employee/room")
async def assign_employee_room(data: EmployeeRoom, x_setup_key: str = Header(default="")):
    overview = await list_employees(x_setup_key)
    employee = next((x for x in overview["employees"] if x["name"] == data.employee), None)
    if not employee or data.branch not in {x["branch"] for x in employee["branches"]}:
        raise HTTPException(400,"Employee is not assigned to this branch")
    stage = "login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res = await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            def path(dt,name):
                return "/api/resource/"+quote(dt,safe="")+"/"+quote(name,safe="")
            stage = "validate room"
            res = await client.get(path("URY Room",data.room))
            res.raise_for_status()
            if res.json()["data"].get("branch") != data.branch:
                raise HTTPException(400,"Room belongs to another branch")
            stage = "read branch"
            res = await client.get(path("Branch",data.branch))
            res.raise_for_status()
            rows = res.json()["data"].get("user",[])
            matches = [x for x in rows if x.get("user")==data.employee]
            if len(matches)!=1:
                raise HTTPException(409,"Expected exactly one branch assignment")
            matches[0]["room"]=data.room
            stage = "save room assignment"
            res = await client.put(path("Branch",data.branch),json={"user":rows})
            res.raise_for_status()
            return {"employee":data.employee,"branch":data.branch,"room":data.room,"next":"Verify effective permissions before activation"}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except (httpx.RequestError,KeyError,ValueError) as exc:
        raise HTTPException(502,{"stage":stage,"error_type":type(exc).__name__})

@app.get("/api/setup/dashboard")
async def dashboard(x_setup_key: str = Header(default="")):
    data = await restaurant_options(x_setup_key)
    data.update(await list_employees(x_setup_key))
    import json
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            for label,dt,fields in [
                ("companies","Company",["name","abbr","default_currency"]),
                ("warehouses","Warehouse",["name","company","is_group"]),
                ("restaurants","URY Restaurant",["name","branch","company","default_room"]),
                ("pos_profiles","POS Profile",["name","company","branch","warehouse","currency"])
            ]:
                rows=[]
                while True:
                    res=await client.get("/api/resource/"+quote(dt,safe=""),params={"fields":json.dumps(fields),"limit_start":len(rows),"limit_page_length":100,"order_by":"name asc"})
                    res.raise_for_status()
                    page=res.json()["data"]
                    rows.extend(page)
                    if len(page)<100: break
                data[label]=rows
            return data
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":"dashboard","upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,"ERPNext connection failed")

class RoomInput(BaseModel):
    name: str = Field(min_length=1,max_length=140)
    branch: str

class WarehouseInput(BaseModel):
    name: str = Field(min_length=1,max_length=100)
    company: str
    parent: str
    is_group: bool = False

@app.post("/api/setup/room")
async def create_room(data: RoomInput, x_setup_key: str = Header(default="")):
    options = await restaurant_options(x_setup_key)
    if data.branch not in {x["name"] for x in options["branches"]}:
        raise HTTPException(400,"Unknown branch")
    return await create_setup_record("URY Room",{"name":data.name,"__newname":data.name,"branch":data.branch})

@app.post("/api/setup/warehouse")
async def create_warehouse(data: WarehouseInput, x_setup_key: str = Header(default="")):
    options = await dashboard(x_setup_key)
    if not any(x["name"]==data.parent and x["company"]==data.company and x["is_group"] for x in options["warehouses"]):
        raise HTTPException(400,"Parent must be a warehouse group of the selected company")
    return await create_setup_record("Warehouse",{"warehouse_name":data.name,"company":data.company,"parent_warehouse":data.parent,"is_group":int(data.is_group)})

async def create_setup_record(dt, payload):
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            res=await client.post("/api/resource/"+quote(dt,safe=""),json=payload)
            res.raise_for_status()
            return {"name":res.json()["data"]["name"]}
    except httpx.HTTPStatusError as exc:
        try:
            d=exc.response.json()
        except ValueError:
            d={}
        raise HTTPException(502,{"stage":"create "+dt,"upstream_status":exc.response.status_code,"server_messages":str(d.get("_server_messages",""))[:2000]})
    except httpx.RequestError:
        raise HTTPException(502,"ERPNext connection failed")

class EmployeeEdit(BaseModel):
    employee: str
    first_name: str = Field(min_length=1,max_length=100)
    last_name: str = Field(default="",max_length=100)
    username: str = Field(default="",max_length=100)
    block: bool = False

@app.post("/api/setup/employee/edit")
async def edit_employee(data: EmployeeEdit,x_setup_key: str = Header(default="")):
    if data.employee=="Administrator":
        raise HTTPException(403,"System administrator profile is protected")
    overview=await list_employees(x_setup_key)
    if not any(x["name"]==data.employee for x in overview["employees"]):
        raise HTTPException(404,"Unknown employee")
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            payload={"first_name":data.first_name,"last_name":data.last_name,"username":data.username}
            if data.block:
                payload["enabled"]=0
            res=await client.put("/api/resource/User/"+quote(data.employee,safe=""),json=payload)
            res.raise_for_status()
            return {"id":data.employee,"saved":True}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":"edit employee","upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,"ERPNext connection failed")

class EmployeeRoleEdit(BaseModel):
    employee: str
    roles: list[Literal["cashier","cook"]] = Field(min_length=1,max_length=2)

@app.post("/api/setup/employee/roles")
async def edit_employee_roles(data: EmployeeRoleEdit,x_setup_key: str = Header(default="")):
    overview=await list_employees(x_setup_key)
    employee=next((x for x in overview["employees"] if x["name"]==data.employee),None)
    if not employee:
        raise HTTPException(404,"Unknown employee")
    mapping={"cashier":"URY Cashier","cook":"SmartRestaurant Cook"}
    wanted={mapping[x] for x in data.roles}
    if data.employee=="Administrator":
        import json
        with closing(assignment_db()) as db:
            with db:
                db.execute("CREATE TABLE IF NOT EXISTS admin_test_roles (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
                db.execute("INSERT INTO admin_test_roles(id,payload) VALUES (1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload",(json.dumps(sorted(wanted)),))
        return {"id":data.employee,"roles":sorted(wanted),"enabled":True}
    if "cashier" not in data.roles and employee["pos_profiles"]:
        raise HTTPException(409,"Remove POS assignments before removing cashier role")
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            for role in sorted(wanted):
                res=await client.get("/api/resource/Role/"+quote(role,safe=""))
                if res.status_code==404 and role=="SmartRestaurant Cook":
                    res=await client.post("/api/resource/Role",json={"role_name":role,"desk_access":0})
                res.raise_for_status()
            path="/api/resource/User/"+quote(data.employee,safe="")
            res=await client.get(path)
            res.raise_for_status()
            user=res.json()["data"]
            current={x["role"] for x in user.get("roles",[])}
            if current-set(mapping.values()):
                raise HTTPException(409,"Unexpected additional roles: review in ERPNext")
            res=await client.put(path,json={"roles":[{"role":x} for x in sorted(wanted)],"enabled":0})
            res.raise_for_status()
            return {"id":data.employee,"roles":sorted(wanted),"enabled":False}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":"edit roles","upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,"ERPNext connection failed")

import sqlite3
from contextlib import closing

def assignment_db():
    directory=os.environ.get("SMARTRESTAURANT_DATA","/data")
    os.makedirs(directory,exist_ok=True)
    try:
        db=sqlite3.connect(os.path.join(directory,"assignments.sqlite3"),timeout=15)
    except sqlite3.Error:
        raise HTTPException(503,{"stage":"local assignment storage","error":"Cannot open SQLite database; check data volume permissions"})
    db.execute("CREATE TABLE IF NOT EXISTS assignments (employee TEXT PRIMARY KEY, payload TEXT NOT NULL)")
    return db

def stored_assignments(employee):
    import json
    with closing(assignment_db()) as db:
        row=db.execute("SELECT payload FROM assignments WHERE employee=?",(employee,)).fetchone()
        return json.loads(row[0]) if row else None

class Workplace(BaseModel):
    branch: str
    rooms: list[str] = Field(default_factory=list)
    pos_profiles: list[str] = Field(default_factory=list)

class WorkplaceEdit(BaseModel):
    employee: str
    workplaces: list[Workplace]

@app.post("/api/setup/employee/workplaces")
async def save_workplaces(data: WorkplaceEdit,x_setup_key: str = Header(default="")):
    options=await dashboard(x_setup_key)
    employee=next((x for x in options["employees"] if x["name"]==data.employee),None)
    if not employee:
        raise HTTPException(404,"Unknown employee")
    seen=set()
    for w in data.workplaces:
        if w.branch in seen or w.branch not in {x["name"] for x in options["branches"]}:
            raise HTTPException(400,"Unknown or duplicate branch")
        seen.add(w.branch)
        if not set(w.rooms).issubset({x["name"] for x in options["rooms"] if x["branch"]==w.branch}):
            raise HTTPException(400,"Invalid room assignment")
        if not set(w.pos_profiles).issubset({x["name"] for x in options["pos_profiles"] if x["branch"]==w.branch}):
            raise HTTPException(400,"Invalid POS assignment")
        if w.pos_profiles and "URY Cashier" not in employee["roles"]:
            raise HTTPException(400,"POS requires cashier role")
    import json
    payload=[w.model_dump() for w in data.workplaces]
    with closing(assignment_db()) as db:
        with db:
            db.execute("INSERT INTO assignments(employee,payload) VALUES (?,?) ON CONFLICT(employee) DO UPDATE SET payload=excluded.payload",(data.employee,json.dumps(payload)))
    return {"id":data.employee,"saved":True,"workplaces":payload}


def local_test_mode():
    return os.environ.get("SMARTRESTAURANT_LOCAL_TEST", "0") == "1"

def setup_key_matches(expected: str, supplied: str) -> bool:
    from urllib.parse import unquote
    expected_bytes = expected.encode("utf-8")
    return secrets.compare_digest(expected_bytes, supplied.encode("utf-8")) or secrets.compare_digest(expected_bytes, unquote(supplied).encode("utf-8"))

@app.get("/api/setup/employee/readiness")
async def employee_readiness(employee: str,x_setup_key: str = Header(default="")):
    options=await dashboard(x_setup_key)
    u=next((x for x in options["employees"] if x["name"]==employee),None)
    if not u:
        raise HTTPException(404,"Unknown employee")
    checks=[]
    def check(label,ok):
        checks.append({"label":label,"ok":bool(ok)})
    roles=set(u["roles"])
    check("Только предусмотренные рабочие роли",roles and roles.issubset({"URY Cashier","SmartRestaurant Cook"}))
    check("Назначено рабочее место",u["workplaces"])
    for w in u["workplaces"]:
        branch=w["branch"]
        check("Филиал: "+branch,any(b["name"]==branch for b in options["branches"]))
        check("Штатная привязка URY: "+branch,any(b["branch"]==branch for b in u["branches"]))
        check("Залы: "+branch,bool(w["rooms"]) and set(w["rooms"]).issubset({r["name"] for r in options["rooms"] if r["branch"]==branch}))
        if "URY Cashier" in roles:
            check("Кассы: "+branch,bool(w["pos_profiles"]) and set(w["pos_profiles"]).issubset({p["name"] for p in options["pos_profiles"] if p["branch"]==branch}))
            check("Штатные назначения касс: "+branch,set(w["pos_profiles"]).issubset({p["name"] for p in u["pos_profiles"] if p["branch"]==branch}))
    if "URY Cashier" in roles:
        check("Основная касса ERPNext",sum(bool(p["default"]) for p in u["pos_profiles"])==1)
    if employee!="Administrator":
        preview=await employee_sync_preview(employee,x_setup_key)
        check("Нет лишних штатных назначений",preview["in_sync"])
        check("Один филиал для штатного URY",len(u["workplaces"])==1)
        stage="read permission configuration"
        try:
            async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
                res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
                res.raise_for_status()
                res=await client.get("/api/resource/User/"+quote(employee,safe=""))
                res.raise_for_status()
                user=res.json()["data"]
                check("Нет профиля дополнительных ролей",not user.get("role_profile_name") and not user.get("role_profiles"))
                check("Тип учётной записи System User",user.get("user_type")=="System User")
                for role in sorted(roles):
                    res=await client.get("/api/resource/Role/"+quote(role,safe=""))
                    res.raise_for_status()
                    check("Роль существует и не отключена: "+role,not res.json()["data"].get("disabled"))
        except httpx.HTTPStatusError as exc:
            raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
        except httpx.RequestError:
            raise HTTPException(502,{"stage":stage,"error":"ERPNext connection failed"})
    return {"checks":checks,"configuration_ready":all(x["ok"] for x in checks),"enabled":bool(u["enabled"]),"permissions_verified":False}

@app.get("/api/setup/employee/sync-preview")
async def employee_sync_preview(employee: str,x_setup_key: str = Header(default="")):
    options=await dashboard(x_setup_key)
    u=next((x for x in options["employees"] if x["name"]==employee),None)
    if not u:
        raise HTTPException(404,"Unknown employee")
    changes=[]
    warnings=[]
    native={b["branch"]:b for b in u["branches"]}
    native_pos={p["name"] for p in u["pos_profiles"]}
    desired_branches={w["branch"] for w in u["workplaces"]}
    desired_pos=set()
    for w in u["workplaces"]:
        branch=w["branch"]
        if branch not in {b["name"] for b in options["branches"]}:
            warnings.append("Не существует филиал: "+branch)
            continue
        valid_rooms={r["name"] for r in options["rooms"] if r["branch"]==branch}
        if not set(w["rooms"]).issubset(valid_rooms):
            warnings.append("Недействительные залы: "+branch)
            continue
        current=native.get(branch)
        room=current.get("room") if current else None
        if not current or room not in w["rooms"]:
            changes.append({"type":"branch","branch":branch,"room_options":w["rooms"],"current_room":room})
        valid_pos={p["name"] for p in options["pos_profiles"] if p["branch"]==branch}
        if not set(w["pos_profiles"]).issubset(valid_pos):
            warnings.append("Недействительные кассы: "+branch)
            continue
        desired_pos.update(w["pos_profiles"])
        for p in w["pos_profiles"]:
            if p not in native_pos:
                changes.append({"type":"pos_add","name":p,"branch":branch})
    for b in sorted(set(native)-desired_branches):
        changes.append({"type":"branch_remove","branch":b})
    for p in sorted(native_pos-desired_pos):
        changes.append({"type":"pos_remove","name":p})
    if len(desired_branches)>1:
        warnings.append("URY может автоматически выбирать один филиал; переключение требует отдельной проверки.")
    return {"changes":changes,"warnings":warnings,"in_sync":not changes and not warnings}

class SyncRoomInput(BaseModel):
    employee: str
    branch: str
    room: str

@app.post("/api/setup/employee/sync-room")
async def sync_employee_room(data: SyncRoomInput,x_setup_key: str = Header(default="")):
    overview=await list_employees(x_setup_key)
    u=next((x for x in overview["employees"] if x["name"]==data.employee),None)
    if not u:
        raise HTTPException(404,"Unknown employee")
    if u["enabled"]:
        raise HTTPException(409,"Disable employee before synchronization")
    w=next((x for x in u["workplaces"] if x["branch"]==data.branch),None)
    if not w or data.room not in w["rooms"]:
        raise HTTPException(400,"Room is not an approved workplace")
    if data.branch in {b["branch"] for b in u["branches"]}:
        await assign_employee_room(EmployeeRoom(employee=data.employee,branch=data.branch,room=data.room),x_setup_key)
    else:
        stage="login"
        try:
            async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
                res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
                res.raise_for_status()
                stage="validate employee and room"
                res=await client.get("/api/resource/User/"+quote(data.employee,safe=""))
                res.raise_for_status()
                if res.json()["data"].get("enabled"):
                    raise HTTPException(409,"Employee must be disabled")
                res=await client.get("/api/resource/URY%20Room/"+quote(data.room,safe=""))
                res.raise_for_status()
                if res.json()["data"].get("branch")!=data.branch:
                    raise HTTPException(400,"Room belongs to another branch")
                stage="read branch"
                path="/api/resource/Branch/"+quote(data.branch,safe="")
                res=await client.get(path)
                res.raise_for_status()
                rows=res.json()["data"].get("user",[])
                if any(row.get("user")==data.employee for row in rows):
                    raise HTTPException(409,"Branch assignment changed; reload")
                stage="save branch assignment"
                res=await client.put(path,json={"user":rows+[{"user":data.employee,"room":data.room}]})
                res.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
        except httpx.RequestError:
            raise HTTPException(502,{"stage":stage,"error":"ERPNext connection failed"})
    return {"saved":True,"branch":data.branch,"room":data.room}

class SyncPOSInput(BaseModel):
    employee: str
    pos_profile: str

@app.post("/api/setup/employee/sync-pos")
async def sync_employee_pos(data: SyncPOSInput,x_setup_key: str = Header(default="")):
    options=await dashboard(x_setup_key)
    u=next((x for x in options["employees"] if x["name"]==data.employee),None)
    if not u or u["enabled"] or "URY Cashier" not in u["roles"]:
        raise HTTPException(409,"Disabled cashier required")
    p=next((x for x in options["pos_profiles"] if x["name"]==data.pos_profile),None)
    if not p or not any(w["branch"]==p["branch"] and data.pos_profile in w["pos_profiles"] for w in u["workplaces"]):
        raise HTTPException(400,"POS is not an approved workplace")
    if p["branch"] not in {b["branch"] for b in u["branches"]}:
        raise HTTPException(409,"Synchronize branch first")
    defaults=sum(bool(v["default"]) for v in u["pos_profiles"])
    if defaults>1 or (u["pos_profiles"] and defaults!=1):
        raise HTTPException(409,"Resolve existing default POS assignments first")
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="validate employee"
            res=await client.get("/api/resource/User/"+quote(data.employee,safe=""))
            res.raise_for_status()
            user=res.json()["data"]
            if user.get("enabled") or "URY Cashier" not in {v["role"] for v in user.get("roles",[])}:
                raise HTTPException(409,"Disabled cashier required")
            stage="read POS"
            path="/api/resource/POS%20Profile/"+quote(data.pos_profile,safe="")
            res=await client.get(path)
            res.raise_for_status()
            doc=res.json()["data"]
            if doc.get("branch")!=p["branch"]:
                raise HTTPException(409,"POS branch changed")
            rows=doc.get("applicable_for_users",[])
            if any(v.get("user")==data.employee for v in rows):
                return {"saved":True,"unchanged":True}
            stage="save POS assignment"
            res=await client.put(path,json={"applicable_for_users":rows+[{"user":data.employee,"default":int(defaults==0)}]})
            res.raise_for_status()
            return {"saved":True,"pos_profile":data.pos_profile}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext connection failed"})

class RemoveAssignmentInput(BaseModel):
    employee: str
    kind: Literal["branch_remove","pos_remove"]
    name: str

@app.post("/api/setup/employee/sync-remove")
async def sync_remove_assignment(data: RemoveAssignmentInput,x_setup_key: str = Header(default="")):
    options=await dashboard(x_setup_key)
    u=next((x for x in options["employees"] if x["name"]==data.employee),None)
    if not u or u["enabled"]:
        raise HTTPException(409,"Disabled employee required")
    if data.kind=="branch_remove":
        if any(w["branch"]==data.name for w in u["workplaces"]):
            raise HTTPException(409,"Branch is still approved")
        if any(p["branch"]==data.name for p in u["pos_profiles"]):
            raise HTTPException(409,"Remove POS assignments first")
        dt,field="Branch","user"
    else:
        if any(data.name in w["pos_profiles"] for w in u["workplaces"]):
            raise HTTPException(409,"POS is still approved")
        dt,field="POS Profile","applicable_for_users"
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="validate employee"
            res=await client.get("/api/resource/User/"+quote(data.employee,safe=""))
            res.raise_for_status()
            if res.json()["data"].get("enabled"):
                raise HTTPException(409,"Disable employee first")
            stage="read assignment"
            path="/api/resource/"+quote(dt,safe="")+"/"+quote(data.name,safe="")
            res=await client.get(path)
            res.raise_for_status()
            rows=res.json()["data"].get(field,[])
            matches=[v for v in rows if v.get("user")==data.employee]
            if not matches:
                return {"saved":True,"unchanged":True}
            if len(matches)!=1:
                raise HTTPException(409,"Duplicate assignment requires review")
            if data.kind=="pos_remove" and matches[0].get("default"):
                raise HTTPException(409,"Default POS cannot be removed before replacement")
            remaining=[v for v in rows if v.get("user")!=data.employee]
            if not remaining:
                raise HTTPException(409,"Cannot remove last assigned user")
            stage="remove assignment"
            res=await client.put(path,json={field:remaining})
            res.raise_for_status()
            return {"saved":True}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext connection failed"})

def admin_test_roles():
    import json
    with closing(assignment_db()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS admin_test_roles (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)")
        row=db.execute("SELECT payload FROM admin_test_roles WHERE id=1").fetchone()
        return json.loads(row[0]) if row else ["URY Cashier","SmartRestaurant Cook"]

class EmployeeActivation(BaseModel):
    employee: str
    confirm_test: Literal[True]

@app.post("/api/setup/employee/activate-test")
async def activate_employee_test(data: EmployeeActivation,x_setup_key: str = Header(default="")):
    if data.employee in ("Administrator","Guest"):
        raise HTTPException(403,"Protected account")
    readiness=await employee_readiness(data.employee,x_setup_key)
    if not readiness["configuration_ready"]:
        raise HTTPException(409,"Resolve configuration checks first")
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="read employee"
            path="/api/resource/User/"+quote(data.employee,safe="")
            res=await client.get(path)
            res.raise_for_status()
            user=res.json()["data"]
            roles={v["role"] for v in user.get("roles",[])}
            if not roles or not roles.issubset({"URY Cashier","SmartRestaurant Cook"}) or user.get("role_profile_name") or user.get("role_profiles"):
                raise HTTPException(409,"Unexpected role configuration")
            if "URY Cashier" not in roles:
                raise HTTPException(409,"Cook-only authentication is not implemented")
            stage="activate test account"
            res=await client.put(path,json={"enabled":1})
            res.raise_for_status()
            return {"enabled":True,"permissions_verified":False}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext connection failed"})

@app.get("/workspace",response_class=HTMLResponse)
def workspace():
    from html import escape
    from urllib.parse import urlsplit
    base=os.environ.get("ERPNEXT_PUBLIC_URL",os.environ.get("ERPNEXT_URL","")).rstrip("/")
    parsed=urlsplit(base)
    if parsed.scheme not in ("http","https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise HTTPException(503,"Configure ERPNEXT_PUBLIC_URL")
    links=[("Вход в ERPNext / URY",base+"/login"),("Рабочий стол ERPNext",base+"/app"),("URY",base+"/app/ury")]
    pos=os.environ.get("URY_POS_PUBLIC_URL","")
    if pos:
        p=urlsplit(pos)
        if p.scheme in ("http","https") and p.hostname and not p.username and not p.password:
            links.append(("URY POS",pos))
    cards="".join('<a target="_blank" rel="noopener noreferrer" href="'+escape(url,quote=True)+'">'+escape(label)+'</a>' for label,url in links)
    return '<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant</title><style>body{font:16px system-ui;max-width:760px;margin:50px auto;padding:20px;background:#f4f5f7;color:#18202a}a{display:block;background:white;padding:20px;margin:12px 0;border-radius:12px;color:#245b46;text-decoration:none}p{line-height:1.5}</style><h1>SmartRestaurant</h1><p>Выберите рабочий интерфейс. Для штатных приложений используется вход ERPNext.</p>'+cards+'<a href="/login">Вход сотрудника SmartRestaurant (тест)</a><a href="/">Администрирование SmartRestaurant</a><p>Единая авторизация SmartRestaurant ещё не подключена.</p></html>'

class LoginCheck(BaseModel):
    username: str = Field(min_length=1,max_length=254)
    password: SecretStr

@app.post("/api/auth/check")
async def check_native_login(data: LoginCheck, request: Request, response: Response):
    # Credential verification only; no application session is issued yet.
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=20,follow_redirects=False) as client:
            res=await client.post("/api/method/login",data={"usr":data.username,"pwd":data.password.get_secret_value()})
            if res.status_code in (401,403):
                raise HTTPException(401,"Invalid credentials or disabled account")
            if res.status_code==429:
                raise HTTPException(429,"Too many login attempts")
            res.raise_for_status()
            res=await client.get("/api/method/frappe.auth.get_logged_user")
            res.raise_for_status()
            user=res.json().get("message")
            if not isinstance(user,str) or not user or user=="Guest":
                raise HTTPException(401,"Native login not completed")
            sid=client.cookies.get("sid")
            if not sid or sid=="Guest":
                raise HTTPException(401,"Native session unavailable")
            import time
            now=time.monotonic()
            for token,entry in list(employee_sessions.items()):
                if entry[2]<=now:
                    employee_sessions.pop(token,None)
            if len(employee_sessions)>=1000:
                raise HTTPException(503,"Session capacity reached")
            employee_sessions.pop(request.cookies.get("sr_session",""),None)
            token=secrets.token_urlsafe(32)
            employee_sessions[token]=(user,sid,now+28800)
            response.set_cookie("sr_session",token,httponly=True,samesite="strict",secure=request.url.scheme=="https" or os.environ.get("SESSION_COOKIE_SECURE")=="1",max_age=28800,path="/")
            response.headers["Cache-Control"]="no-store"
            return {"authenticated":True,"user":user,"session_created":True}
    except httpx.HTTPStatusError:
        raise HTTPException(502,"Native authentication unavailable")
    except httpx.RequestError:
        raise HTTPException(502,"ERPNext connection failed")

@app.get("/login",response_class=HTMLResponse)
def employee_login_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant — Вход</title><style>body{font:16px system-ui;background:#f4f5f7;color:#18202a;display:grid;place-items:center;min-height:95vh}main{background:white;padding:32px;border-radius:16px;width:min(360px,80vw)}label,input,button{display:block;width:100%;box-sizing:border-box}input,button{padding:12px;margin:8px 0 18px;border-radius:8px;border:1px solid #ccc}button{background:#245b46;color:white;cursor:pointer}a{color:#245b46}</style><main><h1>SmartRestaurant</h1><p>Вход сотрудника</p><form id="login"><label>Логин<input name="username" autocomplete="username" required></label><label>Пароль<input name="password" type="password" autocomplete="current-password" required></label><button>Войти</button></form><p id="status" role="status"></p><a href="/workspace">Оригинальные интерфейсы ERPNext / URY</a></main><script>const f=document.getElementById('login'),s=document.getElementById('status');f.onsubmit=async e=>{e.preventDefault();const b=f.querySelector('button');b.disabled=true;s.textContent='Проверка...';try{const r=await fetch('/api/auth/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(f)))});const d=await r.json();if(r.ok&&d.session_created){location.replace('/employee');return}s.textContent=r.ok?'Учётная запись подтверждена':r.status===401?'Неверные данные или учётная запись отключена.':r.status===429?'Слишком много попыток. Попробуйте позже.':'Ошибка проверки входа.'}catch(e){s.textContent='Ошибка подключения'}finally{f.elements.namedItem('password').value='';b.disabled=false}};</script></html>"""

class EmployeePasswordEdit(BaseModel):
    employee: str
    password: SecretStr

@app.post("/api/setup/employee/password")
async def reset_employee_password(data: EmployeePasswordEdit,x_setup_key: str = Header(default="")):
    overview=await list_employees(x_setup_key)
    if data.employee in ("Administrator","Guest",os.environ.get("ERPNEXT_USER","Administrator")):
        raise HTTPException(403,"Protected account")
    if not any(x["name"]==data.employee for x in overview["employees"]):
        raise HTTPException(404,"Unknown employee")
    password=data.password.get_secret_value()
    if not 12<=len(password)<=256:
        raise HTTPException(400,"Password must contain 12 to 256 characters")
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            res=await client.put("/api/resource/User/"+quote(data.employee,safe=""),json={"new_password":password,"logout_all_sessions":1})
            if res.status_code in (400,417,422):
                raise HTTPException(400,"ERPNext rejected password or user update")
            res.raise_for_status()
            return {"saved":True}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":"reset employee password","upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,"ERPNext connection failed")

employee_sessions = {}

async def current_employee(request: Request):
    import time
    token=request.cookies.get("sr_session","")
    entry=employee_sessions.get(token)
    if not entry or entry[2]<=time.monotonic():
        employee_sessions.pop(token,None)
        raise HTTPException(401,"Session expired")
    user,sid,_=entry
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=20,cookies={"sid":sid}) as client:
            res=await client.get("/api/method/frappe.auth.get_logged_user")
            if res.status_code in (401,403) or (res.is_success and res.json().get("message")!=user):
                employee_sessions.pop(token,None)
                raise HTTPException(401,"Native session expired")
            res.raise_for_status()
    except httpx.HTTPError:
        raise HTTPException(502,"ERPNext unavailable")
    return user

@app.get("/api/auth/me")
async def employee_me(request: Request,response: Response):
    response.headers["Cache-Control"]="no-store"
    return {"user":await current_employee(request)}

@app.post("/api/auth/logout")
async def employee_logout(request: Request,response: Response):
    employee_sessions.pop(request.cookies.get("sr_session",""),None)
    response.delete_cookie("sr_session",path="/")
    return {"logged_out":True}

@app.get("/employee",response_class=HTMLResponse)
def employee_home():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant</title><style>body{font:16px system-ui;background:#f4f5f7;color:#18202a;max-width:760px;margin:50px auto;padding:24px}main{background:white;padding:28px;border-radius:16px}button{padding:12px;border:0;border-radius:8px;background:#245b46;color:white}</style><main><h1>SmartRestaurant</h1><p id="identity">Проверка сессии...</p><section id="work" hidden><p><a href="/pos">Открыть кассу SmartRestaurant</a></p><a href="/workspace">Оригинальные интерфейсы ERPNext / URY</a></section><p><button id="logout">Выйти</button></p></main><script>const s=document.getElementById('identity');async function load(){try{const r=await fetch('/api/auth/me',{cache:'no-store'});if(r.status===401){location.replace('/login');return}if(!r.ok)throw Error();const d=await r.json();s.textContent='Пользователь: '+d.user;document.getElementById('work').hidden=false}catch(e){s.textContent='Не удалось проверить сессию'}}document.getElementById('logout').onclick=async()=>{try{const r=await fetch('/api/auth/logout',{method:'POST'});if(r.ok)location.replace('/login');else throw Error()}catch(e){s.textContent='Не удалось завершить сессию'}};load();</script></html>"""

@app.get("/api/setup/catalog")
async def catalog_overview(x_setup_key: str = Header(default="")):
    key=os.environ.get("SETUP_KEY","")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403,"Invalid setup key")
    import json
    result={}
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            for dt,fields in [
                ("Item Group",["name","parent_item_group","is_group"]),
                ("Item",["name","item_name","item_group","stock_uom","disabled","is_stock_item","is_sales_item","image","description"]),
                ("Item Price",["name","item_code","price_list","price_list_rate","currency","uom","valid_from","valid_upto","customer","supplier","batch_no","packing_unit"]),
                ("Price List",["name","currency","selling","enabled"]),
                ("UOM",["name"])
            ]:
                stage="list "+dt
                rows=[]
                while True:
                    res=await client.get("/api/resource/"+quote(dt,safe=""),params={"fields":json.dumps(fields),"limit_start":len(rows),"limit_page_length":100,"order_by":"name asc"})
                    res.raise_for_status()
                    page=res.json()["data"]
                    rows.extend(page)
                    if len(page)<100:
                        break
                result[dt]=rows
            result['UOM_all']=result['UOM']
            selected=selected_uoms(result['UOM_all'])
            result['UOM']=[x for x in result['UOM_all'] if x['name'] in selected]
            return result
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

@app.get("/catalog",response_class=HTMLResponse)
def catalog_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant — Каталог</title><style>body{font:16px system-ui;margin:30px;background:#f4f5f7;color:#18202a}main{background:white;padding:24px;border-radius:12px}table{border-collapse:collapse;width:100%}td,th{padding:10px;border-bottom:1px solid #ddd;text-align:left}button{padding:10px;margin:6px}</style><main><a href="/">Администрирование</a><h1>Каталог ERPNext</h1><p><a href="/catalog-transfer">Импорт / Экспорт каталога</a> · <a href="/catalog-photos">Массовая загрузка фотографий</a></p><a href="/menus">Меню ресторанов</a><p>Управление каталогом ERPNext. Цены сохраняются в ERPNext. Привязка к URY Menu на следующем этапе.</p><form id="connect"><input id="key" type="password" placeholder="Ключ настройки" required><button>Загрузить</button></form><p id="status"></p><nav id="tabs"></nav><details><summary>Настройки артикулов</summary><form id="codeSettings"><label><input type="checkbox" name="automatic" checked> Автоматические коды</label> <label>Цифр <input type="number" name="digits" min="3" max="9" value="5" required></label> <label>Блюда <input name="dish" value="FOOD" required></label> <label>Ингредиенты <input name="ingredient" value="ING" required></label> <label>Товары <input name="stock_sale" value="PROD" required></label><button>Сохранить</button><p id="codeStatus"></p></form></details><details id="uomSettings"><summary>Настройки единиц измерения</summary><form id="uomForm"><p>Отметьте единицы, доступные в SmartRestaurant.</p><input id="uomSearch" placeholder="Поиск единицы"><div id="uomChoices" style="max-height:300px;overflow:auto"></div><button>Сохранить настройки</button><button type="button" id="uomReset">Восстановить стандартные</button><p id="uomStatus"></p></form></details><form id="newItem" hidden><h2>Добавить блюдо или ингредиент</h2><details><summary>Артикул (необязательно)</summary><label>Код <input name="code" maxlength="140" placeholder="Автоматически"></label></details> <label>Название <input name="name" required maxlength="140"></label> <label>Категория <select name="group" required></select></label> <label>Единица <select name="uom" required></select></label> <label>Тип <select name="kind"><option value="dish">Готовое блюдо</option><option value="ingredient">Складской ингредиент</option><option value="stock_sale">Складской товар для продажи</option></select></label> <label>Описание <textarea name="description"></textarea></label><button>Сохранить</button><p id="itemStatus"></p></form><form id="newGroup" hidden><h2>Добавить категорию</h2><label>Название <input name="name" required maxlength="140"></label> <label>Родительская категория <select name="parent" required></select></label> <label><input name="is_group" type="checkbox"> Разрешить подкатегории</label><button>Сохранить</button><p id="groupStatus"></p></form><dialog id="priceDialog"><h2 id="priceTitle"></h2><form id="priceForm"><label>Прайс-лист <select name="price_list" required></select></label><p id="priceContext"></p><label>Цена <input name="rate" type="number" min="0" max="1000000" step="0.01" required></label><button>Сохранить</button><button type="button" id="priceClose">Отмена</button><p id="priceStatus"></p></form></dialog><dialog id="recipeDialog"><h2 id="recipeTitle"></h2><p>Обязательные и убираемые входят в стандартную порцию. Дополнения добавляются по выбору клиента. Доплата за указанное количество (EUR).</p><form id="recipeForm"><table><thead><tr><th>Ингредиент</th><th>Количество</th><th>Единица</th><th>Тип ингредиента</th><th>Доплата</th><th></th></tr></thead><tbody id="recipeRows"></tbody></table><button type="button" id="recipeAdd">Добавить ингредиент</button><button>Сохранить</button><button type="button" id="recipeClose">Отмена</button><p id="recipeStatus"></p></form></dialog><dialog id="editItem"><form id="editForm"><h2>Редактирование товара</h2><p id="editCode"></p><label>Название <input name="name" required maxlength="140"></label><label>Категория <select name="group" required></select></label><label>Описание <textarea name="description" rows="4" maxlength="10000"></textarea></label><div><img id="editPhoto" width="120" hidden alt="Фото товара"><p><label>URL для Home Assistant <input id="photoLink" readonly></label></p><label>Фото <input id="photoFile" type="file" accept="image/jpeg,image/png,image/webp"></label><label><input id="removePhoto" type="checkbox"> Убрать фото</label></div><label><input name="disabled" type="checkbox"> Неактивен</label><button>Сохранить</button><button type="button" id="editClose">Отмена</button><p id="editStatus"></p></form></dialog><div id="catalogPriceFilter" hidden><label>Прайс-лист: <select id="catalogPriceList"></select></label></div><div id="rows" style="overflow:auto"></div></main><script>const key=document.getElementById('key'),status=document.getElementById('status'),tabs=document.getElementById('tabs'),rows=document.getElementById('rows');key.value=sessionStorage.getItem('srSetupKey')||'';const labels={'Item':'Товары и блюда','Item Group':'Категории','Item Price':'Цены','Price List':'Прайс-листы','UOM':'Единицы измерения'};let priceData=null,priceItem=null,priceRecord=null;const catalogPriceList=document.getElementById('catalogPriceList');catalogPriceList.onchange=()=>{if(priceData)show(priceData.Item,'Item')};function fillCatalogPriceLists(){const previous=catalogPriceList.value;catalogPriceList.replaceChildren();for(const p of priceData['Price List'].filter(p=>p.selling&&p.enabled)){const o=document.createElement('option');o.value=p.name;o.textContent=p.name+' ('+p.currency+')';catalogPriceList.append(o)}const names=Array.from(catalogPriceList.options,o=>o.value);if(names.includes(previous))catalogPriceList.value=previous;else if(names.includes('Standard Selling'))catalogPriceList.value='Standard Selling'}function catalogPriceCell(cell,x){if(!x.is_sales_item){cell.textContent='—';return}const list=catalogPriceList.value,all=priceData['Item Price'].filter(p=>p.item_code===x.name&&p.price_list===list),base=all.filter(p=>p.uom===x.stock_uom&&!p.customer&&!p.supplier&&!p.batch_no&&!Number(p.packing_unit||0)&&!p.valid_upto&&(!p.valid_from||p.valid_from<=new Date().toISOString().slice(0,10)));if(!all.length){cell.textContent='Не задана';cell.style.color='#777'}else if(base.length===1&&all.length===1){const p=base[0];cell.textContent=new Intl.NumberFormat('ru-RU',{style:'currency',currency:p.currency||priceData['Price List'].find(v=>v.name===list).currency}).format(p.price_list_rate);cell.style.fontWeight='600'}else{cell.textContent='Особые цены';cell.title='Проверьте цены в ERPNext'}cell.style.whiteSpace='nowrap'}const priceDialog=document.getElementById('priceDialog'),priceForm=document.getElementById('priceForm'),priceStatus=document.getElementById('priceStatus');document.getElementById('priceClose').onclick=()=>priceDialog.close();function priceSelection(){const list=priceForm.elements.namedItem('price_list').value,pl=priceData['Price List'].find(x=>x.name===list),all=priceData['Item Price'].filter(x=>x.item_code===priceItem.name&&x.price_list===list),base=all.filter(x=>x.uom===priceItem.stock_uom&&!x.customer&&!x.supplier&&!x.batch_no&&!x.valid_upto&&!Number(x.packing_unit||0));priceRecord=base.length===1?base[0]:null;const blocked=all.length!==base.length||base.length>1||(priceRecord&&priceRecord.valid_from&&priceRecord.valid_from>new Date().toISOString().slice(0,10));priceForm.querySelector('button').disabled=!!blocked||!pl;priceForm.elements.namedItem('rate').value=priceRecord?.price_list_rate??'';document.getElementById('priceContext').textContent=(pl?.currency||'')+' / '+priceItem.stock_uom+(blocked?' — есть специальные или неоднозначные цены; используйте ERPNext':'');priceStatus.textContent=''}function openPrice(x){priceItem=x;document.getElementById('priceTitle').textContent='Цена — '+x.item_name;const s=priceForm.elements.namedItem('price_list');s.replaceChildren();for(const p of priceData['Price List'].filter(p=>p.selling&&p.enabled)){const o=document.createElement('option');o.value=p.name;o.textContent=p.name+' ('+p.currency+')';s.append(o)}if(Array.from(s.options).some(o=>o.value===catalogPriceList.value))s.value=catalogPriceList.value;else if(Array.from(s.options).some(o=>o.value==='Standard Selling'))s.value='Standard Selling';priceSelection();priceDialog.showModal()}priceForm.elements.namedItem('price_list').onchange=priceSelection;priceForm.onsubmit=async e=>{e.preventDefault();const b=priceForm.querySelector('button');b.disabled=true;try{await itemAction('price',{code:priceItem.name,price_list:priceForm.elements.namedItem('price_list').value,rate:Number(priceForm.elements.namedItem('rate').value),expected_name:priceRecord?.name||null,expected_rate:priceRecord?.price_list_rate??null});priceDialog.close();await load()}catch(e){priceStatus.textContent=e.message;b.disabled=false}};let recipeCatalog=[],recipeCode='';const recipeDialog=document.getElementById('recipeDialog'),recipeRows=document.getElementById('recipeRows'),recipeStatus=document.getElementById('recipeStatus');function addRecipeRow(v={}){const tr=recipeRows.insertRow(),sel=document.createElement('select'),qty=document.createElement('input'),unit=document.createElement('span'),req=document.createElement('select'),price=document.createElement('input'),del=document.createElement('button');sel.required=true;const blank=document.createElement('option');blank.value='';blank.textContent='Выберите ингредиент';sel.append(blank);for(const x of recipeCatalog.filter(x=>x.is_stock_item&&(!x.disabled||x.name===v.item))){const o=document.createElement('option');o.value=x.name;o.textContent=x.item_name+' ('+x.name+')';sel.append(o)}if(v.item&&!Array.from(sel.options).some(o=>o.value===v.item)){const o=document.createElement('option');o.value=v.item;o.textContent=v.item+' (недоступен)';sel.append(o)}sel.value=v.item||'';qty.type='number';qty.min='0.000001';qty.step='any';qty.required=false;qty.placeholder='Не задано';qty.value=v.qty??'';for(const [value,label] of [['required','Обязательный'],['removable','Убираемый'],['extra','Дополнение']]){const o=document.createElement('option');o.value=value;o.textContent=label;req.append(o)}req.value=v.mode||(v.required===false?'removable':'required');price.type='number';price.min='0';price.max='100000';price.step='0.01';price.required=true;price.value=v.extra_price||0;function priceState(){price.disabled=req.value!=='extra';if(price.disabled)price.value=0}req.onchange=priceState;priceState();del.type='button';iconAction(del,'delete','Удалить ингредиент');del.onclick=()=>tr.remove();function update(){unit.textContent=recipeCatalog.find(x=>x.name===sel.value)?.stock_uom||v.uom||''}sel.onchange=update;update();for(const el of [sel,qty,unit,req,price,del])tr.insertCell().append(el)}async function openRecipe(x){recipeCode=x.name;recipeRows.replaceChildren();recipeStatus.textContent='Загрузка...';document.getElementById('recipeTitle').textContent='Состав — '+x.item_name;recipeDialog.showModal();const b=document.getElementById('recipeForm').querySelector('button[type="submit"],button:not([type])');b.disabled=true;try{const r=await fetch('/api/setup/catalog/recipe?code='+encodeURIComponent(x.name),{headers:{'X-Setup-Key':encodeURIComponent(key.value)}}),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));for(const v of d.ingredients)addRecipeRow(v);recipeStatus.textContent='';b.disabled=false}catch(e){recipeStatus.textContent=e.message}}document.getElementById('recipeAdd').onclick=()=>addRecipeRow();document.getElementById('recipeClose').onclick=()=>recipeDialog.close();document.getElementById('recipeForm').onsubmit=async e=>{e.preventDefault();const b=e.currentTarget.querySelector('button[type="submit"],button:not([type])');b.disabled=true;try{const ingredients=Array.from(recipeRows.rows,tr=>({item:tr.cells[0].firstChild.value,qty:tr.cells[1].firstChild.value===''?null:Number(tr.cells[1].firstChild.value),required:tr.cells[3].firstChild.value==='required',mode:tr.cells[3].firstChild.value,extra_price:Number(tr.cells[4].firstChild.value)}));await itemAction('recipe',{code:recipeCode,ingredients});recipeDialog.close()}catch(e){recipeStatus.textContent=e.message}finally{b.disabled=false}};const itemForm=document.getElementById('newItem'),groupForm=document.getElementById('newGroup');const editDialog=document.getElementById('editItem'),editForm=document.getElementById('editForm'),editStatus=document.getElementById('editStatus');let editing=null;document.getElementById('editClose').onclick=()=>editDialog.close();function photoURL(x){return x.image&&x.image.startsWith('/files/')?'/public-photo/'+encodeURIComponent(x.image.slice(7)):'/images/'+encodeURIComponent(x.name)}function editItem(x){editing=x;const desc=new DOMParser().parseFromString(x.description||'','text/html');editForm.elements.namedItem('description').value=desc.body.textContent;document.getElementById('photoFile').value='';document.getElementById('removePhoto').checked=false;const img=document.getElementById('editPhoto');document.getElementById('photoLink').value=location.origin+'/images/'+encodeURIComponent(x.name);img.hidden=!x.image;if(x.image)img.src=photoURL(x);else img.removeAttribute('src');document.getElementById('editCode').textContent=x.name;editForm.elements.namedItem('name').value=x.item_name;const g=editForm.elements.namedItem('group');g.replaceChildren(...Array.from(itemForm.elements.namedItem('group').options,o=>o.cloneNode(true)));if(!Array.from(g.options).some(o=>o.value===x.item_group)){const o=document.createElement('option');o.value=x.item_group;o.textContent=x.item_group;g.append(o)}g.value=x.item_group;editForm.elements.namedItem('disabled').checked=!!x.disabled;editStatus.textContent='';editDialog.showModal()}async function itemAction(path,data){const r=await fetch('/api/setup/catalog/item/'+path,{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(data)}),v=await r.json();if(!r.ok)throw Error(JSON.stringify(v));return v}editForm.onsubmit=async e=>{e.preventDefault();const b=editForm.querySelector('button');b.disabled=true;try{const f=editForm.elements;await itemAction('edit',{code:editing.name,name:f.namedItem('name').value,group:f.namedItem('group').value,disabled:f.namedItem('disabled').checked,description:f.namedItem('description').value===new DOMParser().parseFromString(editing.description||'','text/html').body.textContent?null:f.namedItem('description').value});const file=document.getElementById('photoFile').files[0],remove=document.getElementById('removePhoto').checked;if(file&&!remove){if(file.size>5*1024*1024)throw Error('Фото не более 5 МБ');const encoded=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=reject;reader.readAsDataURL(file)});await itemAction('photo',{code:editing.name,content:encoded})}else if(remove){await itemAction('photo',{code:editing.name,remove:true})}editDialog.close();await load()}catch(e){editStatus.textContent=e.message}finally{b.disabled=false}};async function deleteItem(x,b){if(!confirm('Удалить '+x.item_name+'?'))return;b.disabled=true;try{await itemAction('delete',{code:x.name});await load()}catch(e){status.textContent='Удаление не выполнено. '+e.message+' Можно деактивировать товар.'}finally{b.disabled=false}}function iconAction(b,kind,label){const paths={price:'<path d="M20 3H10L3 10l11 11 7-7V4zM16 7h.01"/>',edit:'<path d="M12 20h9M16 4l4 4M4 16l-1 5 5-1L21 7l-4-4z"/>',delete:'<path d="M3 6h18M8 6V3h8v3M5 6l1 15h12l1-15M10 10v7M14 10v7"/>',recipe:'<path d="M9 6h12M9 12h12M9 18h12M3 5l1 1 2-2M3 11l1 1 2-2M3 17l1 1 2-2"/>',copy:'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>'};b.type='button';b.title=label;b.setAttribute('aria-label',label);b.style.cssText='padding:6px;margin:2px;vertical-align:middle;color:'+({edit:'#3979cb',delete:'#c33',recipe:'#29945b',copy:'#555',price:'#9a6700'}[kind]);b.innerHTML='<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+paths[kind]+'</svg>'}function show(data,kind){document.getElementById('catalogPriceFilter').hidden=kind!=='Item';itemForm.hidden=kind!=='Item';groupForm.hidden=kind!=='Item Group';rows.replaceChildren();if(!data.length){rows.textContent='Нет записей';return}const t=document.createElement('table'),h=t.createTHead().insertRow(),fields=Object.keys(data[0]).filter(k=>kind!=='Item'||!['image','description'].includes(k));if(kind==='Item'){const th=document.createElement('th');th.textContent='Фото';h.append(th)}for(const k of fields){const th=document.createElement('th');th.textContent=k;h.append(th)}if(kind==='Item'){for(const label of ['Цена','Действия']){const th=document.createElement('th');th.textContent=label;h.append(th)}}const body=t.createTBody();for(const x of data){const tr=body.insertRow();if(kind==='Item'){const cell=tr.insertCell();if(x.image){const img=document.createElement('img');img.src=photoURL(x);img.loading='lazy';img.alt=x.item_name;img.style.cssText='width:56px;height:56px;object-fit:cover;border-radius:6px';cell.append(img)}else cell.textContent='—'}for(const k of fields)tr.insertCell().textContent=x[k]??'';if(kind==='Item'){catalogPriceCell(tr.insertCell(),x);const cell=tr.insertCell(),edit=document.createElement('button'),del=document.createElement('button');iconAction(edit,'edit','Редактировать');edit.onclick=()=>editItem(x);iconAction(del,'delete','Удалить');del.onclick=()=>deleteItem(x,del);cell.style.whiteSpace='nowrap';cell.append(edit);if(!x.is_stock_item&&x.is_sales_item){const recipe=document.createElement('button'),copy=document.createElement('button');iconAction(recipe,'recipe','Состав');recipe.onclick=()=>openRecipe(x);iconAction(copy,'copy','Дублировать');copy.onclick=async()=>{if(!confirm('Дублировать '+x.item_name+'?'))return;copy.disabled=true;try{const d=await itemAction('duplicate',{code:x.name});await load();status.textContent='Создана копия: '+d.name}catch(e){status.textContent=e.message}finally{copy.disabled=false}};cell.append(recipe,copy)}if(x.is_sales_item){const p=document.createElement('button');iconAction(p,'price','Цена');p.onclick=()=>openPrice(x);cell.append(p)}cell.append(del)}}rows.append(t)}async function load(){status.textContent='Загрузка...';try{const r=await fetch('/api/setup/catalog',{headers:{'X-Setup-Key':encodeURIComponent(key.value)}}),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));tabs.replaceChildren();for(const [k,v] of Object.entries(labels)){const b=document.createElement('button');b.textContent=v+' ('+d[k].length+')';b.onclick=()=>show(d[k],k);tabs.append(b)}const parent=groupForm.elements.namedItem('parent');parent.replaceChildren();for(const g of d['Item Group'].filter(x=>x.is_group)){const o=document.createElement('option');o.value=g.name;o.textContent=g.name;parent.append(o)}for(const [field,values] of [['group',d['Item Group'].filter(x=>!x.is_group)],['uom',d.UOM]]){const select=itemForm.elements.namedItem(field);select.replaceChildren();for(const v of values){const o=document.createElement('option');o.value=v.name;o.textContent=v.name;select.append(o)}}renderUoms(d.UOM_all,d.UOM);await loadCodeSettings();priceData=d;fillCatalogPriceLists();recipeCatalog=d.Item;show(d.Item,'Item');status.textContent='ERPNext подключён'}catch(e){status.textContent=e.message}}document.getElementById('connect').onsubmit=e=>{e.preventDefault();load()};const codeForm=document.getElementById('codeSettings'),codeStatus=document.getElementById('codeStatus');async function loadCodeSettings(){const r=await fetch('/api/setup/catalog/code-settings',{headers:{'X-Setup-Key':encodeURIComponent(key.value)}}),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));codeForm.elements.namedItem('automatic').checked=d.automatic;codeForm.elements.namedItem('digits').value=d.digits;for(const [k,v] of Object.entries(d.prefixes))codeForm.elements.namedItem(k).value=v}codeForm.onsubmit=async e=>{e.preventDefault();try{const f=codeForm.elements,d={automatic:f.namedItem('automatic').checked,digits:Number(f.namedItem('digits').value),prefixes:{dish:f.namedItem('dish').value,ingredient:f.namedItem('ingredient').value,stock_sale:f.namedItem('stock_sale').value}};const r=await fetch('/api/setup/catalog/code-settings',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(d)}),v=await r.json();if(!r.ok)throw Error(JSON.stringify(v));codeStatus.textContent='Сохранено'}catch(e){codeStatus.textContent=e.message}};const uomForm=document.getElementById('uomForm'),uomChoices=document.getElementById('uomChoices'),uomStatus=document.getElementById('uomStatus');function renderUoms(all,selected){uomChoices.replaceChildren();const active=new Set(selected.map(x=>x.name));for(const x of all){const label=document.createElement('label'),cb=document.createElement('input');label.style.display='block';cb.type='checkbox';cb.value=x.name;cb.checked=active.has(x.name);label.append(cb,document.createTextNode(' '+x.name));uomChoices.append(label)}document.getElementById('uomSearch').oninput=e=>{for(const l of uomChoices.children)l.style.display=l.textContent.toLowerCase().includes(e.target.value.toLowerCase())?'block':'none'}}async function saveUoms(reset){try{const units=[...uomChoices.querySelectorAll('input:checked')].map(x=>x.value);const r=await fetch('/api/setup/catalog/uom-settings',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify({units,reset})}),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));await load();uomStatus.textContent='Настройки сохранены'}catch(e){uomStatus.textContent=e.message}}uomForm.onsubmit=e=>{e.preventDefault();saveUoms(false)};document.getElementById('uomReset').onclick=()=>saveUoms(true);itemForm.onsubmit=async e=>{e.preventDefault();const b=itemForm.querySelector('button'),s=document.getElementById('itemStatus');b.disabled=true;try{const r=await fetch('/api/setup/catalog/item',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(Object.fromEntries(new FormData(itemForm)))}),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));s.textContent='Создано: '+d.name;itemForm.reset();await load()}catch(e){s.textContent=e.message}finally{b.disabled=false}};groupForm.onsubmit=async e=>{e.preventDefault();const b=groupForm.querySelector('button'),s=document.getElementById('groupStatus'),d=Object.fromEntries(new FormData(groupForm));d.is_group=groupForm.elements.namedItem('is_group').checked;b.disabled=true;try{const r=await fetch('/api/setup/catalog/group',{method:'POST',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(key.value)},body:JSON.stringify(d)}),v=await r.json();if(!r.ok)throw Error(JSON.stringify(v));s.textContent='Категория создана: '+v.name;groupForm.elements.namedItem('name').value='';await load();tabs.children[1].click()}catch(e){s.textContent=e.message}finally{b.disabled=false}};if(key.value||window.localTest)load();</script></html>"""

class CatalogGroupInput(BaseModel):
    name: str = Field(min_length=1,max_length=140)
    parent: str = Field(min_length=1,max_length=140)
    is_group: bool = False

@app.post("/api/setup/catalog/group")
async def create_catalog_group(data: CatalogGroupInput,x_setup_key: str = Header(default="")):
    key=os.environ.get("SETUP_KEY","")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403,"Invalid setup key")
    name=data.name.strip()
    if not name:
        raise HTTPException(400,"Category name is required")
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="validate parent"
            res=await client.get("/api/resource/Item%20Group/"+quote(data.parent,safe=""))
            res.raise_for_status()
            if not res.json()["data"].get("is_group"):
                raise HTTPException(400,"Parent must be a group")
            stage="check existing category"
            res=await client.get("/api/resource/Item%20Group/"+quote(name,safe=""))
            if res.is_success:
                raise HTTPException(409,"Category already exists")
            if res.status_code!=404:
                res.raise_for_status()
            stage="create category"
            res=await client.post("/api/resource/Item%20Group",json={"item_group_name":name,"parent_item_group":data.parent,"is_group":int(data.is_group)})
            res.raise_for_status()
            return {"name":res.json()["data"]["name"],"saved":True}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

class CatalogItemInput(BaseModel):
    code: str = Field(default="",max_length=140)
    name: str = Field(min_length=1,max_length=140)
    group: str
    uom: str
    kind: Literal["dish","ingredient","stock_sale"]
    description: str = Field(default="",max_length=4000)

@app.post("/api/setup/catalog/item")
async def create_catalog_item(data: CatalogItemInput,x_setup_key: str = Header(default="")):
    key=os.environ.get("SETUP_KEY","")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403,"Invalid setup key")
    from html import escape
    code,name=data.code.strip(),data.name.strip()
    if not name:
        raise HTTPException(400,"Name required")
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="validate category"
            res=await client.get("/api/resource/Item%20Group/"+quote(data.group,safe=""))
            res.raise_for_status()
            if res.json()["data"].get("is_group"):
                raise HTTPException(400,"Select a leaf category")
            stage="validate UOM"
            res=await client.get("/api/resource/UOM/"+quote(data.uom,safe=""))
            res.raise_for_status()
            stage="allocate item code"
            payload=await allocate_catalog_code(client,code,data.kind)
            stage="create item"
            payload.update({"item_name":name,"item_group":data.group,"stock_uom":data.uom,"is_stock_item":int(data.kind!="dish"),"is_sales_item":int(data.kind!="ingredient"),"is_purchase_item":int(data.kind!="dish"),"description":escape(data.description)})
            res=await client.post("/api/resource/Item",json=payload)
            res.raise_for_status()
            return {"name":res.json()["data"]["name"],"saved":True}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

def selected_uoms(available):
    import json
    names=[x["name"] for x in available]
    with closing(assignment_db()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS sr_settings (key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        row=db.execute("SELECT payload FROM sr_settings WHERE key='catalog_uoms'").fetchone()
    if row:
        return set(json.loads(row[0])).intersection(names)
    defaults={"nos","kg","gram","g","litre","liter","l","millilitre","milliliter","ml"}
    return {n for n in names if n.casefold() in defaults}

class UOMSettingsInput(BaseModel):
    units: list[str] = Field(default_factory=list,max_length=2000)
    reset: bool = False

@app.post("/api/setup/catalog/uom-settings")
async def save_uom_settings(data: UOMSettingsInput,x_setup_key: str = Header(default="")):
    import json
    catalog=await catalog_overview(x_setup_key)
    available={x["name"] for x in catalog["UOM_all"]}
    if not data.reset and (not data.units or not set(data.units)<=available):
        raise HTTPException(400,"Select at least one valid ERPNext unit")
    with closing(assignment_db()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS sr_settings (key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        if data.reset:
            db.execute("DELETE FROM sr_settings WHERE key='catalog_uoms'")
        else:
            db.execute("INSERT INTO sr_settings(key,payload) VALUES('catalog_uoms',?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload",(json.dumps(sorted(set(data.units))),))
        db.commit()
    return {"saved":True}

def item_code_settings():
    import json
    with closing(assignment_db()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS sr_settings (key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        row=db.execute("SELECT payload FROM sr_settings WHERE key='item_codes'").fetchone()
    return json.loads(row[0]) if row else {"automatic":True,"digits":5,"prefixes":{"dish":"FOOD","ingredient":"ING","stock_sale":"PROD"}}

class ItemCodeSettings(BaseModel):
    automatic: bool = True
    digits: int = Field(default=5,ge=3,le=9)
    prefixes: dict[str,str]

@app.get("/api/setup/catalog/code-settings")
def get_item_code_settings(x_setup_key: str = Header(default="")):
    key=os.environ.get("SETUP_KEY","")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403,"Invalid setup key")
    return item_code_settings()

@app.post("/api/setup/catalog/code-settings")
def save_item_code_settings(data: ItemCodeSettings,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    import re,json
    if set(data.prefixes)!={"dish","ingredient","stock_sale"} or any(not re.fullmatch("[A-Z][A-Z0-9]{0,15}",v) for v in data.prefixes.values()):
        raise HTTPException(400,"Use uppercase alphanumeric prefixes")
    with closing(assignment_db()) as db:
        db.execute("INSERT INTO sr_settings(key,payload) VALUES('item_codes',?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload",(json.dumps(data.model_dump()),))
        db.commit()
    return {"saved":True}

class CatalogItemRef(BaseModel):
    code: str = Field(min_length=1,max_length=140)

class CatalogItemEdit(CatalogItemRef):
    name: str = Field(min_length=1,max_length=140)
    group: str
    disabled: bool
    description: str | None = Field(default=None,max_length=10000)

async def catalog_item_change(data,x_setup_key,delete=False):
    key=os.environ.get("SETUP_KEY","")
    if not local_test_mode() and (not key or not setup_key_matches(key, x_setup_key)):
        raise HTTPException(403,"Invalid setup key")
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            path="/api/resource/Item/"+quote(data.code,safe="")
            stage="read item"
            res=await client.get(path)
            res.raise_for_status()
            current=res.json()["data"]
            if delete:
                stage="delete item"
                import json
                with closing(assignment_db()) as db:
                    recipe_table(db)
                    for owner,payload in db.execute("SELECT item,payload FROM sr_recipes"):
                        if owner==data.code or any(x["item"]==data.code for x in json.loads(payload)):
                            raise HTTPException(409,"Remove recipe references before deleting item")
                res=await client.delete(path)
            else:
                if not data.name.strip():
                    raise HTTPException(400,"Name required")
                stage="validate category"
                if data.group!=current.get("item_group"):
                    res=await client.get("/api/resource/Item%20Group/"+quote(data.group,safe=""))
                    res.raise_for_status()
                    if res.json()["data"].get("is_group"):
                        raise HTTPException(400,"Select a leaf category")
                stage="update item"
                payload={"item_name":data.name.strip(),"item_group":data.group,"disabled":int(data.disabled)}
                if data.description is not None:
                    from html import escape
                    payload["description"]=escape(data.description).replace("\\n","<br>")
                res=await client.put(path,json=payload)
            res.raise_for_status()
            return {"saved":True,"code":data.code}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(409 if stage=="delete item" and exc.response.status_code in (403,409,417) else 502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

@app.post("/api/setup/catalog/item/edit")
async def edit_catalog_item(data: CatalogItemEdit,x_setup_key: str = Header(default="")):
    return await catalog_item_change(data,x_setup_key)

@app.post("/api/setup/catalog/item/delete")
async def delete_catalog_item(data: CatalogItemRef,x_setup_key: str = Header(default="")):
    return await catalog_item_change(data,x_setup_key,delete=True)

class RecipeIngredient(BaseModel):
    item: str = Field(min_length=1,max_length=140)
    qty: float | None = Field(default=None,gt=0,le=1000000,allow_inf_nan=False)
    required: bool = True
    mode: Literal['required','removable','extra'] | None = None
    extra_price: float = Field(default=0,ge=0,le=100000,allow_inf_nan=False)

class RecipeInput(CatalogItemRef):
    ingredients: list[RecipeIngredient] = Field(max_length=200)

def recipe_table(db):
    db.execute("CREATE TABLE IF NOT EXISTS sr_recipes (item TEXT PRIMARY KEY, payload TEXT NOT NULL)")

@app.get("/api/setup/catalog/recipe")
async def get_catalog_recipe(code: str,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    import json
    with closing(assignment_db()) as db:
        recipe_table(db)
        row=db.execute("SELECT payload FROM sr_recipes WHERE item=?",(code,)).fetchone()
    return {"code":code,"ingredients":json.loads(row[0]) if row else []}

@app.post("/api/setup/catalog/item/recipe")
async def save_catalog_recipe(data: RecipeInput,x_setup_key: str = Header(default="")):
    import json
    catalog=await catalog_overview(x_setup_key)
    items={x["name"]:x for x in catalog["Item"]}
    dish=items.get(data.code)
    if not dish or dish["is_stock_item"] or dish["disabled"]:
        raise HTTPException(400,"Select an active non-stock dish")
    seen=set()
    rows=[]
    for ingredient in data.ingredients:
        mode=ingredient.mode or ('required' if ingredient.required else 'removable')
        if mode!='extra' and ingredient.extra_price!=0:
            raise HTTPException(400,'Only extras can have a surcharge')
        if abs(ingredient.extra_price*100-round(ingredient.extra_price*100))>0.000001:
            raise HTTPException(400,'Use at most two decimal places for surcharge')
        item=items.get(ingredient.item)
        if not item or not item["is_stock_item"] or item["disabled"] or ingredient.item==data.code or (ingredient.item,mode=='extra') in seen:
            raise HTTPException(400,"Ingredients must be distinct active stock items")
        seen.add((ingredient.item,mode=='extra'))
        rows.append({**ingredient.model_dump(),"mode":mode,"required":mode=='required',"included_by_default":mode!='extra',"uom":item["stock_uom"]})
    with closing(assignment_db()) as db:
        recipe_table(db)
        if rows:
            db.execute("INSERT INTO sr_recipes(item,payload) VALUES(?,?) ON CONFLICT(item) DO UPDATE SET payload=excluded.payload",(data.code,json.dumps(rows)))
        else:
            db.execute("DELETE FROM sr_recipes WHERE item=?",(data.code,))
        db.commit()
    return {"saved":True,"code":data.code}

async def allocate_catalog_code(client,code,kind,force_auto=False):
    stage="read naming settings"
    res=await client.get("/api/resource/Stock%20Settings/Stock%20Settings")
    res.raise_for_status()
    naming=res.json()["data"].get("item_naming_by")
    settings=item_code_settings()
    prefix=settings["prefixes"][kind]
    if naming=="Naming Series":
        if code:
            raise HTTPException(409,"Manual code is unavailable in native Naming Series mode")
        series=prefix+"-"+"#"*settings["digits"]
        payload={"naming_series":series}
    elif naming=="Item Code":
        if not code:
            if not settings["automatic"] and not force_auto:
                raise HTTPException(400,"Enter item code")
            import json
            stage="allocate item code"
            with closing(assignment_db()) as db:
                db.execute("CREATE TABLE IF NOT EXISTS sr_item_sequences (prefix TEXT PRIMARY KEY, value INTEGER NOT NULL)")
                for attempt in range(1000):
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("INSERT INTO sr_item_sequences(prefix,value) VALUES(?,1) ON CONFLICT(prefix) DO UPDATE SET value=value+1",(prefix,))
                    number=db.execute("SELECT value FROM sr_item_sequences WHERE prefix=?",(prefix,)).fetchone()[0]
                    db.commit()
                    code=prefix+"-"+str(number).zfill(settings["digits"])
                    res=await client.get("/api/resource/Item/"+quote(code,safe=""))
                    if res.status_code==404:
                        break
                    res.raise_for_status()
                else:
                    raise HTTPException(409,"Unable to allocate unused item code")
        stage="check item code"
        res=await client.get("/api/resource/Item/"+quote(code,safe=""))
        if res.is_success:
            raise HTTPException(409,"Item code already exists")
        if res.status_code!=404:
            res.raise_for_status()
        payload={"item_code":code}
    else:
        raise HTTPException(409,"Unknown ERPNext item naming mode")
    return payload

@app.post("/api/setup/catalog/item/duplicate")
async def duplicate_catalog_item(data: CatalogItemRef,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    import json
    stage="login"
    created=None
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="read source dish"
            res=await client.get("/api/resource/Item/"+quote(data.code,safe=""))
            res.raise_for_status()
            source=res.json()["data"]
            if source.get("is_stock_item") or not source.get("is_sales_item") or source.get("has_variants") or source.get("variant_of"):
                raise HTTPException(400,"Only ordinary non-stock sales dishes can be duplicated")
            with closing(assignment_db()) as db:
                recipe_table(db)
                row=db.execute("SELECT payload FROM sr_recipes WHERE item=?",(data.code,)).fetchone()
            stage="allocate item code"
            payload=await allocate_catalog_code(client,"","dish",force_auto=True)
            fields=("item_group","stock_uom","description","image","disabled","is_stock_item","is_sales_item","is_purchase_item","brand","include_item_in_manufacturing","weight_per_unit","weight_uom")
            payload.update({k:source[k] for k in fields if k in source})
            payload["item_name"]=source["item_name"]+" - copy"
            if len(payload["item_name"])>140:
                raise HTTPException(400,"Copied name exceeds maximum length")
            stage="create copy"
            res=await client.post("/api/resource/Item",json=payload)
            res.raise_for_status()
            created=res.json()["data"]["name"]
            if row:
                stage="copy recipe"
                try:
                    with closing(assignment_db()) as db:
                        recipe_table(db)
                        db.execute("INSERT INTO sr_recipes(item,payload) VALUES(?,?)",(created,row[0]))
                        db.commit()
                except sqlite3.Error:
                    raise HTTPException(500,{"stage":stage,"created_item":created,"error":"Item created but recipe copy failed"})
            return {"saved":True,"name":created,"recipe_copied":bool(row)}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

class CatalogPriceInput(CatalogItemRef):
    price_list: str
    rate: float = Field(ge=0,le=1000000,allow_inf_nan=False)
    expected_name: str | None = None
    expected_rate: float | None = None

@app.post("/api/setup/catalog/item/price")
async def save_catalog_price(data: CatalogPriceInput,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    import json
    from decimal import Decimal
    if Decimal(str(data.rate))!=Decimal(str(data.rate)).quantize(Decimal("0.01")):
        raise HTTPException(400,"Use at most two decimal places")
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            res=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
            res.raise_for_status()
            stage="validate item and price list"
            res=await client.get("/api/resource/Item/"+quote(data.code,safe=""))
            res.raise_for_status()
            item=res.json()["data"]
            res=await client.get("/api/resource/Price%20List/"+quote(data.price_list,safe=""))
            res.raise_for_status()
            pl=res.json()["data"]
            if not item.get("is_sales_item") or item.get("disabled") or not pl.get("selling") or not pl.get("enabled"):
                raise HTTPException(400,"Active sales item and enabled selling price list required")
            stage="check existing prices"
            fields=["name","uom","price_list_rate","customer","supplier","batch_no","valid_from","valid_upto","packing_unit"]
            res=await client.get("/api/resource/Item%20Price",params={"fields":json.dumps(fields),"filters":json.dumps([["item_code","=",data.code],["price_list","=",data.price_list]]),"limit_page_length":2})
            res.raise_for_status()
            rows=res.json()["data"]
            if len(rows)>1 or any(x.get("uom")!=item["stock_uom"] or x.get("customer") or x.get("supplier") or x.get("batch_no") or x.get("valid_upto") or x.get("packing_unit") or (x.get("valid_from") and x["valid_from"]>date.today().isoformat()) for x in rows):
                raise HTTPException(409,"Special or ambiguous pricing; manage in ERPNext")
            current=rows[0] if rows else None
            if (current["name"] if current else None)!=data.expected_name or (current["price_list_rate"] if current else None)!=data.expected_rate:
                raise HTTPException(409,"Price changed; reload catalog")
            stage="save price"
            if current:
                res=await client.put("/api/resource/Item%20Price/"+quote(current["name"],safe=""),json={"price_list_rate":data.rate})
            else:
                res=await client.post("/api/resource/Item%20Price",json={"item_code":data.code,"price_list":data.price_list,"uom":item["stock_uom"],"price_list_rate":data.rate})
            res.raise_for_status()
            return {"saved":True,"name":res.json()["data"]["name"],"currency":pl["currency"]}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

class MenuRow(BaseModel):
    item: str
    rate: float = Field(gt=0,le=1000000,allow_inf_nan=False)
    disabled: bool = False

class MenuInput(BaseModel):
    name: str = Field(min_length=1,max_length=140)
    branch: str
    modified: str | None = None
    items: list[MenuRow] = Field(min_length=1,max_length=1000)

async def menu_login(client):
    r=await client.post("/api/method/login",data={"usr":os.environ.get("ERPNEXT_USER","Administrator"),"pwd":os.environ["ERPNEXT_PASSWORD"]})
    r.raise_for_status()

async def menu_list(client,dt,fields):
    import json
    rows=[]
    while True:
        r=await client.get("/api/resource/"+quote(dt,safe=""),params={"fields":json.dumps(fields),"limit_start":len(rows),"limit_page_length":100,"order_by":"name asc"})
        r.raise_for_status()
        page=r.json()["data"]
        rows.extend(page)
        if len(page)<100:
            return rows

@app.get("/api/setup/menus")
async def menus_overview(x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            await menu_login(client)
            result={}
            for dt,fields in [("URY Menu",["name","branch","enabled","price_list","modified"]),("URY Restaurant",["name","branch","active_menu"]),("Branch",["name"]),("Item",["name","item_name","disabled","is_sales_item","stock_uom"]),("Item Price",["item_code","price_list","price_list_rate","uom","customer","supplier","batch_no","valid_from","valid_upto","packing_unit"])]:
                result[dt]=await menu_list(client,dt,fields)
            return result
    except httpx.HTTPError:
        raise HTTPException(502,"Unable to load native URY menus")

@app.get("/api/setup/menu")
async def menu_detail(name: str,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            await menu_login(client)
            r=await client.get("/api/resource/URY%20Menu/"+quote(name,safe=""))
            r.raise_for_status()
            return r.json()["data"]
    except httpx.HTTPError:
        raise HTTPException(502,"Unable to load menu")

@app.post("/api/setup/menu")
async def save_menu(data: MenuInput,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=60) as client:
            await menu_login(client)
            stage="validate branch"
            r=await client.get("/api/resource/Branch/"+quote(data.branch,safe=""))
            r.raise_for_status()
            stage="check menu"
            path="/api/resource/URY%20Menu/"+quote(data.name,safe="")
            r=await client.get(path)
            old={}
            if r.is_success:
                old=r.json()["data"]
                if not data.modified or old["modified"]!=data.modified or old["branch"]!=data.branch:
                    raise HTTPException(409,"Menu exists or changed; reload")
            elif r.status_code!=404:
                r.raise_for_status()
            elif data.modified:
                raise HTTPException(409,"Menu no longer exists")
            items={x["name"]:x for x in await menu_list(client,"Item",["name","item_name","disabled","is_sales_item"])}
            previous={x["item"]:x for x in old.get("items",[])}
            if len(previous)!=len(old.get("items",[])):
                raise HTTPException(409,"Existing duplicate menu items require native URY editing")
            rows=[]
            seen=set()
            errors=[]
            for index,row in enumerate(data.items,1):
                item=items.get(row.item)
                reason=None
                if not item:
                    reason="Позиция не найдена"
                elif not item["is_sales_item"]:
                    reason="Позиция не предназначена для продажи"
                elif item["disabled"] and not row.disabled:
                    reason="Неактивное блюдо: отметьте Скрыть"
                elif row.item in seen:
                    reason="Повторяющееся блюдо"
                if reason:
                    errors.append({"row":index,"code":row.item,"name":item["item_name"] if item else row.item,"reason":reason})
                    continue
                seen.add(row.item)
                child=dict(previous.get(row.item,{}))
                child.update({"item":row.item,"item_name":item["item_name"],"rate":row.rate,"disabled":int(row.disabled)})
                rows.append(child)
            if errors:
                raise HTTPException(400,{"rows":errors})
            stage="save native menu"
            if old:
                r=await client.put(path,json={"items":rows})
            else:
                r=await client.post("/api/resource/URY%20Menu",json={"name":data.name,"__newname":data.name,"branch":data.branch,"enabled":1,"items":rows})
            r.raise_for_status()
            return {"saved":True,"name":r.json()["data"]["name"]}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

@app.get("/menus",response_class=HTMLResponse)
def menus_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><title>Меню URY</title><style>body{font:16px system-ui;margin:30px}td,th{padding:8px;text-align:left;border-bottom:1px solid #ddd}button,input,select{margin:4px;padding:7px}dialog{max-width:90vw}</style><a href="/catalog">Каталог</a><h1>Меню ресторанов</h1><a href="/menu-assignments">Назначение меню ресторанам и залам</a><input id="key" type="password" placeholder="Ключ настройки"><button id="load">Обновить</button><button id="add">Добавить меню</button><p id="status"></p><table><thead><tr><th>Меню</th><th>Филиал</th><th>Прайс-лист URY</th><th>Ресторан (активное меню)</th><th>Действия</th></tr></thead><tbody id="list"></tbody></table><dialog id="dialog"><form id="form"><h2>Меню</h2><label>Название <input name="name" required></label><label>Филиал <select name="branch" required></select></label><p>Цены меню URY самостоятельные. При добавлении блюда предлагается обычная цена Standard Selling.</p><table><thead><tr><th>Блюдо</th><th>Цена</th><th>Скрыть</th><th></th></tr></thead><tbody id="items"></tbody></table><button type="button" id="row">Добавить блюдо</button><button type="button" id="addAllPriced">Добавить все активные с ценой</button><button type="button" id="syncPrices">Подставить цены Standard Selling</button><button>Сохранить</button><button type="button" id="close">Отмена</button><p id="error"></p></form></dialog><script>const $=id=>document.getElementById(id),key=$('key'),f=$('form');key.value=sessionStorage.getItem('srSetupKey')||'';let data=null,modified=null;async function api(path,body){const opts={headers:{'X-Setup-Key':encodeURIComponent(key.value)}};if(body){opts.method='POST';opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body)}const r=await fetch('/api/setup/'+path,opts),d=await r.json();if(!r.ok){const err=Error(JSON.stringify(d));err.detail=d.detail;throw err}return d}async function load(){try{data=await api('menus');$('list').replaceChildren();for(const m of data['URY Menu']){const tr=$('list').insertRow();for(const v of [m.name,m.branch,m.price_list||'',data['URY Restaurant'].filter(x=>x.active_menu===m.name).map(x=>x.name).join(', ')])tr.insertCell().textContent=v;const b=document.createElement('button');b.textContent='✎';b.title='Редактировать';b.onclick=async()=>{try{open(await api('menu?name='+encodeURIComponent(m.name)))}catch(e){$('status').textContent=e.message}};tr.insertCell().append(b)}$('status').textContent='Загружено'}catch(e){$('status').textContent=e.message}}function addRow(v={}){const tr=$('items').insertRow(),s=document.createElement('select'),p=document.createElement('input'),d=document.createElement('input'),b=document.createElement('button');s.required=true;s.append(new Option('Выберите блюдо',''));for(const x of data.Item.filter(x=>x.is_sales_item&&(!x.disabled||x.name===v.item)))s.append(new Option(x.item_name+' ('+x.name+')',x.name));if(v.item&&!Array.from(s.options).some(o=>o.value===v.item))s.append(new Option('Недоступно: '+v.item,v.item));s.value=v.item||'';p.type='number';p.min='0.01';p.step='0.01';p.required=true;p.value=v.rate??'';d.type='checkbox';d.checked=!!v.disabled||!!data.Item.find(x=>x.name===v.item)?.disabled;b.type='button';b.textContent='×';b.onclick=()=>tr.remove();s.onchange=()=>{const item=data.Item.find(x=>x.name===s.value),prices=data['Item Price'].filter(x=>x.item_code===s.value&&x.price_list==='Standard Selling'&&x.uom===item?.stock_uom&&!x.customer&&!x.supplier&&!x.batch_no&&!x.valid_upto&&!Number(x.packing_unit||0)&&(!x.valid_from||x.valid_from<=new Date().toISOString().slice(0,10)));p.value=prices.length===1?prices[0].price_list_rate:''};for(const el of [s,p,d,b])tr.insertCell().append(el)}function open(m={}){modified=m.modified||null;f.elements.namedItem('name').value=m.name||'';f.elements.namedItem('name').readOnly=!!modified;const s=f.elements.namedItem('branch');s.replaceChildren(...data.Branch.map(x=>new Option(x.name,x.name)));if(m.branch)s.value=m.branch;s.disabled=!!modified;$('items').replaceChildren();for(const x of m.items||[])addRow(x);if(!m.items?.length)addRow();$('error').textContent='';$('dialog').showModal()}$('load').onclick=load;$('add').onclick=()=>{if(data)open()};$('row').onclick=()=>addRow();$('addAllPriced').onclick=()=>{const existing=new Set(Array.from($('items').rows,tr=>tr.cells[0].firstChild.value));const today=new Date().toISOString().slice(0,10);let added=0,skipped=0;for(const item of data.Item){if(!item.is_sales_item||item.disabled||existing.has(item.name))continue;const prices=data['Item Price'].filter(x=>x.item_code===item.name&&x.price_list==='Standard Selling'&&x.uom===item.stock_uom&&!x.customer&&!x.supplier&&!x.batch_no&&!x.valid_upto&&!Number(x.packing_unit||0)&&(!x.valid_from||x.valid_from<=today));if(prices.length!==1||!Number.isFinite(Number(prices[0].price_list_rate))||Number(prices[0].price_list_rate)<=0){skipped++;continue}addRow({item:item.name,rate:prices[0].price_list_rate,disabled:false});existing.add(item.name);added++}if(added){for(const tr of Array.from($('items').rows))if(!tr.cells[0].firstChild.value&&!tr.cells[1].firstChild.value)tr.remove()}$('error').textContent='Добавлено: '+added+'. Без однозначной цены: '+skipped+'. Для записи в URY нажмите Сохранить.'};$('syncPrices').onclick=()=>{const changes=[];for(const tr of $('items').rows){const code=tr.cells[0].firstChild.value,p=tr.cells[1].firstChild,item=data.Item.find(x=>x.name===code),prices=data['Item Price'].filter(x=>x.item_code===code&&x.price_list==='Standard Selling'&&x.uom===item?.stock_uom&&!x.customer&&!x.supplier&&!x.batch_no&&!x.valid_upto&&!Number(x.packing_unit||0)&&(!x.valid_from||x.valid_from<=new Date().toISOString().slice(0,10)));if(prices.length===1&&prices[0].price_list_rate>0&&Number(p.value)!==Number(prices[0].price_list_rate))changes.push({p,rate:prices[0].price_list_rate,label:item.item_name})}if(!changes.length){$('error').textContent='Нет однозначных изменений';return}if(confirm('Обновить цены в форме? '+changes.map(x=>x.label+': '+x.p.value+' → '+x.rate).join('; '))){for(const x of changes)x.p.value=x.rate;$('error').textContent='Цены подставлены. Для записи в URY нажмите Сохранить.'}};$('close').onclick=()=>$('dialog').close();f.onsubmit=async e=>{e.preventDefault();for(const tr of $('items').rows)tr.style.background='';const b=f.querySelector('button:not([type])');b.disabled=true;try{await api('menu',{name:f.elements.namedItem('name').value,branch:f.elements.namedItem('branch').value,modified,items:Array.from($('items').rows,tr=>({item:tr.cells[0].firstChild.value,rate:Number(tr.cells[1].firstChild.value),disabled:tr.cells[2].firstChild.checked}))});$('dialog').close();await load()}catch(e){if(Array.isArray(e.detail?.rows)){const messages=[];for(const x of e.detail.rows){const tr=$('items').rows[x.row-1];if(tr)tr.style.background='rgba(220,60,60,.18)';messages.push('Строка '+x.row+': '+x.name+' ('+x.code+') — '+x.reason)}$('error').style.whiteSpace='pre-wrap';$('error').textContent=messages.join(String.fromCharCode(10))}else $('error').textContent=e.message}finally{b.disabled=false}};if(key.value||window.localTest)load();</script></html>"""

class RoomMenuAssignment(BaseModel):
    room: str
    menu: str

class RestaurantMenuAssignment(BaseModel):
    restaurant: str
    modified: str
    active_menu: str
    room_wise_menu: bool = False
    rooms: list[RoomMenuAssignment] = Field(default_factory=list,max_length=500)

@app.get("/api/setup/menu-assignments")
async def menu_assignments(x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            await menu_login(client)
            restaurants=[]
            for row in await menu_list(client,"URY Restaurant",["name"]):
                r=await client.get("/api/resource/URY%20Restaurant/"+quote(row["name"],safe=""))
                r.raise_for_status()
                d=r.json()["data"]
                restaurants.append({k:d.get(k) for k in ("name","branch","modified","active_menu","room_wise_menu","menu_for_room","order_type_wise_menu")})
            return {"restaurants":restaurants,"menus":await menu_list(client,"URY Menu",["name","branch","enabled"]),"rooms":await menu_list(client,"URY Room",["name","branch"])}
    except httpx.HTTPError:
        raise HTTPException(502,"Unable to load native menu assignments")

@app.post("/api/setup/menu-assignments")
async def save_menu_assignments(data: RestaurantMenuAssignment,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
            await menu_login(client)
            stage="read restaurant"
            path="/api/resource/URY%20Restaurant/"+quote(data.restaurant,safe="")
            r=await client.get(path)
            r.raise_for_status()
            old=r.json()["data"]
            if old["modified"]!=data.modified:
                raise HTTPException(409,"Restaurant changed; reload")
            branch=old["branch"]
            stage="validate menus and rooms"
            menus={x["name"] for x in await menu_list(client,"URY Menu",["name","branch","enabled"]) if x["branch"]==branch and x["enabled"]}
            rooms={x["name"] for x in await menu_list(client,"URY Room",["name","branch"]) if x["branch"]==branch}
            if data.active_menu not in menus:
                raise HTTPException(400,"Select an enabled menu from this branch")
            if len({x.room for x in data.rooms})!=len(data.rooms) or any(x.room not in rooms or x.menu not in menus for x in data.rooms):
                raise HTTPException(400,"Invalid or duplicate room assignment")
            if data.room_wise_menu and not data.rooms:
                raise HTTPException(400,"Select at least one room menu")
            if old.get("order_type_wise_menu") and data.room_wise_menu:
                raise HTTPException(409,"Order-type menus enabled; review combined behavior in native URY")
            previous={x["room"]:x for x in old.get("menu_for_room",[])}
            payload={"active_menu":data.active_menu,"room_wise_menu":int(data.room_wise_menu)}
            if data.room_wise_menu:
                payload["menu_for_room"]=[{**previous.get(x.room,{}),"room":x.room,"menu":x.menu} for x in data.rooms]
            stage="save restaurant menus"
            r=await client.put(path,json=payload)
            r.raise_for_status()
            return {"saved":True,"restaurant":data.restaurant}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

@app.get("/menu-assignments",response_class=HTMLResponse)
def menu_assignments_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><title>Назначение меню</title><style>body{font:16px system-ui;margin:30px}label{display:block;margin:10px 0}button,select,input{padding:7px;margin:4px}td{padding:6px}</style><a href="/menus">Меню ресторанов</a><h1>Назначение меню</h1><input id="key" type="password" placeholder="Ключ настройки"><button id="load">Обновить</button><p id="status"></p><form id="form" hidden><label>Ресторан <select id="restaurant"></select></label><label>Основное меню <select id="active" required></select></label><label><input id="roomwise" type="checkbox"> Отдельные меню для залов</label><table id="rooms"></table><p id="warning"></p><button>Сохранить</button></form><script>const $=id=>document.getElementById(id),key=$('key');key.value=sessionStorage.getItem('srSetupKey')||'';let data=null,current=null;async function api(body){const o={headers:{'X-Setup-Key':encodeURIComponent(key.value)}};if(body){o.method='POST';o.headers['Content-Type']='application/json';o.body=JSON.stringify(body)}const r=await fetch('/api/setup/menu-assignments',o),d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));return d}function options(s,menus,value,blank){s.replaceChildren(new Option(blank,''));for(const m of menus)s.append(new Option(m.name,m.name));if(value&&!menus.some(m=>m.name===value)){const o=new Option(value+' (недоступно)',value);o.disabled=true;s.append(o)}s.value=value||''}function render(){current=data.restaurants.find(x=>x.name===$('restaurant').value);$('form').hidden=!current;if(!current)return;const menus=data.menus.filter(x=>x.branch===current.branch&&x.enabled);options($('active'),menus,current.active_menu,'Выберите меню');$('roomwise').checked=!!current.room_wise_menu;$('rooms').replaceChildren();for(const room of data.rooms.filter(x=>x.branch===current.branch)){const tr=$('rooms').insertRow(),s=document.createElement('select');s.dataset.room=room.name;tr.insertCell().textContent=room.name;tr.insertCell().append(s);options(s,menus,(current.menu_for_room||[]).find(x=>x.room===room.name)?.menu,'Не назначено')} $('rooms').hidden=!$('roomwise').checked;$('warning').textContent=current.order_type_wise_menu?'В URY включены меню по типу заказа. Совместное использование требует проверки.':''}async function load(){try{const old=$('restaurant').value;data=await api();$('restaurant').replaceChildren(...data.restaurants.map(x=>new Option(x.name,x.name)));if(data.restaurants.some(x=>x.name===old))$('restaurant').value=old;render();$('status').textContent='Загружено'}catch(e){$('status').textContent=e.message}}$('load').onclick=load;$('restaurant').onchange=render;$('roomwise').onchange=()=>$('rooms').hidden=!$('roomwise').checked;$('form').onsubmit=async e=>{e.preventDefault();const b=e.currentTarget.querySelector('button');b.disabled=true;try{await api({restaurant:current.name,modified:current.modified,active_menu:$('active').value,room_wise_menu:$('roomwise').checked,rooms:Array.from($('rooms').querySelectorAll('select')).filter(s=>s.value).map(s=>({room:s.dataset.room,menu:s.value}))});await load();$('status').textContent='Сохранено в URY'}catch(e){$('status').textContent=e.message}finally{b.disabled=false}};if(key.value||window.localTest)load();</script></html>"""

class CatalogPhotoInput(CatalogItemRef):
    content: str | None = Field(default=None,max_length=7000000)
    remove: bool = False
    check_existing: bool = False
    expected_image: str = ""

@app.post("/api/setup/catalog/item/photo")
async def catalog_photo_save(data: CatalogPhotoInput,x_setup_key: str = Header(default="")):
    get_item_code_settings(x_setup_key)
    import base64
    import binascii
    stage="login"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=60) as client:
            await menu_login(client)
            path="/api/resource/Item/"+quote(data.code,safe="")
            r=await client.get(path)
            r.raise_for_status()
            if data.check_existing:
                item=r.json()["data"]
                if item.get("disabled") or item.get("is_stock_item") or not item.get("is_sales_item"):
                    raise HTTPException(400,"Active dish required")
                if (item.get("image") or "")!=data.expected_image:
                    raise HTTPException(409,"Photo changed; preview again")
            image=""
            if not data.remove:
                try:
                    raw=base64.b64decode(data.content or "",validate=True)
                except (ValueError,binascii.Error):
                    raise HTTPException(400,"Invalid image encoding")
                if not raw or len(raw)>5*1024*1024:
                    raise HTTPException(400,"Image must be at most 5 MB")
                if raw.startswith(b"\xff\xd8\xff"):
                    ext,mime="jpg","image/jpeg"
                elif raw.startswith(b"\x89PNG\r\n\x1a\n"):
                    ext,mime="png","image/png"
                elif raw[:4]==b"RIFF" and raw[8:12]==b"WEBP":
                    ext,mime="webp","image/webp"
                else:
                    raise HTTPException(400,"Only JPEG, PNG and WebP are supported")
                stage="upload photo"
                import re
                from hashlib import sha256
                safe_code=re.sub(r"[^A-Za-z0-9._-]","_",data.code).strip(".")
                if safe_code!=data.code or not safe_code or len(safe_code)>100:
                    safe_code=safe_code[:80]+"-"+sha256(data.code.encode()).hexdigest()[:12]
                filename=safe_code+"."+ext
                r=await client.post("/api/method/upload_file",data={"is_private":"0","doctype":"Item","docname":data.code},files={"file":(filename,raw,mime)})
                r.raise_for_status()
                image=r.json()["message"]["file_url"]
                if not image.startswith("/files/"):
                    raise HTTPException(502,"Unexpected uploaded file location")
            stage="set item image"
            r=await client.put(path,json={"image":image})
            r.raise_for_status()
            return {"saved":True,"image":image}
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,{"stage":stage,"upstream_status":exc.response.status_code})
    except httpx.RequestError:
        raise HTTPException(502,{"stage":stage,"error":"ERPNext unavailable"})

@app.get("/images/{code:path}")
@app.get("/api/catalog/photo")
async def catalog_photo(code: str):
    import asyncio
    if not hasattr(app.state,"photo_limit"):
        app.state.photo_limit=asyncio.Semaphore(3)
    async with app.state.photo_limit:
        return await read_catalog_photo(code)

async def read_catalog_photo(code: str):
    # Only public ERPNext item images; never proxy arbitrary URLs or private files.
    from urllib.parse import urlsplit,unquote
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=45) as client:
            await menu_login(client)
            r=await client.get("/api/resource/Item/"+quote(code,safe=""))
            r.raise_for_status()
            path=r.json()["data"].get("image") or ""
            parsed=urlsplit(path)
            decoded=unquote(parsed.path)
            if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment or not decoded.startswith("/files/") or any(x in (".","..") for x in decoded.split("/")) or chr(92) in decoded:
                raise HTTPException(404,"Public photo unavailable")
            async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=45) as public:
                async with public.stream("GET",path) as photo:
                    photo.raise_for_status()
                    mime=photo.headers.get("content-type","").split(";")[0]
                    if mime not in ("image/jpeg","image/png","image/webp"):
                        raise HTTPException(404,"Unsupported photo")
                    chunks=bytearray()
                    async for chunk in photo.aiter_bytes():
                        chunks.extend(chunk)
                        if len(chunks)>5*1024*1024:
                            raise HTTPException(413,"Photo too large")
            return Response(content=bytes(chunks),media_type=mime,headers={"Cache-Control":"no-cache","X-Content-Type-Options":"nosniff"})
    except httpx.HTTPStatusError as exc:
        raise HTTPException(404 if exc.response.status_code==404 else 502,"ERPNext photo request failed")
    except httpx.RequestError:
        raise HTTPException(503,"Photo service temporarily unavailable")

@app.get("/api/pos/menu")
async def pos_menu(request: Request, response: Response, profile: str = "", room: str = ""):
    user=await current_employee(request)
    response.headers["Cache-Control"]="no-store"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=40) as client:
            await menu_login(client)
            async def doc(dt,name):
                r=await client.get("/api/resource/"+quote(dt,safe="")+"/"+quote(name,safe=""))
                r.raise_for_status()
                return r.json()["data"]
            u=await doc("User",user)
            if not u.get("enabled") or "URY Cashier" not in {x["role"] for x in u.get("roles",[])}:
                raise HTTPException(403,"Cashier role required")
            approved=stored_assignments(user)
            options=[]
            for row in await menu_list(client,"POS Profile",["name","branch","restaurant","currency"]):
                p=await doc("POS Profile",row["name"])
                if p.get("disabled") or not any(x.get("user")==user for x in p.get("applicable_for_users",[])):
                    continue
                branch=await doc("Branch",p["branch"])
                native=[x for x in branch.get("user",[]) if x.get("user")==user]
                if not native:
                    continue
                rooms={x["room"] for x in native if x.get("room")}
                if approved is not None:
                    w=next((x for x in approved if x["branch"]==p["branch"] and p["name"] in x["pos_profiles"]),None)
                    if not w:
                        continue
                    rooms &= set(w["rooms"])
                if rooms:
                    options.append({"name":p["name"],"branch":p["branch"],"restaurant":p.get("restaurant"),"currency":p["currency"],"rooms":sorted(rooms)})
            if not options:
                raise HTTPException(403,"No assigned POS and room")
            selected=next((x for x in options if x["name"]==profile),None) if profile else options[0]
            if not selected:
                raise HTTPException(403,"POS not assigned")
            room=room or selected["rooms"][0]
            if room not in selected["rooms"]:
                raise HTTPException(403,"Room not assigned")
            result=await shared_pos_menu(client,selected,room)
            return {**result,"profiles":options,"profile":selected["name"]}
    except httpx.HTTPError:
        raise HTTPException(502,"Unable to load native POS menu")


async def shared_pos_menu(client,selected,room):
    async def doc(dt,name):
        r=await client.get("/api/resource/"+quote(dt,safe="")+"/"+quote(name,safe=""))
        r.raise_for_status()
        return r.json()["data"]
    restaurant=await doc("URY Restaurant",selected["restaurant"])
    if restaurant.get("branch")!=selected["branch"]:
        raise HTTPException(409,"Restaurant branch mismatch")
    if restaurant.get("order_type_wise_menu"):
        raise HTTPException(409,"Order-type menus not supported in preview")
    name=restaurant.get("active_menu")
    if restaurant.get("room_wise_menu"):
        name=next((x.get("menu") for x in restaurant.get("menu_for_room",[]) if x.get("room")==room),None)
    if not name:
        raise HTTPException(409,"No active menu assigned")
    menu=await doc("URY Menu",name)
    if not menu.get("enabled") or menu.get("branch")!=selected["branch"]:
        raise HTTPException(409,"Menu unavailable")
    import json
    with closing(assignment_db()) as db:
        recipe_table(db)
        recipes={code:json.loads(payload) for code,payload in db.execute("SELECT item,payload FROM sr_recipes")}
        translation_table(db)
        translations={}
        for code,locale,original,translated in db.execute("SELECT item,locale,original,translated FROM sr_translations WHERE field='item_name' AND status IN ('ready','manual') AND translated IS NOT NULL"):
            translations.setdefault(code,{})[locale]=(original,translated)
    def labels(code,name):
        return {locale:value for locale,(original,value) in translations.get(code,{}).items() if original==name}
    ingredients={x["name"]:x for x in await menu_list(client,"Item",["name","item_name","disabled","is_stock_item"])} if recipes else {}
    items=[]
    for row in menu.get("items",[]):
        if row.get("disabled"):
            continue
        item=await doc("Item",row["item"])
        if item.get("disabled") or not item.get("is_sales_item"):
            continue
        modifiers=[]
        unavailable=False
        for ing in recipes.get(item["name"],[]):
            mode=ing.get("mode") or ("required" if ing.get("required",True) else "removable")
            source=ingredients.get(ing["item"])
            if not source or source.get("disabled") or not source.get("is_stock_item"):
                if mode=="required":
                    unavailable=True
                continue
            modifiers.append({"code":ing["item"],"name":source["item_name"],"labels":labels(ing["item"],source["item_name"]),"mode":mode,"extra_price":ing.get("extra_price",0)})
        items.append({"code":item["name"],"name":item["item_name"],"labels":labels(item["name"],item["item_name"]),"group":item["item_group"],"rate":row["rate"],"image":item.get("image") or "","modifiers":modifiers,"unavailable":unavailable})
    return {"room":room,"menu":name,"currency":selected["currency"],"items":items}

@app.get("/pos",response_class=HTMLResponse)
def pos_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SmartRestaurant POS</title><style>body{font:16px system-ui;margin:16px;background:#f4f5f7;color:#18202a}header{display:flex;gap:12px;flex-wrap:wrap;align-items:center;padding-top:2px;margin-bottom:16px}header h2{margin:0}#languages{margin-left:auto;display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end;max-width:100%}#languages button{font-size:24px;line-height:1;padding:8px;min-width:44px;min-height:44px}#languages button[aria-pressed=true]{border:2px solid #2563eb;background:#eaf2ff}#status:empty{display:none}main{display:grid;grid-template-columns:2fr 1fr;gap:16px}section,aside{background:white;padding:16px;border-radius:12px}#items{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px}button,select,input{font:inherit;padding:10px;border:1px solid #ccc;border-radius:8px;background:white}button{cursor:pointer}#items button{text-align:left;min-height:100px}img{width:100%;height:100px;object-fit:cover;border-radius:6px}.line{display:flex;gap:8px;align-items:center;margin:10px 0}.line span{flex:1}@media(max-width:700px){main{grid-template-columns:1fr}}</style><header><h2>SmartRestaurant POS</h2><a id="office" href="/employee">Кабинет</a><select id="profile"></select><select id="room"></select><button id="refresh">Обновить</button><div id="languages" role="group" aria-label="Language"><button type="button" data-lang="en" title="English" aria-label="English">🇬🇧</button><button type="button" data-lang="fr" title="Français" aria-label="Français">🇫🇷</button><button type="button" data-lang="de" title="Deutsch" aria-label="Deutsch">🇩🇪</button><button type="button" data-lang="ru" title="Русский" aria-label="Русский">🇷🇺</button><button type="button" data-lang="uk" title="Українська" aria-label="Українська">🇺🇦</button><button type="button" data-lang="pt" title="Português" aria-label="Português">🇵🇹</button><button type="button" data-lang="it" title="Italiano" aria-label="Italiano">🇮🇹</button><button type="button" data-lang="es" title="Español" aria-label="Español">🇪🇸</button><button type="button" data-lang="lb" title="Lëtzebuergesch" aria-label="Lëtzebuergesch">🇱🇺</button></div></header><p id="status">Загрузка...</p><main><section><input id="search" placeholder="Поиск блюда"><select id="group"></select><div id="items"></div></section><aside><h2 id="basketTitle">Корзина</h2><div id="cart"></div><h3 id="total"></h3><button id="clear">Очистить</button><p id="testNote">Тестовый режим: без оплаты и записи заказа.</p></aside></main><dialog id="custom" style="width:min(420px,85vw);border:0;border-radius:12px;padding:20px"><h2 id="customTitle"></h2><div id="customRows"></div><h3 id="customTotal"></h3><button id="customAdd">Добавить в корзину</button><button id="customCancel">Отмена</button></dialog><script>
const el=id=>document.getElementById(id);let data=null,cart=new Map();const words={"en":["Workspace","Refresh","Search dishes","Cart","Clear","Test mode: no payment or order recording.","Add to cart","Cancel","Loading…","All categories","Total","Without","Clear cart and reload menu?","Unable to load menu"],"fr":["Espace de travail","Actualiser","Rechercher un plat","Panier","Vider","Mode test : sans paiement ni enregistrement de commande.","Ajouter au panier","Annuler","Chargement…","Toutes les catégories","Total","Sans","Vider le panier et recharger le menu ?","Impossible de charger le menu"],"de":["Arbeitsbereich","Aktualisieren","Gerichte suchen","Warenkorb","Leeren","Testmodus: keine Zahlung oder Bestellspeicherung.","In den Warenkorb","Abbrechen","Wird geladen…","Alle Kategorien","Gesamt","Ohne","Warenkorb leeren und Menü neu laden?","Menü konnte nicht geladen werden"],"ru":["Кабинет","Обновить","Поиск блюда","Корзина","Очистить","Тестовый режим: без оплаты и записи заказа.","Добавить в корзину","Отмена","Загрузка…","Все категории","Итого","Без","Очистить корзину и загрузить меню?","Ошибка загрузки"],"uk":["Кабінет","Оновити","Пошук страви","Кошик","Очистити","Тестовий режим: без оплати та запису замовлення.","Додати до кошика","Скасувати","Завантаження…","Усі категорії","Разом","Без","Очистити кошик і завантажити меню?","Помилка завантаження"],"pt":["Área de trabalho","Atualizar","Pesquisar pratos","Carrinho","Limpar","Modo de teste: sem pagamento nem registo de pedidos.","Adicionar ao carrinho","Cancelar","A carregar…","Todas as categorias","Total","Sem","Limpar o carrinho e recarregar o menu?","Erro ao carregar o menu"],"it":["Area di lavoro","Aggiorna","Cerca piatti","Carrello","Svuota","Modalità di prova: senza pagamento né registrazione degli ordini.","Aggiungi al carrello","Annulla","Caricamento…","Tutte le categorie","Totale","Senza","Svuotare il carrello e ricaricare il menu?","Errore di caricamento"],"es":["Área de trabajo","Actualizar","Buscar platos","Carrito","Vaciar","Modo de prueba: sin pago ni registro de pedidos.","Añadir al carrito","Cancelar","Cargando…","Todas las categorías","Total","Sin","¿Vaciar el carrito y recargar el menú?","Error al cargar el menú"],"lb":["Aarbechtsberäich","Aktualiséieren","Platen sichen","Wuerekuerf","Eidel maachen","Testmodus: keng Bezuelung a keng Späicherung vun der Bestellung.","An de Wuerekuerf leeën","Ofbriechen","Gëtt gelueden…","All Kategorien","Total","Ouni","Wuerekuerf eidel maachen an de Menü nei lueden?","Feeler beim Luede vum Menü"]},groupNames={"Rolls To Go":{"fr":"Rolls à emporter","de":"Wraps zum Mitnehmen","ru":"Роллы навынос","uk":"Роли із собою","pt":"Wraps para levar","it":"Wrap da asporto","es":"Rollos para llevar","lb":"Wraps fir matzehuelen"},"BBQ Platter":{"fr":"Assiettes barbecue","de":"Grillplatten","ru":"Блюда на гриле","uk":"Страви на грилі","pt":"Pratos de churrasco","it":"Piatti alla griglia","es":"Platos a la parrilla","lb":"Gegrillte Platen"},"Main Dishes":{"fr":"Plats principaux","de":"Hauptgerichte","ru":"Основные блюда","uk":"Основні страви","pt":"Pratos principais","it":"Piatti principali","es":"Platos principales","lb":"Haaptplaten"},"Drinks":{"fr":"Boissons","de":"Getränke","ru":"Напитки","uk":"Напої","pt":"Bebidas","it":"Bevande","es":"Bebidas","lb":"Gedrénks"}};let lang=localStorage.getItem('srPosLang')||navigator.language.split('-')[0];if(!words[lang])lang='en';const t=i=>words[lang][i],label=x=>x.labels?.[lang]||x.name,groupLabel=x=>groupNames[x]?.[lang]||x;function ui(){document.documentElement.lang=lang;for(const b of el('languages').querySelectorAll('button'))b.setAttribute('aria-pressed',String(b.dataset.lang===lang));for(const [id,i] of [['office',0],['refresh',1],['basketTitle',3],['clear',4],['testNote',5],['customAdd',6],['customCancel',7]])el(id).textContent=t(i);el('search').placeholder=t(2)}function groups(){const selected=el('group').value;options('group',[{value:'',label:t(9)},...Array.from(new Set(data.items.map(x=>x.group))).sort().map(x=>({value:x,label:groupLabel(x)}))],selected)}const money=n=>new Intl.NumberFormat(lang,{style:'currency',currency:data.currency}).format(n);
function options(id,values,selected){el(id).replaceChildren();for(const v of values){const o=new Option(v.label||v.value,v.value);el(id).add(o)}el(id).value=selected}
async function load(profile='',room=''){el('status').textContent=t(8);try{const r=await fetch('/api/pos/menu?'+new URLSearchParams({profile,room}),{cache:'no-store'});if(r.status===401){location.replace(new URLSearchParams(location.search).get('kiosk')==='1'?'/kiosk/pos':'/login');return}const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:t(13));data=d;cart.clear();options('profile',d.profiles.map(x=>({value:x.name})),d.profile);options('room',d.profiles.find(x=>x.name===d.profile).rooms.map(x=>({value:x})),d.room);el('group').replaceChildren();groups();el('status').textContent='';render();basket()}catch(e){data=null;cart.clear();el('items').replaceChildren();el('cart').replaceChildren();el('total').textContent='';el('status').textContent=e.message}}
function render(){if(!data)return;el('items').replaceChildren();for(const x of data.items){if(el('group').value&&x.group!==el('group').value)continue;if(!(label(x)+' '+x.name+' '+x.code).toLowerCase().includes(el('search').value.toLowerCase()))continue;const b=document.createElement('button');if(x.image){const img=document.createElement('img');img.src=x.image.startsWith('/files/')?'/public-photo/'+encodeURIComponent(x.image.slice(7)):'/images/'+encodeURIComponent(x.code);img.alt=label(x);img.loading='lazy';b.append(img)}const t=document.createElement('div');t.textContent=label(x)+' — '+money(x.rate);b.append(t);b.disabled=x.unavailable;b.onclick=()=>customize(x);el('items').append(b)}}
let pending=null;
function put(x,selected){const choices=x.modifiers.filter(m=>m.mode!=='required').map((m,i)=>({code:m.code,mode:m.mode,selected:selected[i]}));const key=JSON.stringify([x.code,choices]);const price=Math.round(Number(x.rate)*100)+x.modifiers.filter(m=>m.mode!=='required').reduce((sum,m,i)=>sum+(m.mode==='extra'&&selected[i]?Math.round(Number(m.extra_price)*100):0),0);const notes=x.modifiers.filter(m=>m.mode!=='required').flatMap((m,i)=>m.mode==='extra'&&selected[i]?[{m,extra:true}]:m.mode==='removable'&&!selected[i]?[{m,extra:false}]:[]);const old=cart.get(key);cart.set(key,{item:x,price,notes,n:(old?.n||0)+1});basket()}
const labelName=x=>label(x);function customize(x){if(x.unavailable)return;const mods=x.modifiers.filter(m=>m.mode!=='required');if(!mods.length){put(x,[]);return}pending=x;el('customTitle').textContent=label(x);el('customRows').replaceChildren();for(const m of mods){const label=document.createElement('label');label.style.cssText='display:flex;align-items:center;gap:12px;padding:12px 0';const input=document.createElement('input');input.type='checkbox';input.checked=m.mode==='removable';input.onchange=customTotal;label.append(input,document.createTextNode(labelName(m)+(m.mode==='extra'?' (+ '+money(m.extra_price)+')':'')));el('customRows').append(label)}customTotal();el('custom').showModal()}
function customSelected(){return Array.from(el('customRows').querySelectorAll('input'),x=>x.checked)}
function customTotal(){const selected=customSelected();let cents=Math.round(Number(pending.rate)*100);pending.modifiers.filter(m=>m.mode!=='required').forEach((m,i)=>{if(m.mode==='extra'&&selected[i])cents+=Math.round(Number(m.extra_price)*100)});el('customTotal').textContent=money(cents/100)}
el('customAdd').onclick=()=>{if(pending)put(pending,customSelected());el('custom').close();pending=null};el('customCancel').onclick=()=>{el('custom').close();pending=null};
function basket(){el('cart').replaceChildren();let total=0;for(const [key,x] of cart){total+=x.price*x.n;const line=document.createElement('div');line.className='line';const label=document.createElement('span');label.textContent=labelName(x.item)+' × '+x.n+' — '+money(x.price*x.n/100);for(const note of x.notes){const small=document.createElement('small');small.style.display='block';small.textContent=(note.extra?'+ ':t(11)+' ')+labelName(note.m);label.append(small)}line.append(label);for(const delta of [-1,1]){const b=document.createElement('button');b.textContent=delta<0?'−':'+';b.onclick=()=>{x.n+=delta;if(!x.n)cart.delete(key);basket()};line.append(b)}el('cart').append(line)}el('total').textContent=t(10)+': '+money(total/100)}
function change(p,r){if(cart.size&&!confirm(t(12))){el('profile').value=data.profile;el('room').value=data.room;return}load(p,r)}
el('profile').onchange=()=>change(el('profile').value,'');el('room').onchange=()=>change(el('profile').value,el('room').value);el('refresh').onclick=()=>change(el('profile').value,el('room').value);el('search').oninput=render;el('group').onchange=render;el('clear').onclick=()=>{cart.clear();if(data)basket()};for(const b of el('languages').querySelectorAll('button'))b.onclick=()=>{lang=b.dataset.lang;localStorage.setItem('srPosLang',lang);ui();if(data){groups();render();basket()}else el('status').textContent=t(8)};ui();load();
</script></html>"""

@app.middleware("http")
async def local_test_ui(request: Request, call_next):
    response=await call_next(request)
    if local_test_mode() and request.url.path in ("/","/catalog","/menus","/menu-assignments","/translation") and "text/html" in response.headers.get("content-type",""):
        raw=b"".join([chunk async for chunk in response.body_iterator]).decode("utf-8")
        raw=raw.replace("<meta charset=\"utf-8\">",'<meta charset="utf-8"><script>window.localTest=true;sessionStorage.removeItem("srSetupKey");</script><style>label:has(#sessionKey),#sessionConnect,#sessionLogout,input#key[type=password]{display:none!important}</style>')
        raw=raw.replace('placeholder="Ключ настройки" required','placeholder="Ключ настройки"')
        return HTMLResponse(raw,status_code=response.status_code,headers={"Cache-Control":"no-store"})
    return response

@app.get("/kiosk")
@app.get("/kiosk/pos")
async def kiosk_login(request: Request):
    import base64
    from fastapi.responses import RedirectResponse
    headers={"WWW-Authenticate":'Basic realm="SmartRestaurant Kiosk", charset="UTF-8"',"Cache-Control":"no-store"}
    authorization=request.headers.get("authorization","")
    if not authorization.lower().startswith("basic "):
        raise HTTPException(401,"Kiosk authentication required",headers=headers)
    try:
        raw=base64.b64decode(authorization.split(" ",1)[1],validate=True).decode("utf-8")
        username,password=raw.split(":",1)
        if not username or not password or len(username)>254 or len(password)>256:
            raise ValueError()
    except (ValueError,UnicodeError):
        raise HTTPException(401,"Invalid credentials",headers=headers)
    response=RedirectResponse("/pos?kiosk=1",status_code=303,headers={"Cache-Control":"no-store"})
    try:
        await check_native_login(LoginCheck(username=username,password=SecretStr(password)),request,response)
    except HTTPException as exc:
        if exc.status_code==401:
            raise HTTPException(401,"Invalid credentials",headers=headers)
        raise
    return response

class TranslationSettings(BaseModel):
    url: str = Field(max_length=500)
    source: str = Field(default="en",max_length=16)
    targets: list[str] = Field(default_factory=lambda:["fr","de","ru"],max_length=30)
    automatic: bool = True

def translation_settings():
    import json
    with closing(assignment_db()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS sr_settings (key TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        row=db.execute("SELECT payload FROM sr_settings WHERE key='translation'").fetchone()
    return TranslationSettings.model_validate_json(row[0]) if row else TranslationSettings(url=os.environ.get("LIBRETRANSLATE_URL","http://192.168.20.99:5000"))

async def translation_languages(settings):
    try:
        async with httpx.AsyncClient(timeout=15,follow_redirects=False,trust_env=False) as client:
            res=await client.get(settings.url.rstrip("/")+"/languages")
            res.raise_for_status()
            rows=res.json()
            if not isinstance(rows,list) or not all(isinstance(x,dict) and isinstance(x.get("code"),str) for x in rows):
                raise ValueError()
            return rows
    except (httpx.HTTPError,ValueError):
        raise HTTPException(502,"LibreTranslate unavailable or invalid language response")

@app.get("/api/setup/translation")
def get_translation_settings(x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    return translation_settings()

@app.post("/api/setup/translation")
async def save_translation_settings(data: TranslationSettings,x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    from urllib.parse import urlsplit
    try:
        u=urlsplit(data.url)
        if u.scheme not in ("http","https") or not u.hostname or u.username or u.password or u.query or u.fragment:
            raise ValueError()
    except ValueError:
        raise HTTPException(400,"Invalid LibreTranslate URL")
    rows=await translation_languages(data)
    source=next((x for x in rows if x["code"]==data.source),None)
    if not source or not set(data.targets).issubset(set(source.get("targets",[]))) or data.source in data.targets:
        raise HTTPException(400,"Unsupported translation language pair")
    with closing(assignment_db()) as db:
        with db:
            db.execute("INSERT INTO sr_settings(key,payload) VALUES('translation',?) ON CONFLICT(key) DO UPDATE SET payload=excluded.payload",(data.model_dump_json(),))
    return data

@app.get("/api/setup/translation/languages")
async def get_translation_languages(x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    return await translation_languages(translation_settings())

class TranslationTest(BaseModel):
    text: str = Field(min_length=1,max_length=500)

@app.post("/api/setup/translation/test")
async def test_translation(data: TranslationTest,x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    settings=translation_settings()
    results={}
    async with httpx.AsyncClient(timeout=30,follow_redirects=False,trust_env=False) as client:
        for target in dict.fromkeys(settings.targets):
            try:
                payload={"q":data.text,"source":settings.source,"target":target,"format":"text"}
                if os.environ.get("LIBRETRANSLATE_API_KEY"):
                    payload["api_key"]=os.environ["LIBRETRANSLATE_API_KEY"]
                res=await client.post(settings.url.rstrip("/")+"/translate",json=payload)
                res.raise_for_status()
                value=res.json()["translatedText"]
                if not isinstance(value,str):
                    raise ValueError()
                results[target]={"text":value}
            except (httpx.HTTPError,ValueError,KeyError):
                results[target]={"error":"Translation failed"}
    return results

@app.get("/translation",response_class=HTMLResponse)
def translation_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Локализация</title><style>body{font:16px system-ui;max-width:760px;margin:24px auto;padding:16px}label{display:block;margin:12px 0}input,button{font:inherit;padding:10px}input:not([type=checkbox]){width:95%}pre{white-space:pre-wrap}</style><a href="/">Администрирование</a><h1>LibreTranslate</h1><label>Ключ настройки<input id="key" type="password"></label><label>URL<input id="url"></label><label>Исходный язык<input id="source"></label><label>Целевые языки через запятую<input id="targets"></label><label><input id="auto" type="checkbox"> Автоматический перевод каталога</label><button id="save">Сохранить и проверить подключение</button> <button id="languages">Доступные языки</button><h2>Переводы каталога</h2><button id="queue">Перевести весь каталог</button><button id="progress">Обновить</button><p id="counts"></p><input id="filter" placeholder="Поиск по коду или тексту"><div style="overflow:auto"><table style="width:100%;border-collapse:collapse"><thead><tr><th>Код / поле</th><th>Язык</th><th>Оригинал</th><th>Перевод</th><th>Статус</th><th></th></tr></thead><tbody id="translationRows"></tbody></table></div><dialog id="editTranslation"><h3 id="editTitle"></h3><textarea id="editText" rows="5" style="width:90%"></textarea><p><button id="editSave">Сохранить</button><button id="editCancel">Отмена</button></p><p id="editError"></p></dialog><h2>Проверка перевода</h2><input id="sample" value="Red Onion"><button id="test">Перевести</button><pre id="result"></pre><script>
const e=id=>document.getElementById(id);e('key').value=sessionStorage.getItem('srSetupKey')||'';async function api(path,body){const r=await fetch('/api/setup/translation'+path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(e('key').value)},body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==='string'?d.detail:JSON.stringify(d.detail));return d}
async function run(fn){try{e('result').textContent='Загрузка...';e('result').textContent=JSON.stringify(await fn(),null,2)}catch(err){e('result').textContent=err.message}}
async function load(){try{const d=await api('');e('url').value=d.url;e('source').value=d.source;e('targets').value=d.targets.join(',');e('auto').checked=d.automatic}catch(err){e('result').textContent=err.message}}e('key').onchange=load;e('save').onclick=()=>run(()=>api('',{url:e('url').value,source:e('source').value.trim(),targets:e('targets').value.split(',').map(x=>x.trim()).filter(Boolean),automatic:e('auto').checked}));e('languages').onclick=()=>run(()=>api('/languages'));e('test').onclick=()=>run(()=>api('/test',{text:e('sample').value}));e('queue').onclick=()=>run(()=>api('/catalog',{}));let rows=[],editing=null,busy=false;function renderTranslations(){const q=e('filter').value.toLowerCase();e('translationRows').replaceChildren();const counts={};for(const x of rows){counts[x.status]=(counts[x.status]||0)+1;if(![x.item,x.original,x.translation||'',x.locale].join(' ').toLowerCase().includes(q))continue;const tr=document.createElement('tr');for(const v of [x.item+' / '+(x.field==='item_name'?'Название':'Описание'),x.locale,x.original,x.translation||'—',({ready:'Готово',pending:'Ожидает',failed:'Ошибка',manual:'Вручную',review:'Проверить'})[x.status]||x.status]){const td=tr.insertCell();td.textContent=v;td.style.padding='8px';td.style.borderBottom='1px solid #ddd'}const b=document.createElement('button');b.textContent='✎';b.onclick=()=>{editing=x;e('editTitle').textContent=x.item+' — '+x.locale+' — '+x.original;e('editText').value=x.translation||'';e('editError').textContent='';e('editTranslation').showModal()};tr.insertCell().append(b);e('translationRows').append(tr)}e('counts').textContent='Всего: '+rows.length+' | Готово: '+(counts.ready||0)+' | Вручную: '+(counts.manual||0)+' | Ожидают: '+(counts.pending||0)+' | Ошибки: '+(counts.failed||0)+' | Проверить: '+(counts.review||0)}
async function refreshTranslations(){if(busy)return;busy=true;try{rows=await api('/catalog');renderTranslations()}catch(err){e('counts').textContent=err.message}finally{busy=false}}e('progress').onclick=refreshTranslations;e('filter').oninput=renderTranslations;e('editCancel').onclick=()=>e('editTranslation').close();e('editSave').onclick=async()=>{try{await api('/edit',{item:editing.item,field:editing.field,locale:editing.locale,original:editing.original,translation:e('editText').value});e('editTranslation').close();refreshTranslations()}catch(err){e('editError').textContent=err.message}};load();refreshTranslations();setInterval(refreshTranslations,5000);
</script></html>"""

def translation_table(db):
    db.execute("CREATE TABLE IF NOT EXISTS sr_translations (item TEXT NOT NULL, field TEXT NOT NULL, locale TEXT NOT NULL, source_lang TEXT NOT NULL, original TEXT NOT NULL, translated TEXT, status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0, retry_at REAL NOT NULL DEFAULT 0, PRIMARY KEY(item,field,locale))")

async def reconcile_translations(force=False):
    settings=translation_settings()
    if not settings.automatic and not force:
        return 0
    async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=40) as client:
        await menu_login(client)
        items=await menu_list(client,"Item",["name","item_name","description"])
    from html.parser import HTMLParser
    class Plain(HTMLParser):
        def __init__(self):
            super().__init__()
            self.parts=[]
        def handle_data(self,data):
            self.parts.append(data)
        def handle_starttag(self,tag,attrs):
            if tag in ("br","p","div","li"):
                self.parts.append(" ")
    count=0
    with closing(assignment_db()) as db:
        with db:
            translation_table(db)
            for item in items:
                parser=Plain()
                parser.feed(item.get("description") or "")
                for field,original in (("item_name",item.get("item_name") or ""),("description","".join(parser.parts).strip())):
                    for locale in set(settings.targets)-{settings.source}:
                        if not original:
                            db.execute("DELETE FROM sr_translations WHERE item=? AND field=? AND locale=? AND status NOT IN ('manual','review')",(item["name"],field,locale))
                            db.execute("UPDATE sr_translations SET original='',status='review' WHERE item=? AND field=? AND locale=? AND status IN ('manual','review')",(item["name"],field,locale))
                            continue
                        cur=db.execute("""INSERT INTO sr_translations(item,field,locale,source_lang,original) VALUES(?,?,?,?,?)
                        ON CONFLICT(item,field,locale) DO UPDATE SET source_lang=excluded.source_lang,original=excluded.original,translated=CASE WHEN status IN ('manual','review') THEN translated ELSE NULL END,status=CASE WHEN status IN ('manual','review') THEN 'review' ELSE 'pending' END,attempts=0,retry_at=0
                        WHERE original!=excluded.original OR source_lang!=excluded.source_lang""",(item["name"],field,locale,settings.source,original))
                        count+=cur.rowcount
    return count

async def process_translation_jobs():
    import time
    settings=translation_settings()
    with closing(assignment_db()) as db:
        translation_table(db)
        rows=db.execute("SELECT item,field,locale,source_lang,original,attempts FROM sr_translations WHERE status IN ('pending','failed') AND retry_at<=? ORDER BY retry_at LIMIT 20",(time.time(),)).fetchall()
    async with httpx.AsyncClient(timeout=30,follow_redirects=False,trust_env=False) as client:
        for item,field,locale,source,original,attempts in rows:
            if locale not in settings.targets or source!=settings.source:
                continue
            try:
                with closing(assignment_db()) as db:
                    cached=db.execute("SELECT translated FROM sr_translations WHERE source_lang=? AND locale=? AND original=? AND status='ready' AND translated IS NOT NULL LIMIT 1",(source,locale,original)).fetchone()
                if cached:
                    translated=cached[0]
                else:
                    payload={"q":original,"source":source,"target":locale,"format":"text"}
                    if os.environ.get("LIBRETRANSLATE_API_KEY"):
                        payload["api_key"]=os.environ["LIBRETRANSLATE_API_KEY"]
                    res=await client.post(settings.url.rstrip("/")+"/translate",json=payload)
                    res.raise_for_status()
                    translated=res.json()["translatedText"]
                    if not isinstance(translated,str):
                        raise ValueError()
                status="ready"
            except (httpx.HTTPError,ValueError,KeyError):
                translated=None
                status="failed"
            with closing(assignment_db()) as db:
                with db:
                    db.execute("UPDATE sr_translations SET translated=?,status=?,attempts=?,retry_at=? WHERE item=? AND field=? AND locale=? AND source_lang=? AND original=? AND status IN ('pending','failed')",(translated,status,attempts+1,time.time()+min(3600,30*2**min(attempts,7)) if status=="failed" else 0,item,field,locale,source,original))
            if status=="failed":
                break

async def translation_worker():
    import asyncio,logging
    while True:
        try:
            await reconcile_translations()
            await process_translation_jobs()
        except Exception:
            logging.getLogger("smartrestaurant").warning("Translation worker cycle failed")
        await asyncio.sleep(60)

@app.on_event("startup")
async def start_translation_worker():
    import asyncio
    app.state.translation_task=asyncio.create_task(translation_worker())

@app.on_event("shutdown")
async def stop_translation_worker():
    import asyncio
    task=getattr(app.state,"translation_task",None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

@app.post("/api/setup/translation/catalog")
async def queue_catalog_translations(x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    return {"queued":await reconcile_translations(force=True)}

@app.get("/api/setup/translation/catalog")
def catalog_translation_status(x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    with closing(assignment_db()) as db:
        translation_table(db)
        rows=db.execute("SELECT item,field,locale,original,translated,status FROM sr_translations ORDER BY item,field,locale").fetchall()
    return [{"item":r[0],"field":r[1],"locale":r[2],"original":r[3],"translation":r[4],"status":r[5]} for r in rows]

class ManualTranslation(BaseModel):
    item: str
    field: Literal["item_name","description"]
    locale: str
    original: str
    translation: str = Field(min_length=1,max_length=15000)

@app.post("/api/setup/translation/edit")
def edit_translation(data: ManualTranslation,x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    if not data.translation.strip():
        raise HTTPException(400,"Translation required")
    with closing(assignment_db()) as db:
        with db:
            translation_table(db)
            cur=db.execute("UPDATE sr_translations SET translated=?,status='manual',attempts=0,retry_at=0 WHERE item=? AND field=? AND locale=? AND original=?",(data.translation.strip(),data.item,data.field,data.locale,data.original))
            if not cur.rowcount:
                raise HTTPException(409,"Source changed; refresh translations")
    return {"saved":True}

class IngredientTransferRow(BaseModel):
    name: str = Field(min_length=1,max_length=140)
    category: str = Field(min_length=1,max_length=140)
    uom: str
    kind: Literal["ingredient"] = "ingredient"

class IngredientTransfer(BaseModel):
    ingredients: list[IngredientTransferRow] = Field(min_length=1,max_length=500)
    confirm: bool = False

@app.get("/api/setup/catalog/ingredients-export")
async def ingredients_export(x_setup_key: str=Header(default="")):
    data=await catalog_overview(x_setup_key)
    return {"schema":"smartrestaurant.ingredients.export.v1","ingredients":[{"code":x["name"],"name":x["item_name"],"category":x["item_group"],"uom":x["stock_uom"],"kind":"ingredient","disabled":x["disabled"]} for x in data["Item"] if x.get("is_stock_item") and not x.get("is_sales_item")]}

@app.post("/api/setup/catalog/ingredients-import")
async def ingredients_import(data: IngredientTransfer,x_setup_key: str=Header(default="")):
    import asyncio
    if not hasattr(app.state,"ingredient_import_lock"):
        app.state.ingredient_import_lock=asyncio.Lock()
    async with app.state.ingredient_import_lock:
        catalog=await catalog_overview(x_setup_key)
        groups={x["name"]:x for x in catalog["Item Group"]}
        units={x["name"].casefold():x["name"] for x in catalog["UOM_all"]}
        roots=[x["name"] for x in groups.values() if x.get("is_group") and not x.get("parent_item_group")]
        plan=[]
        seen=set()
        for row in data.ingredients:
            name=row.name.strip()
            category=row.category.strip()
            uom=units.get(row.uom.strip().casefold())
            matches=[x for x in catalog["Item"] if x["item_name"].strip().casefold()==name.casefold()]
            error=None
            code=None
            if not name or not category or name.casefold() in seen:
                error="Empty or duplicate name in file"
            elif not uom:
                error="Unknown UOM: "+row.uom
            elif category in groups and groups[category].get("is_group"):
                error="Category is not a leaf"
            elif category not in groups and len(roots)!=1:
                error="Cannot identify unique root category"
            elif matches:
                if len(matches)==1 and matches[0].get("is_stock_item") and not matches[0].get("is_sales_item") and not matches[0].get("disabled") and matches[0]["stock_uom"]==uom and matches[0]["item_group"]==category:
                    code=matches[0]["name"]
                else:
                    error="Existing item conflicts; review manually"
            seen.add(name.casefold())
            plan.append({"name":name,"category":category,"uom":uom,"code":code,"status":"conflict" if error else "existing" if code else "create","error":error})
        if not data.confirm or any(x["error"] for x in plan):
            return {"applied":False,"ingredients":plan}
        for row in plan:
            if row["code"]:
                continue
            try:
                if row["category"] not in groups:
                    await create_catalog_group(CatalogGroupInput(name=row["category"],parent=roots[0]),x_setup_key)
                    groups[row["category"]]={}
                result=await create_catalog_item(CatalogItemInput(name=row["name"],group=row["category"],uom=row["uom"],kind="ingredient"),x_setup_key)
                row["code"]=result["name"]
                row["status"]="created"
            except HTTPException as exc:
                row["status"]="error"
                row["error"]=exc.detail
                return {"applied":False,"partial":True,"ingredients":plan}
        return {"applied":True,"ingredients":plan}

@app.get("/catalog-transfer",response_class=HTMLResponse)
def catalog_transfer_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Импорт / Экспорт</title><style>body{font:16px system-ui;margin:24px}button,input{font:inherit;padding:8px;margin:6px}table{border-collapse:collapse;width:100%}td,th{padding:8px;border-bottom:1px solid #ddd;text-align:left}</style><a href="/catalog">Каталог</a><h1>Импорт / Экспорт каталога</h1><label id="keyLabel">Ключ настройки <input id="key" type="password"></label><p><input type="file" id="file" accept=".json,application/json"><button id="preview">Предварительный просмотр</button><button id="apply" disabled>Импортировать</button><button id="export">Экспорт ингредиентов с кодами</button><button id="recipes">Активировать черновики рецептов</button></p><p id="status"></p><table><thead><tr><th>Название</th><th>Категория</th><th>Единица</th><th>Код</th><th>Статус</th></tr></thead><tbody id="rows"></tbody></table><script>
const e=id=>document.getElementById(id);e('key').value=sessionStorage.getItem('srSetupKey')||'';let draft=null,decisions={};
async function api(path,body){const r=await fetch('/api/setup/catalog/'+path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(e('key').value)},body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(JSON.stringify(d.detail));return d}
function transfer(confirm){return draft.items?api('dishes-import',{items:draft.items,confirm,decisions}):api('ingredients-import',{ingredients:draft.ingredients,confirm})} function render(d){e('rows').replaceChildren();for(const x of d.ingredients){const tr=document.createElement('tr');for(const v of [x.name,x.category,x.uom,x.code,x.error?JSON.stringify(x.error):x.status+(x.price!==undefined?' · '+x.price+' EUR':'')])tr.insertCell().textContent=v||'—';if(draft?.items && (x.can_update||x.error)){const cell=tr.cells[4];if(x.changes?.length)cell.append(document.createTextNode(' · '+x.changes.join('; ')));const s=document.createElement('select');s.add(new Option('Пропустить','skip'));if(x.can_update)s.add(new Option('Обновить','update'));s.value=decisions[x.name]?.action||'skip';s.onchange=()=>{decisions[x.name]={action:s.value,snapshot:x.snapshot}};cell.append(s)}e('rows').append(tr)}}
e('recipes').onclick=async()=>{try{const p=await api('activate-recipes',{confirm:false});draft=null;render({ingredients:p.rows});e('status').textContent='Готово к активации: '+p.rows.filter(x=>x.status==='ready').length;if(!p.rows.some(x=>x.status==='ready')||!confirm('Активировать готовые рецепты? Состав предварительный, проверьте его с поваром. Существующие рецепты не изменятся.'))return;const d=await api('activate-recipes',{confirm:true});render({ingredients:d.rows});e('status').textContent='Активировано: '+d.activated}catch(err){e('status').textContent=err.message}};e('file').onchange=()=>{draft=null;e('apply').disabled=true};e('preview').onclick=async()=>{e('apply').disabled=true;try{decisions={};draft=JSON.parse(await e('file').files[0].text());const d=await transfer(false);render(d);e('apply').disabled=!draft.items&&d.ingredients.some(x=>x.error);e('status').textContent='Проверено: '+d.ingredients.length}catch(err){e('status').textContent=err.message}};
e('apply').onclick=async()=>{e('apply').disabled=true;try{e('status').textContent='Импорт...';const d=await transfer(true);render(d);e('status').textContent=d.applied?'Импорт завершён. Проверьте статусы строк.':'Импорт остановлен. Проверьте строки и повторите просмотр.'}catch(err){e('status').textContent=err.message}};
e('export').onclick=async()=>{try{const d=await api('ingredients-export');const url=URL.createObjectURL(new Blob([JSON.stringify(d,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='smartrestaurant_ingredients_export.json';a.click();URL.revokeObjectURL(url)}catch(err){e('status').textContent=err.message}};
</script></html>"""

class DishImportIngredient(BaseModel):
    code: str
    name: str
    uom: str
    quantity: float | None = Field(default=None,gt=0,allow_inf_nan=False)
    mode: Literal["required","removable","extra"]
    extra_price: float = Field(default=0,ge=0,allow_inf_nan=False)

class DishImportRow(BaseModel):
    name: str = Field(min_length=1,max_length=140)
    category: str = Field(min_length=1,max_length=140)
    kind: Literal["dish"] = "dish"
    uom: str
    price: float = Field(gt=0,le=1000000,allow_inf_nan=False)
    currency: Literal["EUR"] = "EUR"
    price_list: str = "Standard Selling"
    image_source: str = ""
    ingredients: list[DishImportIngredient] = Field(min_length=1,max_length=200)

class DishImport(BaseModel):
    items: list[DishImportRow] = Field(min_length=1,max_length=500)
    confirm: bool = False
    decisions: dict[str,dict] = Field(default_factory=dict)

@app.post("/api/setup/catalog/dishes-import")
async def dishes_import(data: DishImport,x_setup_key: str=Header(default="")):
    import asyncio,json
    from decimal import Decimal
    get_item_code_settings(x_setup_key)
    if not hasattr(app.state,"ingredient_import_lock"):
        app.state.ingredient_import_lock=asyncio.Lock()
    async with app.state.ingredient_import_lock:
        catalog=await catalog_overview(x_setup_key)
        groups={x["name"]:x for x in catalog["Item Group"]}
        roots=[x["name"] for x in groups.values() if x.get("is_group") and not x.get("parent_item_group")]
        units={x["name"] for x in catalog["UOM_all"]}
        items={x["name"]:x for x in catalog["Item"]}
        plan=[]
        seen=set()
        for d in data.items:
            errors=[]
            name=d.name.strip()
            category=d.category.strip()
            matches=[x for x in items.values() if x["item_name"].strip().casefold()==name.casefold()]
            code=None
            old_category=None
            changes=[]
            if not name or not category or name.casefold() in seen:
                errors.append("Empty or duplicate name")
            seen.add(name.casefold())
            if d.uom not in units or (category in groups and groups[category].get("is_group")) or (category not in groups and len(roots)!=1):
                errors.append("Invalid category or UOM")
            if not any(p["name"]==d.price_list and p["currency"]==d.currency and p["selling"] and p["enabled"] for p in catalog["Price List"]):
                errors.append("Invalid price list")
            if Decimal(str(d.price))!=Decimal(str(d.price)).quantize(Decimal("0.01")):
                errors.append("Invalid price precision")
            if matches:
                if len(matches)==1 and not matches[0]["is_stock_item"] and matches[0]["is_sales_item"] and not matches[0]["disabled"] and matches[0]["stock_uom"]==d.uom:
                    code=matches[0]["name"]
                    old_category=matches[0]["item_group"]
                    if old_category!=category:
                        changes.append("Category: "+old_category+" → "+category)
                else:
                    errors.append("Existing dish conflicts")
            prices=[p for p in catalog["Item Price"] if code and p["item_code"]==code and p["price_list"]==d.price_list]
            if prices and (len(prices)!=1 or any(p["uom"]!=d.uom or p.get("customer") or p.get("supplier") or p.get("batch_no") or p.get("valid_upto") or p.get("packing_unit") or (p.get("valid_from") and p["valid_from"]>date.today().isoformat()) for p in prices)):
                errors.append("Special or ambiguous price; review in catalog")
            old_price=prices[0]["price_list_rate"] if len(prices)==1 else None
            if old_price is not None and old_price!=d.price:
                changes.append(f"Price: {old_price} → {d.price} EUR")
            used=set()
            for ing in d.ingredients:
                x=items.get(ing.code)
                k=(ing.code,ing.mode=="extra")
                if not x or x["disabled"] or not x["is_stock_item"] or x["is_sales_item"] or x["stock_uom"]!=ing.uom or x["item_name"]!=ing.name or k in used:
                    errors.append("Invalid ingredient: "+ing.code)
                used.add(k)
            snapshot={"code":code,"category":old_category,"price":old_price,"price_name":prices[0]["name"] if len(prices)==1 else None}
            decision=data.decisions.get(name,{})
            action=decision.get("action")
            if action=="update" and decision.get("snapshot")!=snapshot:
                errors.append("Existing record changed; preview again")
            skip=action=="skip" or bool(errors) or (bool(changes) and action!="update")
            plan.append({"name":name,"category":category,"uom":d.uom,"price":d.price,"code":code,"status":"conflict" if errors else "review" if changes else "existing" if code else "create","error":"; ".join(errors) or None,"changes":changes,"snapshot":snapshot,"can_update":bool(changes and not errors),"skip":skip,"has_price":bool(prices)})
        if not data.confirm:
            return {"applied":False,"ingredients":plan}
        for d,row in zip(data.items,plan):
            if row["skip"]:
                row["status"]="skipped"
                continue
            try:
                if not row["code"] or row["snapshot"]["category"]!=row["category"]:
                    if row["category"] not in groups:
                        await create_catalog_group(CatalogGroupInput(name=row["category"],parent=roots[0]),x_setup_key)
                        groups[row["category"]]={}
                    if not row["code"]:
                        result=await create_catalog_item(CatalogItemInput(name=row["name"],group=row["category"],uom=d.uom,kind="dish"),x_setup_key)
                        row["code"]=result["name"]
                    else:
                        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=30) as client:
                            await menu_login(client)
                            res=await client.put("/api/resource/Item/"+quote(row["code"],safe=""),json={"item_group":row["category"]})
                            res.raise_for_status()
                if not row["has_price"] or row["snapshot"]["price"]!=d.price:
                    await save_catalog_price(CatalogPriceInput(code=row["code"],price_list=d.price_list,rate=d.price,expected_name=row["snapshot"]["price_name"],expected_rate=row["snapshot"]["price"]),x_setup_key)
                with closing(assignment_db()) as db:
                    db.execute("CREATE TABLE IF NOT EXISTS sr_recipe_drafts (item TEXT PRIMARY KEY,payload TEXT NOT NULL)")
                    db.execute("INSERT OR IGNORE INTO sr_recipe_drafts(item,payload) VALUES(?,?)",(row["code"],json.dumps(d.model_dump(),ensure_ascii=False)))
                    db.commit()
                row["status"]="saved; recipe draft"
            except (HTTPException,httpx.HTTPError) as exc:
                row["status"]="error"
                row["error"]=exc.detail if isinstance(exc,HTTPException) else "ERPNext request failed"
        return {"applied":not any(x["status"]=="error" for x in plan),"ingredients":plan}

@app.get("/api/setup/catalog/recipe-draft")
async def get_recipe_draft(code: str,x_setup_key: str=Header(default="")):
    import json
    get_item_code_settings(x_setup_key)
    with closing(assignment_db()) as db:
        db.execute("CREATE TABLE IF NOT EXISTS sr_recipe_drafts (item TEXT PRIMARY KEY,payload TEXT NOT NULL)")
        row=db.execute("SELECT payload FROM sr_recipe_drafts WHERE item=?",(code,)).fetchone()
    return {"draft":json.loads(row[0]) if row else None}

@app.get("/api/setup/catalog/photos")
async def catalog_photo_options(x_setup_key: str=Header(default="")):
    catalog=await catalog_overview(x_setup_key)
    return {"items":[{"code":x["name"],"name":x["item_name"],"image":x.get("image") or ""} for x in catalog["Item"] if not x["disabled"] and not x["is_stock_item"] and x["is_sales_item"]]}

@app.get("/catalog-photos",response_class=HTMLResponse)
async def catalog_photos_page():
    return """<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Фотографии блюд</title><style>body{font:16px system-ui;margin:24px}button,input{font:inherit;margin:6px;padding:8px}table{width:100%;border-collapse:collapse}td,th{text-align:left;padding:8px;border-bottom:1px solid #ddd}img{width:80px;height:60px;object-fit:contain}button:disabled{opacity:.5}</style><a href="/catalog">Каталог</a><h1>Массовая загрузка фотографий</h1><p>Выберите файлы с именами FOOD-00001.jpg и т. п. JPEG, PNG, WebP до 5 МБ.</p><label>Ключ настройки (если требуется)<input id="key" type="password"></label><p><input id="files" type="file" multiple accept=".jpg,.jpeg,.png,.webp"><button id="preview">Проверить</button><button id="upload" disabled>Загрузить выбранные</button></p><p id="status"></p><progress id="progress" value="0" max="1"></progress><table><thead><tr><th>Файл</th><th>Блюдо</th><th>Новое фото</th><th>Текущее фото</th><th>Загрузить / заменить</th><th>Статус</th></tr></thead><tbody id="rows"></tbody></table><script>
const e=id=>document.getElementById(id);e('key').value=sessionStorage.getItem('srSetupKey')||'';let rows=[],urls=[];
async function api(path,body){const r=await fetch('/api/setup/catalog/'+path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(e('key').value)},body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(JSON.stringify(d.detail));return d}
function reset(){for(const u of urls)URL.revokeObjectURL(u);urls=[];rows=[];e('rows').replaceChildren();e('upload').disabled=true}
function photo(cell,src){const img=document.createElement('img');img.src=src;cell.append(img)}
e('files').onchange=reset;
e('preview').onclick=async()=>{reset();e('preview').disabled=true;e('files').disabled=true;try{const d=await api('photos');const items=new Map(d.items.map(x=>[x.code,x]));const files=Array.from(e('files').files);const counts=new Map();for(const f of files){const code=f.name.replace(/\\.[^.]+$/,'');counts.set(code,(counts.get(code)||0)+1)}
for(const f of files){const code=f.name.replace(/\\.[^.]+$/,'');const item=items.get(code);const error=!/\\.(jpe?g|png|webp)$/i.test(f.name)?'Неверный формат':!f.size||f.size>5*1024*1024?'Неверный размер':counts.get(code)>1?'Дубликат кода':!item?'Блюдо не найдено':'';const tr=e('rows').insertRow();tr.insertCell().textContent=f.name;tr.insertCell().textContent=item?item.name:'—';const u=URL.createObjectURL(f);urls.push(u);photo(tr.insertCell(),u);const old=tr.insertCell();if(item?.image)photo(old,item.image.startsWith('/files/')?'/public-photo/'+encodeURIComponent(item.image.slice(7)):'/images/'+encodeURIComponent(code));else old.textContent='—';const check=document.createElement('input');check.type='checkbox';check.disabled=!!error;check.checked=!error&&!item.image;tr.insertCell().append(check);const status=tr.insertCell();status.textContent=error||(item.image?'Подтвердите замену':'Готово');rows.push({f,item,check,status})}
e('upload').disabled=!rows.some(x=>!x.check.disabled);e('status').textContent='Проверено: '+files.length}catch(err){e('status').textContent=err.message}finally{e('preview').disabled=false;e('files').disabled=false}};
function encode(f){return new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(',')[1]);reader.onerror=()=>reject(Error('Ошибка чтения файла'));reader.readAsDataURL(f)})}
e('upload').onclick=async()=>{const selected=rows.filter(x=>x.check.checked&&!x.check.disabled);if(!selected.length)return;if(!confirm('Загрузить фотографий: '+selected.length+'?'))return;e('upload').disabled=true;e('preview').disabled=true;e('files').disabled=true;for(const x of rows)x.check.disabled=true;let ok=0,failed=0;e('progress').max=selected.length;e('progress').value=0;try{for(const x of selected){x.status.textContent='Загрузка...';try{await api('item/photo',{code:x.item.code,content:await encode(x.f),check_existing:true,expected_image:x.item.image});x.status.textContent='Загружено';ok++}catch(err){x.status.textContent=err.message;failed++}e('progress').value=ok+failed;e('status').textContent='Загружено: '+ok+'; ошибок: '+failed+' / '+selected.length}}finally{e('preview').disabled=false;e('files').disabled=false}};
</script></html>"""

@app.get("/public-photo/{filename:path}")
async def public_dish_photo(filename: str,request: Request):
    # Proxy only flat public image filenames, without ERPNext authentication.
    import re
    if not filename or len(filename)>255 or filename.startswith(".") or "/" in filename or chr(92) in filename or any(ord(x)<32 for x in filename) or not re.search(r"\.(jpe?g|png|webp)$",filename,re.I):
        raise HTTPException(404,"Public image unavailable")
    headers={}
    for key in ("if-none-match","if-modified-since"):
        if key in request.headers:
            headers[key]=request.headers[key]
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=45,follow_redirects=False) as client:
            async with client.stream("GET","/files/"+quote(filename,safe=""),headers=headers) as photo:
                out={k:photo.headers[k] for k in ("etag","last-modified") if k in photo.headers}
                out.update({"Cache-Control":"public, max-age=0, must-revalidate","X-Content-Type-Options":"nosniff"})
                if photo.status_code==304:
                    return Response(status_code=304,headers=out)
                photo.raise_for_status()
                mime=photo.headers.get("content-type","").split(";")[0]
                if mime not in ("image/jpeg","image/png","image/webp"):
                    raise HTTPException(404,"Unsupported image")
                raw=bytearray()
                async for chunk in photo.aiter_bytes():
                    raw.extend(chunk)
                    if len(raw)>5*1024*1024:
                        raise HTTPException(413,"Photo too large")
                return Response(content=bytes(raw),media_type=mime,headers=out)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(404 if exc.response.status_code==404 else 502,"Public photo request failed")
    except httpx.RequestError:
        raise HTTPException(503,"Photo service temporarily unavailable")

class ActivateRecipesInput(BaseModel):
    confirm: bool = False

@app.post("/api/setup/catalog/activate-recipes")
async def activate_recipe_drafts(data: ActivateRecipesInput,x_setup_key: str=Header(default="")):
    import json
    catalog=await catalog_overview(x_setup_key)
    items={x["name"]:x for x in catalog["Item"]}
    results=[]
    activated=0
    with closing(assignment_db()) as db:
        recipe_table(db)
        db.execute("CREATE TABLE IF NOT EXISTS sr_recipe_drafts (item TEXT PRIMARY KEY,payload TEXT NOT NULL)")
        for code,payload in db.execute("SELECT item,payload FROM sr_recipe_drafts ORDER BY item").fetchall():
            dish=items.get(code,{})
            row={"code":code,"name":dish.get("item_name",code),"category":dish.get("item_group",""),"uom":dish.get("stock_uom",""),"status":"ready"}
            results.append(row)
            if db.execute("SELECT 1 FROM sr_recipes WHERE item=?",(code,)).fetchone():
                row["status"]="existing; skipped"
                continue
            try:
                draft=DishImportRow.model_validate_json(payload)
                if not dish or dish.get("disabled") or dish.get("is_stock_item") or not dish.get("is_sales_item"):
                    raise ValueError("Dish unavailable")
                rows=[]
                seen=set()
                for ing in draft.ingredients:
                    source=items.get(ing.code,{})
                    key=(ing.code,ing.mode=="extra")
                    if not source or source.get("disabled") or not source.get("is_stock_item") or source.get("is_sales_item") or source.get("stock_uom")!=ing.uom or key in seen:
                        raise ValueError("Invalid ingredient: "+ing.code)
                    if (ing.mode!="extra" and ing.extra_price!=0) or abs(ing.extra_price*100-round(ing.extra_price*100))>0.000001:
                        raise ValueError("Invalid surcharge: "+ing.code)
                    seen.add(key)
                    rows.append({"item":ing.code,"qty":ing.quantity,"mode":ing.mode,"required":ing.mode=="required","included_by_default":ing.mode!="extra","extra_price":ing.extra_price,"uom":ing.uom})
                if not rows:
                    raise ValueError("Empty recipe")
                if data.confirm:
                    cur=db.execute("INSERT OR IGNORE INTO sr_recipes(item,payload) VALUES(?,?)",(code,json.dumps(rows,ensure_ascii=False)))
                    row["status"]="activated" if cur.rowcount else "existing; skipped"
                    activated+=cur.rowcount
            except ValueError as exc:
                row["status"]="invalid"
                row["error"]=str(exc)
        db.commit()
    return {"activated":activated,"rows":results}


class CustomerTerminalInput(BaseModel):
    name: str = Field(min_length=1,max_length=80)
    profile: str
    room: str

def terminal_table(db):
    db.execute("CREATE TABLE IF NOT EXISTS sr_customer_terminals (name TEXT PRIMARY KEY, profile TEXT NOT NULL, room TEXT NOT NULL, token_hash TEXT NOT NULL)")

@app.get("/api/setup/customer-terminals")
async def customer_terminals(x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=40) as client:
        await menu_login(client)
        profiles=await menu_list(client,"POS Profile",["name","branch","restaurant","currency"])
        rooms=await menu_list(client,"URY Room",["name","branch"])
    with closing(assignment_db()) as db:
        terminal_table(db)
        terminals=[dict(name=n,profile=p,room=r) for n,p,r in db.execute("SELECT name,profile,room FROM sr_customer_terminals")]
    return {"profiles":profiles,"rooms":rooms,"terminals":terminals}

@app.post("/api/setup/customer-terminals")
async def create_customer_terminal(data: CustomerTerminalInput,x_setup_key: str=Header(default="")):
    import hashlib
    options=await customer_terminals(x_setup_key)
    profile=next((p for p in options["profiles"] if p["name"]==data.profile),None)
    if not profile or not any(r["name"]==data.room and r["branch"]==profile["branch"] for r in options["rooms"]):
        raise HTTPException(400,"Invalid terminal workplace")
    token=secrets.token_urlsafe(32)
    with closing(assignment_db()) as db:
        terminal_table(db)
        db.execute("INSERT OR REPLACE INTO sr_customer_terminals VALUES (?,?,?,?)",(data.name,data.profile,data.room,hashlib.sha256(token.encode()).hexdigest()))
        db.commit()
    return {"username":data.name,"password":token,"url":"/self-service"}

@app.delete("/api/setup/customer-terminals")
def revoke_customer_terminal(name: str,x_setup_key: str=Header(default="")):
    get_item_code_settings(x_setup_key)
    with closing(assignment_db()) as db:
        terminal_table(db)
        db.execute("DELETE FROM sr_customer_terminals WHERE name=?",(name,))
        db.commit()
    return {"revoked":True}

def customer_identity(request: Request):
    import base64,hashlib
    try:
        scheme,encoded=request.headers.get("authorization","").split(" ",1)
        if scheme.lower()!="basic": raise ValueError()
        name,token=base64.b64decode(encoded,validate=True).decode("utf-8").split(":",1)
        with closing(assignment_db()) as db:
            terminal_table(db)
            row=db.execute("SELECT profile,room,token_hash FROM sr_customer_terminals WHERE name=?",(name,)).fetchone()
        if row and secrets.compare_digest(row[2],hashlib.sha256(token.encode()).hexdigest()):
            return row[0],row[1]
    except (ValueError,UnicodeError):
        pass
    raise HTTPException(401,"Terminal authentication required",headers={"WWW-Authenticate":'Basic realm="SmartRestaurant Customer", charset="UTF-8"'})

@app.get("/api/customer/menu")
async def customer_menu(request: Request,response: Response):
    profile,room=customer_identity(request)
    response.headers["Cache-Control"]="no-store"
    try:
        async with httpx.AsyncClient(base_url=os.environ["ERPNEXT_URL"].rstrip("/"),timeout=40) as client:
            await menu_login(client)
            p=await client.get("/api/resource/POS%20Profile/"+quote(profile,safe=""))
            p.raise_for_status()
            selected=p.json()["data"]
            r=await client.get("/api/resource/URY%20Room/"+quote(room,safe=""))
            r.raise_for_status()
            if selected.get("disabled") or r.json()["data"].get("branch")!=selected.get("branch"):
                raise HTTPException(403,"Terminal workplace unavailable")
            result=await shared_pos_menu(client,selected,room)
            for item in result["items"]:
                item["modifiers"]=[m for m in item["modifiers"] if m["mode"]!="required"]
            return result
    except httpx.HTTPError:
        raise HTTPException(502,"Unable to load customer menu")

@app.get("/self-service",response_class=HTMLResponse)
def customer_page(request: Request):
    customer_identity(request)
    page=pos_page()
    page=page.replace('<a id="office" href="/employee">Кабинет</a><select id="profile"></select><select id="room"></select><button id="refresh">Обновить</button>','<span id="office" hidden></span><select id="profile" hidden></select><select id="room" hidden></select><button id="refresh" hidden></button>')
    page=page.replace('SmartRestaurant POS','SmartRestaurant')
    page=page.replace("'/api/pos/menu?'","'/api/customer/menu?'")
    page=page.replace("options('profile',d.profiles.map(x=>({value:x.name})),d.profile);options('room',d.profiles.find(x=>x.name===d.profile).rooms.map(x=>({value:x})),d.room);","")
    page=page.replace("location.replace(new URLSearchParams(location.search).get('kiosk')==='1'?'/kiosk/pos':'/login');return","throw Error('Terminal authentication required')")
    page=page.replace("</style>","#items button{min-height:180px;font-size:18px}#items img{height:140px}#items{grid-template-columns:repeat(auto-fill,minmax(180px,1fr))}</style>")
    return HTMLResponse(page,headers={"Cache-Control":"no-store"})

@app.get("/customer-terminals",response_class=HTMLResponse)
def customer_terminal_page():
    return """<!doctype html><meta charset="utf-8"><title>Customer terminals</title><h2>Терминалы клиентов</h2><p><input id="key" type="password" placeholder="Ключ настройки"><button onclick="load()">Загрузить</button></p><input id="name" placeholder="Имя терминала"><select id="profile"></select><select id="room"></select><button onclick="create()">Создать / заменить пароль</button><pre id="result"></pre><div id="list"></div><script>
const e=id=>document.getElementById(id);let data;e('key').value=sessionStorage.getItem('srSetupKey')||'';async function api(method='GET',body=null,query=''){const r=await fetch('/api/setup/customer-terminals'+query,{method,headers:{'Content-Type':'application/json','X-Setup-Key':encodeURIComponent(e('key').value)},body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(JSON.stringify(d));return d}
function rooms(){const p=data.profiles.find(x=>x.name===e('profile').value);e('room').replaceChildren(...data.rooms.filter(x=>x.branch===p?.branch).map(x=>new Option(x.name,x.name)))}
async function load(){try{data=await api();e('profile').replaceChildren(...data.profiles.map(x=>new Option(x.name,x.name)));rooms();e('list').replaceChildren();for(const t of data.terminals){const p=document.createElement('p');p.textContent=t.name+' — '+t.profile+' / '+t.room+' ';const b=document.createElement('button');b.textContent='Отозвать';b.onclick=async()=>{if(confirm('Отозвать доступ?')){await api('DELETE',null,'?name='+encodeURIComponent(t.name));load()}};p.append(b);e('list').append(p)}}catch(x){e('result').textContent=x.message}}
e('profile').onchange=rooms;async function create(){try{if(data.terminals.some(t=>t.name===e('name').value)&&!confirm('Заменить пароль?'))return;const d=await api('POST',{name:e('name').value,profile:e('profile').value,room:e('room').value});e('result').textContent=JSON.stringify(d,null,2);load()}catch(x){e('result').textContent=x.message}}load();
</script>"""
