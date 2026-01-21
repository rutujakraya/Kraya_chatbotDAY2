const chatEl = document.getElementById('chat');
const form = document.getElementById('askForm');
const input = document.getElementById('question');

function addMessage(text, who='system'){
  const wrap = document.createElement('div');
  wrap.className = 'msg ' + (who==='user' ? 'user' : 'system');

  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  bubble.innerText = text;
  wrap.appendChild(bubble);

  chatEl.appendChild(wrap);
  chatEl.scrollTop = chatEl.scrollHeight;
}

function escapeHtml(str){
  return str.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

form.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const q = input.value.trim();
  if(!q) return;
  addMessage(q,'user');
  input.value='';

  const placeholder = addLoading();

  try{
    const res = await fetch('/query', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});
    if(!res.ok){
      const txt = await res.text(); throw new Error(txt || 'Server error');
    }
    const data = await res.json();
    removeLoading(placeholder);

    // Show only the user-facing answer. Do not display SQL, context, or agent flow.
    addMessage(data.answer || 'No answer', 'system');
  }catch(err){
    removeLoading(placeholder);
    addMessage('Error: '+err.message,'system');
  }
});

function addLoading(){
  const id = 'loading-'+Date.now();
  const el = document.createElement('div'); el.id = id; el.className='msg system';
  const b = document.createElement('div'); b.className='bubble'; b.innerText='Thinking...';
  el.appendChild(b); chatEl.appendChild(el); chatEl.scrollTop = chatEl.scrollHeight; return id;
}
function removeLoading(id){ const el = document.getElementById(id); if(el) el.remove(); }
