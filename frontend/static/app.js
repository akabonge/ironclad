/* Ironclad Home Services — Chat Widget */
(function () {
  const SESSION_ID = 'ironclad_' + Math.random().toString(36).slice(2, 10);
  let isOpen = false;
  let greeted = false;

  window.toggleChat = function () {
    const win = document.getElementById('chat-window');
    isOpen = !isOpen;
    win.classList.toggle('open', isOpen);
    if (isOpen && !greeted) {
      greeted = true;
      setTimeout(() => addBotMessage(
        "Hey, I'm Rex — Ironclad's AI dispatcher. What's going on at the house? " +
        "Describe the issue and I'll get a tech scheduled for you."
      ), 400);
    }
    if (isOpen) {
      document.getElementById('chat-input').focus();
    }
  };

  window.openChat = function () {
    if (!isOpen) window.toggleChat();
  };

  window.sendMessage = async function () {
    const input = document.getElementById('chat-input');
    const text = input.value.trim();
    if (!text) return;

    addUserMessage(text);
    input.value = '';
    input.style.height = 'auto';

    const typingId = addTyping();

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, session_id: SESSION_ID }),
      });
      const data = await res.json();
      removeTyping(typingId);
      addBotMessage(data.response);
    } catch {
      removeTyping(typingId);
      addBotMessage("Ran into a connection issue. Call us at (540) 412-7800 and we'll get you sorted right away.");
    }
  };

  function addUserMessage(text) {
    const msgs = document.getElementById('chat-messages');
    const el = document.createElement('div');
    el.className = 'msg user';
    el.textContent = text;
    msgs.appendChild(el);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function addBotMessage(text) {
    const msgs = document.getElementById('chat-messages');
    const el = document.createElement('div');
    el.className = 'msg bot';
    el.textContent = text;
    msgs.appendChild(el);
    msgs.scrollTop = msgs.scrollHeight;
  }

  function addTyping() {
    const msgs = document.getElementById('chat-messages');
    const id = 'typing_' + Date.now();
    const el = document.createElement('div');
    el.className = 'msg typing';
    el.id = id;
    el.innerHTML = '<div class="typing-dots"><span></span><span></span><span></span></div>';
    msgs.appendChild(el);
    msgs.scrollTop = msgs.scrollHeight;
    return id;
  }

  function removeTyping(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
  }

  // Auto-resize textarea
  document.getElementById('chat-input').addEventListener('input', function () {
    this.style.height = 'auto';
    this.style.height = Math.min(this.scrollHeight, 100) + 'px';
  });

  // Send on Enter (not Shift+Enter)
  document.getElementById('chat-input').addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      window.sendMessage();
    }
  });
})();
