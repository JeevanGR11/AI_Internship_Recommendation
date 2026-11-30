/**
 * InternAI - AI Career Assistant Client JavaScript
 * Manages conversational state, thread history, context-grounded message dispatching,
 * dynamic markdown rendering, typing animations, and suggested question shortcuts.
 */

// Global State
let currentUser = null;
let studentContext = null;
let activeConversationId = null;
let allConversations = [];

// =============================================================================
// Document Initialization
// =============================================================================
document.addEventListener('DOMContentLoaded', async () => {
  // Mobile sidebar toggle
  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('show');
    });
  }

  // Input listeners
  setupInputListeners();

  // 1. Verify session
  const authSuccess = await verifyAuthSession();
  if (!authSuccess) return;

  // 2. Fetch student context
  await loadStudentContext();

  // 3. Load conversations
  await loadConversations();
});

// =============================================================================
// 1. Session & Student Context
// =============================================================================
async function verifyAuthSession() {
  try {
    const res = await fetch('/api/auth/me', { credentials: 'include' });
    if (!res.ok) {
      window.location.href = 'login.html';
      return false;
    }
    const data = await res.json();
    if (!data.authenticated || !data.user) {
      window.location.href = 'login.html';
      return false;
    }
    currentUser = data.user;
    updateSidebarUser(currentUser);
    return true;
  } catch (err) {
    console.error('Session error:', err);
    window.location.href = 'login.html';
    return false;
  }
}

function updateSidebarUser(user) {
  const nameEl = document.getElementById('sidebarUserName');
  const roleEl = document.getElementById('sidebarUserRole');
  const avatarEl = document.getElementById('sidebarAvatar');

  if (nameEl) nameEl.textContent = user.full_name || 'Student';
  if (roleEl) roleEl.textContent = user.department || 'Computer Science';
  if (avatarEl) {
    const initials = (user.full_name || 'AI')
      .split(' ')
      .map(w => w[0])
      .join('')
      .substring(0, 2)
      .toUpperCase();
    avatarEl.textContent = initials || 'AJ';
  }
}

async function loadStudentContext() {
  const badge = document.getElementById('activeStudentContextBadge');
  try {
    const res = await fetch('/api/analytics/student/overview', { credentials: 'include' });
    if (!res.ok) return;
    const data = await res.json();
    if (data.success && data.overview) {
      studentContext = data.overview;
      if (badge) {
        badge.innerHTML = `
          <i class="bi bi-shield-check text-success me-1"></i>
          Context Grounded &bull; <strong>${studentContext.total_skills_identified || 0} Verified Skills</strong> &bull; ${studentContext.total_recommendations || 0} Matches
        `;
      }
    }
  } catch (err) {
    console.error('Context loading error:', err);
  }
}

async function handleLogout() {
  try {
    await fetch('/api/auth/logout', { method: 'POST', credentials: 'include' });
  } catch (err) {
    console.error('Logout error:', err);
  } finally {
    window.location.href = 'login.html';
  }
}

// =============================================================================
// 2. Conversation Threads Management
// =============================================================================
async function loadConversations() {
  const listEl = document.getElementById('threadsList');
  if (!listEl) return;

  try {
    const res = await fetch('/api/chat/conversations', { credentials: 'include' });
    const data = await res.json();

    if (!data.success || !data.conversations) {
      listEl.innerHTML = `<div class="p-3 text-center text-muted small">No conversations yet.</div>`;
      renderWelcomeScreen();
      return;
    }

    allConversations = data.conversations;
    renderThreadsList(allConversations);

    if (allConversations.length > 0 && !activeConversationId) {
      // Automatically load latest conversation
      loadConversation(allConversations[0].id);
    } else if (allConversations.length === 0) {
      renderWelcomeScreen();
    }
  } catch (err) {
    console.error('Error loading conversations:', err);
    listEl.innerHTML = `<div class="p-3 text-center text-danger small">Failed to load conversations.</div>`;
  }
}

function renderThreadsList(conversations) {
  const listEl = document.getElementById('threadsList');
  if (!listEl) return;

  if (conversations.length === 0) {
    listEl.innerHTML = `<div class="p-3 text-center text-muted small">No conversations found.</div>`;
    return;
  }

  listEl.innerHTML = conversations.map(c => {
    const isActive = c.id === activeConversationId;
    const dateStr = c.last_message_at ? new Date(c.last_message_at).toLocaleDateString() : '';
    return `
      <div class="thread-item ${isActive ? 'active' : ''}" onclick="loadConversation(${c.id})">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <span class="fw-bold text-dark text-truncate small" style="max-width: 190px;">${escapeHtml(c.title)}</span>
          <span class="text-muted" style="font-size: 0.7rem;">${dateStr}</span>
        </div>
        <div class="text-muted text-truncate" style="font-size: 0.75rem;">
          ${escapeHtml(c.last_message || 'Consultation session')}
        </div>
      </div>
    `;
  }).join('');
}

async function loadConversation(conversationId) {
  activeConversationId = conversationId;
  renderThreadsList(allConversations);

  const container = document.getElementById('chatMessagesContainer');
  const titleEl = document.getElementById('activeConvTitle');
  const btnDelete = document.getElementById('btnDeleteConv');

  if (btnDelete) btnDelete.classList.remove('d-none');
  if (container) {
    container.innerHTML = `
      <div class="text-center py-5 text-muted">
        <div class="spinner-border spinner-border-sm text-primary me-2"></div>
        Loading consultation history...
      </div>
    `;
  }

  try {
    const res = await fetch(`/api/chat/conversations/${conversationId}`, { credentials: 'include' });
    const data = await res.json();
    if (!data.success || !data.conversation) {
      if (container) container.innerHTML = `<div class="alert alert-danger">Failed to load conversation.</div>`;
      return;
    }

    const conv = data.conversation;
    if (titleEl) titleEl.textContent = conv.title || 'Career Consultation';

    const messages = conv.messages || [];
    if (messages.length === 0) {
      renderWelcomeScreen();
      return;
    }

    if (container) {
      container.innerHTML = '';
      messages.forEach(m => appendMessageBubble(m.role, m.content, m.created_at, m.metadata));
      scrollToBottom();
    }
  } catch (err) {
    console.error('Error fetching conversation:', err);
  }
}

function startNewConversation() {
  activeConversationId = null;
  const titleEl = document.getElementById('activeConvTitle');
  const btnDelete = document.getElementById('btnDeleteConv');
  if (titleEl) titleEl.textContent = 'New Career Consultation';
  if (btnDelete) btnDelete.classList.add('d-none');
  renderThreadsList(allConversations);
  renderWelcomeScreen();
  document.getElementById('chatInput')?.focus();
}

async function deleteActiveConversation() {
  if (!activeConversationId) return;
  if (!confirm('Are you sure you want to delete this consultation history? This action cannot be undone.')) {
    return;
  }

  try {
    const res = await fetch(`/api/chat/conversations/${activeConversationId}`, {
      method: 'DELETE',
      credentials: 'include'
    });
    const data = await res.json();
    if (data.success) {
      activeConversationId = null;
      await loadConversations();
    } else {
      alert(`Error deleting conversation: ${data.error}`);
    }
  } catch (err) {
    console.error('Delete error:', err);
  }
}

// =============================================================================
// 3. Welcome Screen & Message Bubbles
// =============================================================================
function renderWelcomeScreen() {
  const container = document.getElementById('chatMessagesContainer');
  if (!container) return;

  const studentName = currentUser ? currentUser.full_name : 'Student';
  const skillsCount = studentContext ? (studentContext.total_skills_identified || 0) : 0;
  const recsCount = studentContext ? (studentContext.total_recommendations || 0) : 0;

  container.innerHTML = `
    <div class="p-4 bg-white rounded-3 border text-center my-auto mx-auto shadow-sm" style="max-width: 650px;">
      <div class="brand-icon mx-auto mb-3" style="width: 52px; height: 52px; font-size: 1.5rem; background: linear-gradient(135deg, #1d4ed8 0%, #3b82f6 100%);">
        <i class="bi bi-robot"></i>
      </div>
      <h5 class="fw-bold text-dark mb-1">Welcome to InternAI Career Assistant!</h5>
      <p class="text-muted small mb-3">
        Hello <strong>${escapeHtml(studentName)}</strong>! I am connected to your academic profile, 
        <strong>${skillsCount} verified technical skills</strong>, and <strong>${recsCount} recommended internships</strong>.
        Ask me anything regarding your career trajectory, skill deficit gaps, or interview preparation.
      </p>

      <div class="text-start">
        <span class="text-muted fw-bold small text-uppercase" style="font-size: 0.7rem; letter-spacing: 0.05em;">Suggested Questions</span>
        <div class="d-flex flex-wrap gap-2 mt-2">
          <button class="suggestion-chip" onclick="sendSuggestedQuestion('Which internship suits my profile?')">
            🎯 Which internship suits my profile?
          </button>
          <button class="suggestion-chip" onclick="sendSuggestedQuestion('What skills am I missing?')">
            🔍 What skills am I missing?
          </button>
          <button class="suggestion-chip" onclick="sendSuggestedQuestion('How can I improve my resume?')">
            📄 How can I improve my resume?
          </button>
          <button class="suggestion-chip" onclick="sendSuggestedQuestion('Prepare me for an internship interview')">
            💼 Prepare me for an interview
          </button>
          <button class="suggestion-chip" onclick="sendSuggestedQuestion('What should I learn next?')">
            🗺️ What should I learn next?
          </button>
        </div>
      </div>
    </div>
  `;
}

function appendMessageBubble(role, content, timestamp, metadata = {}) {
  const container = document.getElementById('chatMessagesContainer');
  if (!container) return;

  const isUser = role === 'user';
  const timeStr = timestamp ? new Date(timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Just now';

  const avatar = isUser
    ? `<div class="msg-avatar user-av">${(currentUser?.full_name || 'U').substring(0, 2).toUpperCase()}</div>`
    : `<div class="msg-avatar ai-av"><i class="bi bi-cpu-fill"></i></div>`;

  const parsedContent = isUser ? escapeHtml(content) : parseMarkdown(content);

  const sourceBadge = !isUser && metadata.source
    ? `<span class="badge bg-light text-muted border me-1" style="font-size: 0.65rem;">${metadata.source === 'generative_llm' ? 'AI Model' : 'InternAI Expert Engine'}</span>`
    : '';

  const msgDiv = document.createElement('div');
  msgDiv.className = `chat-message ${isUser ? 'user-msg' : 'assistant-msg'}`;
  msgDiv.innerHTML = `
    ${avatar}
    <div>
      <div class="msg-bubble">
        ${parsedContent}
      </div>
      <div class="d-flex align-items-center gap-2 mt-1 px-1 ${isUser ? 'justify-content-end' : ''}">
        ${sourceBadge}
        <span class="text-muted" style="font-size: 0.7rem;">${timeStr}</span>
      </div>
    </div>
  `;

  container.appendChild(msgDiv);
  scrollToBottom();
}

function showTypingIndicator() {
  const container = document.getElementById('chatMessagesContainer');
  if (!container) return;

  const typingDiv = document.createElement('div');
  typingDiv.className = 'chat-message assistant-msg' ;
  typingDiv.id = 'typingIndicator';
  typingDiv.innerHTML = `
    <div class="msg-avatar ai-av"><i class="bi bi-cpu-fill"></i></div>
    <div class="msg-bubble py-2 px-3">
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
      <span class="typing-dot"></span>
    </div>
  `;
  container.appendChild(typingDiv);
  scrollToBottom();
}

function removeTypingIndicator() {
  const el = document.getElementById('typingIndicator');
  if (el) el.remove();
}

function scrollToBottom() {
  const container = document.getElementById('chatMessagesContainer');
  if (container) {
    container.scrollTop = container.scrollHeight;
  }
}

// =============================================================================
// 4. Message Dispatching
// =============================================================================
async function handleChatSubmit(event) {
  if (event) event.preventDefault();

  const input = document.getElementById('chatInput');
  if (!input) return;

  const text = input.value.trim();
  if (!text) return;

  // Clear input
  input.value = '';
  updateCharCounter();

  // If currently on welcome screen, clear container
  const welcome = document.querySelector('.chat-messages-container .text-center.my-auto');
  if (welcome) {
    document.getElementById('chatMessagesContainer').innerHTML = '';
  }

  // 1. Display User Message
  appendMessageBubble('user', text, new Date().toISOString());

  // 2. Show Typing Indicator
  showTypingIndicator();

  // 3. Dispatch to Backend API
  try {
    const res = await fetch('/api/chat/message', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message: text,
        conversation_id: activeConversationId
      }),
      credentials: 'include'
    });

    const data = await res.json();
    removeTypingIndicator();

    if (!data.success || !data.message) {
      appendMessageBubble('assistant', `⚠️ ${data.error || 'Unable to process message.'}`, new Date().toISOString());
      return;
    }

    // 4. Update Conversation state if new
    if (!activeConversationId && data.conversation_id) {
      activeConversationId = data.conversation_id;
      const titleEl = document.getElementById('activeConvTitle');
      const btnDelete = document.getElementById('btnDeleteConv');
      if (titleEl) titleEl.textContent = data.conversation_title || 'Career Consultation';
      if (btnDelete) btnDelete.classList.remove('d-none');
      await loadConversations();
    }

    // 5. Append Assistant Message
    appendMessageBubble('assistant', data.message.content, data.message.created_at, data.message.metadata);

    // 6. Update Quick Suggestions
    if (data.suggestions && data.suggestions.length > 0) {
      updateSuggestionsBar(data.suggestions);
    }
  } catch (err) {
    console.error('Chat error:', err);
    removeTypingIndicator();
    appendMessageBubble('assistant', '⚠️ Connection error with the Career Assistant backend. Please try again.', new Date().toISOString());
  }
}

function sendSuggestedQuestion(question) {
  const input = document.getElementById('chatInput');
  if (input) {
    input.value = question;
    handleChatSubmit(null);
  }
}

function updateSuggestionsBar(suggestions) {
  const bar = document.getElementById('quickSuggestionsBar');
  if (!bar) return;
  bar.innerHTML = suggestions.map(s => `
    <button class="suggestion-chip" onclick="sendSuggestedQuestion('${escapeQuotes(s)}')">
      ${escapeHtml(s)}
    </button>
  `).join('');
}

// =============================================================================
// 5. Input Listeners & Helpers
// =============================================================================
function setupInputListeners() {
  const input = document.getElementById('chatInput');
  if (input) {
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleChatSubmit(null);
      }
    });

    input.addEventListener('input', updateCharCounter);
  }

  const threadSearch = document.getElementById('threadSearchInput');
  if (threadSearch) {
    threadSearch.addEventListener('input', (e) => {
      const q = e.target.value.toLowerCase().trim();
      const filtered = allConversations.filter(c => (c.title || '').toLowerCase().includes(q));
      renderThreadsList(filtered);
    });
  }
}

function updateCharCounter() {
  const input = document.getElementById('chatInput');
  const counter = document.getElementById('charCounter');
  if (input && counter) {
    const len = input.value.length;
    counter.textContent = `${len.toLocaleString()} / 3,000`;
    counter.style.color = len > 2800 ? '#ef4444' : '#64748b';
  }
}

// =============================================================================
// 6. Safe Markdown & HTML Utilities
// =============================================================================
function parseMarkdown(md) {
  if (!md) return '';
  let html = md;

  // Code blocks
  html = html.replace(/```([\s\S]*?)```/g, (match, p1) => `<pre><code>${escapeHtml(p1.trim())}</code></pre>`);

  // Inline code
  html = html.replace(/`([^`]+)`/g, (match, p1) => `<code>${escapeHtml(p1)}</code>`);

  // Headings
  html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');
  html = html.replace(/^#### (.*$)/gim, '<h4>$1</h4>');
  html = html.replace(/^## (.*$)/gim, '<h3>$1</h3>');

  // Bold
  html = html.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');

  // Italics
  html = html.replace(/\*(.*?)\*/g, '<em>$1</em>');

  // Bullet Lists
  html = html.replace(/^\s*-\s+(.*$)/gim, '<li>$1</li>');
  html = html.replace(/(<li>.*<\/li>)/gim, '<ul>$1</ul>');
  html = html.replace(/<\/ul>\s*<ul>/gim, '');

  // Line breaks to paragraphs
  html = html.replace(/\n\n/g, '<br/><br/>');

  return html;
}

function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function escapeQuotes(str) {
  if (!str) return '';
  return String(str).replace(/'/g, "\\'").replace(/"/g, '&quot;');
}
