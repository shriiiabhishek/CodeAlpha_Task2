(() => {
  const root = document.querySelector('.message-layout');
  if (!root) return;
  const list = document.querySelector('#message-list');
  const form = document.querySelector('#message-form');
  const error = document.querySelector('#message-error');
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || form.querySelector('[name=csrfmiddlewaretoken]').value;
  const rendered = new Set([...list.querySelectorAll('[data-message-id]')].map(x => x.dataset.messageId));
  list.querySelectorAll('.message-bubble a[href]').forEach(link => { if (/\.(webm|wav|mp3|ogg)(\?|$)/i.test(link.href)) { const audio=document.createElement('audio'); audio.controls=true; audio.src=link.href; link.replaceWith(audio); } });
  function addMessage(m) {
    if (rendered.has(String(m.id))) { if (m.read) { const old=list.querySelector(`[data-message-id="${m.id}"]`); if(old&&!old.querySelector('.read-receipt')) {const receipt=document.createElement('small');receipt.className='read-receipt';receipt.textContent='Read';old.append(receipt);} } return; }
    rendered.add(String(m.id));
    const item = document.createElement('article'); item.className = 'message-bubble' + (m.sender === document.body.dataset.username ? ' message-own' : ''); item.dataset.messageId = m.id;
    const sender = document.createElement('small'); sender.textContent = `${m.sender} · ${new Date(m.sent_at).toLocaleString()}`; item.append(sender);
    if (m.body) { const p = document.createElement('p'); p.textContent = m.body; item.append(p); }
    if (m.attachment) { const a = document.createElement('a'); a.href = m.attachment; a.textContent = 'Open attachment'; item.append(a); }
    list.append(item); list.scrollTop = list.scrollHeight;
  }
  async function poll(typing=false) {
    try {
      const response = await fetch(`${root.dataset.pollUrl}?${typing ? 'typing=1&' : ''}t=${Date.now()}`, {headers:{Accept:'application/json'}});
      if (!response.ok) throw new Error('This conversation is unavailable. You may no longer be connected.');
      const data = await response.json();
      data.messages.forEach(addMessage);
      document.querySelector('#typing-indicator').textContent = data.typing ? 'Typing…' : '';
      document.querySelector('#presence-label').textContent = data.other_online ? 'Online' : 'Offline';
      error.textContent = '';
    } catch (e) {
      error.textContent = e.message || 'Unable to refresh this conversation.';
    }
  }
  form.addEventListener('submit', async event => { event.preventDefault(); error.textContent=''; try { const response=await fetch(root.dataset.sendUrl,{method:'POST',headers:{'X-CSRFToken':csrf,'X-Requested-With':'XMLHttpRequest'},body:new FormData(form)}); const data=await response.json(); if (!response.ok) throw new Error(data.error || 'Message failed.'); addMessage(data); form.reset(); } catch(e) { error.textContent=e.message; } });
  list.addEventListener('submit', async event=>{const f=event.target.closest('[data-delete-message]');if(!f)return;event.preventDefault();const r=await fetch(f.action,{method:'POST',headers:{'X-CSRFToken':csrf,'X-Requested-With':'XMLHttpRequest'}});if(r.ok)f.closest('[data-message-id]').remove();});
  let typingUntil = 0;
  form.querySelector('textarea').addEventListener('input',()=>{typingUntil=Date.now()+6000; poll(true);});
  setInterval(()=>poll(Date.now()<typingUntil), 2500); poll(false);
  const record = document.querySelector('#record-voice');
  if (navigator.mediaDevices?.getUserMedia && window.MediaRecorder) {
    let recorder=null, stream=null, chunks=[];
    record.addEventListener('click', async()=>{
      if (recorder?.state==='recording') { recorder.stop(); record.textContent='Record voice'; return; }
      try { stream=await navigator.mediaDevices.getUserMedia({audio:true}); recorder=new MediaRecorder(stream); chunks=[]; recorder.ondataavailable=e=>chunks.push(e.data); recorder.onstop=()=>{const audio=new Blob(chunks,{type:recorder.mimeType||'audio/webm'});const file=new File([audio],'voice-note.webm',{type:'audio/webm'});const transfer=new DataTransfer();transfer.items.add(file);form.querySelector('[name=attachment]').files=transfer.files;stream.getTracks().forEach(t=>t.stop());};recorder.start();record.textContent='Stop recording'; }
      catch(_){error.textContent='Microphone access is unavailable.';}
    });
  } else record.disabled=true;
})();
