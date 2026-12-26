const $=s=>document.querySelector(s);

let papers=[],selectedIds=[],collections=[],toastTimer;

const esc=s=>String(s??"").replace(/[&<>"']/g,c=>({
    "&":"&amp;",
    "<":"&lt;",
    ">":"&gt;",
    '"':"&quot;",
    "'":"&#39;"
}[c]));

async function api(url,options={}){
    const r=await fetch(url,options);
    let d;

    try{
        d=await r.json();
    }catch{
        d={detail:"Unexpected response"};
    }

    if(!r.ok)throw new Error(d.detail||"Request failed");
    return d;
}

function toast(s){
    const el=$("#toast");
    el.textContent=s;
    el.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer=setTimeout(()=>el.classList.remove("show"),2800);
}

function showPage(name){
    const lib=name==="library";

    $("#library-page").classList.toggle("hidden",!lib);
    $("#assistant-page").classList.toggle("hidden",lib);

    $("#breadcrumb-page").textContent=lib?"Library":"AI assistant";

    document.querySelectorAll(".nav").forEach(b=>
        b.classList.toggle("active",b.dataset.page===name)
    );
}

document.querySelectorAll(".nav").forEach(b=>
    b.onclick=()=>showPage(b.dataset.page)
);

function date(s){
    try{
        return new Date(s).toLocaleDateString(undefined,{
            month:"short",
            year:"numeric"
        });
    }catch{
        return "";
    }
}

async function refresh(){
    try{
        papers=await api("/api/papers");

        $("#paper-total").textContent=papers.length;

        renderPapers();
        renderPicker();

        await loadCollections();

    }catch(e){
        toast(e.message);
    }
}

function renderPapers(){

    const q=$("#search").value.toLowerCase();

    const rows=papers.filter(p=>
        (p.title+" "+p.filename).toLowerCase().includes(q)
    );

    $("#papers").innerHTML=rows.map(p=>`
        <article class="paper-card">
            <div class="paper-card-top">
                <span class="pdf-badge">PDF</span>
                <span>${p.page_count} pages</span>
            </div>

            <h3>${esc(p.title)}</h3>

            <div class="paper-meta">
                ${esc(p.filename)} · ${date(p.created_at)}
            </div>

            <div class="card-actions">
                <button class="ask" data-ask="${p.id}">
                    Ask about it ↗
                </button>

                <button data-sum="${p.id}">
                    Summary
                </button>

                <button class="delete" data-del="${p.id}">
                    Delete
                </button>
            </div>
        </article>
    `).join("");

    $("#empty").classList.toggle("hidden",rows.length>0);

    document.querySelectorAll("[data-ask]").forEach(b=>
        b.onclick=()=>{
            selectedIds=[b.dataset.ask];
            showPage("assistant");
            renderPicker();
            updateSelected();
        }
    );

    document.querySelectorAll("[data-sum]").forEach(b=>
        b.onclick=()=>summary(b.dataset.sum)
    );

    document.querySelectorAll("[data-del]").forEach(b=>
        b.onclick=()=>removePaper(b.dataset.del)
    );
}

$("#search").oninput=renderPapers;

function renderPicker(){

    const el=$("#paper-picker");

    el.innerHTML=papers.map(p=>`
        <label>
            <input
                type="checkbox"
                value="${p.id}"
                ${selectedIds.includes(p.id)?"checked":""}
            >
            ${esc(p.title.slice(0,65))}
        </label>
    `).join("");

    el.querySelectorAll("input").forEach(x=>
        x.onchange=()=>{

            if(x.checked){

                if(selectedIds.length>=5){
                    x.checked=false;
                    toast("Select up to five papers");
                    return;
                }

                selectedIds.push(x.value);

            }else{

                selectedIds=selectedIds.filter(id=>id!==x.value);

            }

            updateSelected();
        }
    );

    updateSelected();
}

function updateSelected(){

    $("#selected-count").textContent=selectedIds.length
        ?`${selectedIds.length} paper${selectedIds.length>1?"s":""} selected`
        :"Choose up to five papers";

    $("#paper-picker").querySelectorAll("input").forEach(x=>
        x.checked=selectedIds.includes(x.value)
    );
}

$("#select-papers").onclick=()=>
    $("#paper-picker").classList.toggle("hidden");

$("#file-input").onchange=async e=>{

    const f=e.target.files[0];

    if(!f)return;

    const n=$("#upload-status");

    n.classList.remove("hidden");
    n.textContent="Uploading PDF and extracting readable text…";

    const fd=new FormData();

    fd.append("file",f);

    try{

        const p=await api("/api/papers/upload",{
            method:"POST",
            body:fd
        });

        toast("Paper added to your library");

        selectedIds=[p.id];

        await refresh();

    }catch(err){

        toast(err.message);

    }finally{

        n.classList.add("hidden");
        e.target.value="";

    }
};

function addMessage(role,text,sources=[]){

    const wrap=document.createElement("div");

    wrap.className="chat-message "+(role==="user"?"user":"");

    const who=document.createElement("div");

    who.className="message-who";
    who.textContent=role==="user"?"YOU":"RESEARCHMATE";

    const bubble=document.createElement("div");

    bubble.className="message-bubble";
    bubble.textContent=text;

    wrap.append(who,bubble);

    if(sources.length){

        const box=document.createElement("div");

        box.className="source-list";
        box.textContent=`${sources.length} supporting passage(s)`;

        sources.forEach(s=>{

            const d=document.createElement("details");

            const sum=document.createElement("summary");

            sum.textContent=`${s.paper_title} · Page ${s.page}`;

            const p=document.createElement("div");

            p.textContent=s.text;

            d.append(sum,p);
            box.append(d);

        });

        wrap.append(box);
    }

    $("#messages").append(wrap);

    $("#messages").scrollTop=$("#messages").scrollHeight;
}

function resetWelcome(){

    const w=document.createElement("div");

    w.className="welcome";

    w.innerHTML=`
        <div class="welcome-icon">✳</div>

        <h3>What are you investigating?</h3>

        <p>Ask a question grounded in your selected papers.</p>

        <div class="prompt-list">

            <button data-question="What is the main research question?">
                Main research question <span>→</span>
            </button>

            <button data-question="Describe the experimental methods and study design.">
                Experimental methods <span>→</span>
            </button>

            <button data-question="What are the main findings and limitations?">
                Findings and limitations <span>→</span>
            </button>

        </div>
    `;

    $("#messages").append(w);

    w.querySelectorAll("[data-question]").forEach(b=>
        b.onclick=()=>{
            $("#question").value=b.dataset.question;
            $("#ask-form").requestSubmit();
        }
    );
}

$("#ask-form").onsubmit=async e=>{

    e.preventDefault();

    const q=$("#question").value.trim();

    if(!q)return;

    if(!selectedIds.length){

        toast("Select at least one paper");

        $("#paper-picker").classList.remove("hidden");

        return;
    }

    $("#question").value="";

    addMessage("user",q);

    const wait=document.createElement("div");

    wait.className="chat-message";

    wait.innerHTML=`
        <div class="message-who">RESEARCHMATE</div>
        <div class="message-bubble">Searching selected papers…</div>
    `;

    $("#messages").append(wait);

    try{

        const d=await api("/api/ask",{
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
                paper_ids:selectedIds,
                question:q
            })
        });

        wait.remove();

        addMessage("assistant",d.answer,d.sources);

    }catch(err){

        wait.remove();

        addMessage("assistant","Request failed: "+err.message);

    }
};

async function summary(id){

    try{

        const d=await api(`/api/papers/${id}/summary`,{
            method:"POST"
        });

        selectedIds=[id];

        showPage("assistant");

        renderPicker();

        $("#messages").innerHTML="";

        addMessage("assistant",d.summary);

    }catch(e){

        toast(e.message);

    }
}

$("#summarize").onclick=()=>
    selectedIds.length
        ?summary(selectedIds[0])
        :toast("Select a paper first");

async function removePaper(id){

    if(!confirm("Delete this paper and its extracted text?"))return;

    try{

        await api(`/api/papers/${id}`,{
            method:"DELETE"
        });

        selectedIds=selectedIds.filter(x=>x!==id);

        toast("Paper deleted");

        await refresh();

    }catch(e){

        toast(e.message);

    }
}

/* =====================================
   COLLECTIONS
===================================== */

async function loadCollections(){

    collections=await api("/api/collections");

    $("#collection-list").innerHTML=collections.length

        ?collections.map(c=>`
            <button
                class="collection-entry"
                data-collection="${c.id}"
            >
                ${esc(c.name)}
            </button>
        `).join("")

        :'<div class="muted-small">No collections yet</div>';

    document.querySelectorAll("[data-collection]").forEach(b=>
        b.onclick=()=>openCollection(b.dataset.collection)
    );
}

/* Create collection modal dynamically */

function createCollectionModal(){

    let modal=$("#collection-modal");

    if(modal)return modal;

    modal=document.createElement("div");

    modal.id="collection-modal";

    modal.style.cssText=`
        position:fixed;
        inset:0;
        background:rgba(15,23,42,.65);
        z-index:9999;
        display:none;
        align-items:center;
        justify-content:center;
        padding:20px;
    `;

    modal.innerHTML=`
        <div style="
            background:white;
            width:100%;
            max-width:650px;
            max-height:85vh;
            overflow-y:auto;
            border-radius:16px;
            padding:24px;
            box-shadow:0 20px 60px rgba(0,0,0,.2);
            color:#1d2941;
        ">

            <div style="
                display:flex;
                justify-content:space-between;
                align-items:center;
                gap:12px;
            ">

                <div>
                    <h2 id="collection-modal-title"
                        style="margin:0 0 5px">
                        Collection
                    </h2>

                    <p id="collection-modal-count"
                       style="margin:0;color:#8490a4">
                    </p>
                </div>

                <button id="collection-close"
                    style="
                        border:0;
                        background:#f1f2f7;
                        border-radius:8px;
                        padding:9px 13px;
                        cursor:pointer;
                    ">
                    ✕
                </button>

            </div>

            <hr style="
                border:0;
                border-top:1px solid #e9ecf3;
                margin:20px 0;
            ">

            <h3 style="font-size:15px">
                Papers in this collection
            </h3>

            <div id="collection-papers"></div>

            <hr style="
                border:0;
                border-top:1px solid #e9ecf3;
                margin:20px 0;
            ">

            <h3 style="font-size:15px">
                Add papers from your library
            </h3>

            <div id="collection-add-list"></div>

            <button id="collection-add-button"
                style="
                    margin-top:14px;
                    background:#705de8;
                    color:white;
                    border:0;
                    border-radius:8px;
                    padding:11px 17px;
                    cursor:pointer;
                ">
                Add selected papers
            </button>

            <button id="collection-ask-button"
                style="
                    margin-top:14px;
                    margin-left:8px;
                    background:#35a984;
                    color:white;
                    border:0;
                    border-radius:8px;
                    padding:11px 17px;
                    cursor:pointer;
                ">
                Ask about collection
            </button>

        </div>
    `;

    document.body.append(modal);

    $("#collection-close").onclick=()=>modal.style.display="none";

    modal.onclick=e=>{
        if(e.target===modal)modal.style.display="none";
    };

    return modal;
}

async function openCollection(id){

    try{

        const collection=collections.find(c=>c.id===id);

        if(!collection){
            toast("Collection not found");
            return;
        }

        const list=await api(`/api/collections/${id}/papers`);

        const modal=createCollectionModal();

        modal.dataset.collectionId=id;

        $("#collection-modal-title").textContent=collection.name;

        $("#collection-modal-count").textContent=
            `${list.length} paper${list.length===1?"":"s"} in this collection`;

        const paperArea=$("#collection-papers");

        if(!list.length){

            paperArea.innerHTML=`
                <p style="color:#8490a4;padding:12px 0">
                    This collection is empty. Add papers using the section below.
                </p>
            `;

        }else{

            paperArea.innerHTML=list.map(p=>`

                <div style="
                    display:flex;
                    justify-content:space-between;
                    align-items:center;
                    gap:12px;
                    padding:13px 0;
                    border-bottom:1px solid #e9ecf3;
                ">

                    <div style="min-width:0">

                        <div style="
                            font-weight:600;
                            overflow-wrap:anywhere;
                        ">
                            ${esc(p.title)}
                        </div>

                        <small style="color:#8490a4">
                            ${esc(p.filename)} · ${p.page_count} pages
                        </small>

                    </div>

                    <button
                        data-open-paper="${p.id}"
                        style="
                            flex-shrink:0;
                            border:0;
                            background:#f0edff;
                            color:#5a49d1;
                            padding:9px 12px;
                            border-radius:7px;
                            cursor:pointer;
                        "
                    >
                        Open ↗
                    </button>

                </div>

            `).join("");

        }

        document.querySelectorAll("[data-open-paper]").forEach(b=>

            b.onclick=()=>{

                selectedIds=[b.dataset.openPaper];

                modal.style.display="none";

                showPage("assistant");

                renderPicker();

                $("#messages").innerHTML="";

                resetWelcome();

            }

        );

        const memberIds=new Set(list.map(p=>p.id));

        const available=papers.filter(p=>!memberIds.has(p.id));

        const addArea=$("#collection-add-list");

        if(!available.length){

            addArea.innerHTML=`
                <p style="color:#8490a4">
                    All papers in your library are already in this collection.
                </p>
            `;

        }else{

            addArea.innerHTML=available.map(p=>`

                <label style="
                    display:flex;
                    align-items:center;
                    gap:10px;
                    padding:9px 0;
                    border-bottom:1px solid #e9ecf3;
                ">

                    <input
                        type="checkbox"
                        value="${p.id}"
                        data-add-paper
                    >

                    <span style="overflow-wrap:anywhere">
                        ${esc(p.title)}
                    </span>

                </label>

            `).join("");

        }

        $("#collection-add-button").onclick=async()=>{

            const checked=[
                ...addArea.querySelectorAll("[data-add-paper]:checked")
            ];

            if(!checked.length){

                toast("Select at least one paper to add");

                return;
            }

            const button=$("#collection-add-button");

            button.disabled=true;
            button.textContent="Adding…";

            try{

                for(const input of checked){

                    await api(`/api/collections/${id}/papers`,{
                        method:"POST",
                        headers:{"Content-Type":"application/json"},
                        body:JSON.stringify({
                            paper_id:input.value
                        })
                    });

                }

                toast(`${checked.length} paper(s) added`);

                await openCollection(id);

            }catch(e){

                toast(e.message);

            }finally{

                button.disabled=false;
                button.textContent="Add selected papers";

            }

        };

        $("#collection-ask-button").onclick=()=>{

            if(!list.length){

                toast("Add papers to this collection first");

                return;
            }

            if(list.length>5){

                toast("This collection has more than five papers. Select up to five.");

                return;
            }

            selectedIds=list.map(p=>p.id);

            modal.style.display="none";

            showPage("assistant");

            renderPicker();

            $("#messages").innerHTML="";

            resetWelcome();

            toast(`${selectedIds.length} collection paper(s) selected`);

        };

        modal.style.display="flex";

    }catch(e){

        toast(e.message);

    }
}

$("#new-collection").onclick=async()=>{

    const name=prompt("Collection name:");

    if(!name||!name.trim())return;

    try{

        await api("/api/collections",{
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({
                name:name.trim()
            })
        });

        await loadCollections();

        toast("Collection created");

    }catch(e){

        toast(e.message);

    }
};

/* =====================================
   APPLICATION STARTUP
===================================== */

(async()=>{

    try{

        const h=await api("/api/health");

        $("#health").innerHTML=`
            <i style="background:${h.ai_enabled?"#39aa83":"#e5ae4c"}"></i>
            ${h.ai_enabled?"AI connected":"Retrieval mode"}
        `;

    }catch{

        $("#health").textContent="API unavailable";

    }

    await refresh();

    resetWelcome();

})();
