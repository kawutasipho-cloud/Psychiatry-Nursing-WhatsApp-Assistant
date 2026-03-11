/* ===========================================
   AI Chat Client - ChatGPT-Style Interface
   =========================================== */

// State
let currentSessionId = null;
let isLoading = false;
let sessions = [];

// DOM Elements
const chatMessages = document.getElementById('chatMessages');
const messageInput = document.getElementById('messageInput');
const sendBtn = document.getElementById('sendBtn');
const welcomeScreen = document.getElementById('welcomeScreen');
const typingIndicator = document.getElementById('typingIndicator');
const sessionsList = document.getElementById('sessionsList');
const chatTitle = document.getElementById('chatTitle');
const modelName = document.getElementById('modelName');
const sidebar = document.getElementById('sidebar');
const sidebarOpen = document.getElementById('sidebarOpen');
const sidebarClose = document.getElementById('sidebarClose');
const newChatBtn = document.getElementById('newChatBtn');
const errorToast = document.getElementById('errorToast');
const errorMessage = document.getElementById('errorMessage');

// ===========================================
// Initialization
// ===========================================

document.addEventListener('DOMContentLoaded', () => {
    initializeChat();
    setupEventListeners();
});

function initializeChat() {
    loadSessions();
    messageInput.focus();
}

function setupEventListeners() {
    // Send message
    sendBtn.addEventListener('click', sendMessage);
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });

    // Auto-resize textarea
    messageInput.addEventListener('input', () => {
        messageInput.style.height = 'auto';
        messageInput.style.height = Math.min(messageInput.scrollHeight, 200) + 'px';
        sendBtn.disabled = !messageInput.value.trim();
    });

    // Sidebar toggle
    sidebarClose.addEventListener('click', () => sidebar.classList.add('hidden'));
    sidebarOpen.addEventListener('click', () => sidebar.classList.remove('hidden'));

    // New chat
    newChatBtn.addEventListener('click', startNewChat);
}

// ===========================================
// Chat Operations
// ===========================================

async function sendMessage() {
    const message = messageInput.value.trim();
    if (!message || isLoading) return;

    // Hide welcome screen
    if (welcomeScreen) {
        welcomeScreen.classList.add('hidden');
    }

    // Clear input
    messageInput.value = '';
    messageInput.style.height = 'auto';
    sendBtn.disabled = true;

    // Add user message to UI
    appendMessage('user', message);

    // Show typing indicator
    isLoading = true;
    typingIndicator.style.display = 'block';
    scrollToBottom();

    try {
        const response = await fetch('/chat/send', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                message: message,
                session_id: currentSessionId,
            }),
        });

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
        }

        const data = await response.json();

        // Update session ID
        if (data.session_id && data.session_id !== currentSessionId) {
            currentSessionId = data.session_id;
            loadSessions();
        }

        // Update model badge
        if (data.model_used && data.model_used !== 'error') {
            modelName.textContent = data.model_used;
        }

        // Add assistant message
        const meta = [];
        if (data.model_used && data.model_used !== 'error') {
            meta.push(data.model_used);
        }
        if (data.response_time_ms > 0) {
            meta.push(`${(data.response_time_ms / 1000).toFixed(1)}s`);
        }

        appendMessage('assistant', data.response, meta.join(' · '));

    } catch (error) {
        console.error('Send message error:', error);
        appendMessage('assistant', 'Sorry, I encountered an error. Please try again.', 'error');
        showError('Failed to send message. Please check if the backend is running.');
    } finally {
        isLoading = false;
        typingIndicator.style.display = 'none';
        scrollToBottom();
        messageInput.focus();
    }
}

function appendMessage(role, content, meta = '') {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${role}`;

    const avatarHtml = role === 'user'
        ? '<div class="message-avatar user-avatar">U</div>'
        : `<div class="message-avatar assistant-avatar">
             <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
               <path d="M12 2a10 10 0 0 1 10 10c0 5.523-4.477 10-10 10a10 10 0 0 1-10-10A10 10 0 0 1 12 2z"></path>
             </svg>
           </div>`;

    // Render markdown for assistant messages
    let renderedContent;
    if (role === 'assistant') {
        try {
            renderedContent = marked.parse(content);
        } catch (e) {
            renderedContent = escapeHtml(content);
        }
    } else {
        renderedContent = `<p>${escapeHtml(content)}</p>`;
    }

    let metaHtml = '';
    if (meta) {
        metaHtml = `<div class="message-meta">${escapeHtml(meta)}</div>`;
    }

    messageDiv.innerHTML = `
        ${avatarHtml}
        <div class="message-content">
            ${renderedContent}
            ${metaHtml}
        </div>
    `;

    // Insert before typing indicator
    chatMessages.insertBefore(messageDiv, typingIndicator);

    // Highlight code blocks
    messageDiv.querySelectorAll('pre code').forEach((block) => {
        try {
            hljs.highlightElement(block);
        } catch (e) { /* ignore */ }
    });

    scrollToBottom();
}

// ===========================================
// Session Management
// ===========================================

async function loadSessions() {
    try {
        const response = await fetch('/chat/sessions');
        if (!response.ok) throw new Error('Failed to load sessions');

        const data = await response.json();
        sessions = data.sessions || [];
        renderSessions();
    } catch (error) {
        console.error('Load sessions error:', error);
        sessionsList.innerHTML = '<div class="sessions-loading">No conversations yet</div>';
    }
}

function renderSessions() {
    if (sessions.length === 0) {
        sessionsList.innerHTML = '<div class="sessions-loading">No conversations yet</div>';
        return;
    }

    sessionsList.innerHTML = sessions.map(session => `
        <div class="session-item ${session.id === currentSessionId ? 'active' : ''}"
             onclick="switchSession('${session.id}')"
             title="${escapeHtml(session.title)}">
            <span class="session-icon">
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                </svg>
            </span>
            <span class="session-title">${escapeHtml(session.title)}</span>
            <button class="session-delete" onclick="event.stopPropagation(); deleteSessionUI('${session.id}')" title="Delete">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                    <polyline points="3 6 5 6 21 6"></polyline>
                    <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path>
                </svg>
            </button>
        </div>
    `).join('');
}

async function switchSession(sessionId) {
    if (sessionId === currentSessionId) return;

    currentSessionId = sessionId;
    renderSessions();

    // Clear messages
    clearMessages();

    // Load messages for this session
    try {
        const response = await fetch(`/chat/sessions/${sessionId}/messages`);
        if (!response.ok) throw new Error('Failed to load messages');

        const data = await response.json();
        const messages = data.messages || [];

        if (messages.length === 0) {
            welcomeScreen.classList.remove('hidden');
        } else {
            welcomeScreen.classList.add('hidden');
            messages.forEach(msg => {
                appendMessage(msg.role, msg.content, msg.model_used || '');
            });
        }

        // Update title
        const session = sessions.find(s => s.id === sessionId);
        if (session) {
            chatTitle.textContent = session.title;
        }
    } catch (error) {
        console.error('Switch session error:', error);
        showError('Failed to load conversation.');
    }

    // On mobile, close sidebar after selection
    if (window.innerWidth <= 768) {
        sidebar.classList.add('hidden');
    }
}

function startNewChat() {
    currentSessionId = null;
    clearMessages();
    welcomeScreen.classList.remove('hidden');
    chatTitle.textContent = 'AI Chat';
    renderSessions();
    messageInput.focus();

    // On mobile, close sidebar
    if (window.innerWidth <= 768) {
        sidebar.classList.add('hidden');
    }
}

async function deleteSessionUI(sessionId) {
    if (!confirm('Delete this conversation?')) return;

    try {
        const response = await fetch(`/chat/sessions/${sessionId}`, {
            method: 'DELETE',
        });

        if (response.ok) {
            if (sessionId === currentSessionId) {
                startNewChat();
            }
            await loadSessions();
        }
    } catch (error) {
        console.error('Delete session error:', error);
        showError('Failed to delete conversation.');
    }
}

// ===========================================
// Utility Functions
// ===========================================

function clearMessages() {
    // Remove all messages but keep typing indicator and welcome
    const messages = chatMessages.querySelectorAll('.message:not(.typing-indicator .message)');
    messages.forEach(msg => {
        if (!msg.closest('.typing-indicator')) {
            msg.remove();
        }
    });
}

function scrollToBottom() {
    requestAnimationFrame(() => {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

function useSuggestion(text) {
    messageInput.value = text;
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 200) + 'px';
    sendBtn.disabled = false;
    messageInput.focus();
}

function showError(msg) {
    errorMessage.textContent = msg;
    errorToast.style.display = 'flex';
    setTimeout(hideError, 5000);
}

function hideError() {
    errorToast.style.display = 'none';
}

// Configure marked for markdown rendering
if (typeof marked !== 'undefined') {
    marked.setOptions({
        breaks: true,
        gfm: true,
        highlight: function(code, lang) {
            if (typeof hljs !== 'undefined' && lang && hljs.getLanguage(lang)) {
                try {
                    return hljs.highlight(code, { language: lang }).value;
                } catch (e) { /* ignore */ }
            }
            return code;
        }
    });
}
