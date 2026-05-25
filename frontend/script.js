// API base URL - use relative path to work from any host
const API_URL = '/api';

// Global state
let currentSessionId = null;

// DOM elements
let chatMessages, chatInput, sendButton, totalCourses, courseTitles;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Get DOM elements after page loads
    chatMessages = document.getElementById('chatMessages');
    chatInput = document.getElementById('chatInput');
    sendButton = document.getElementById('sendButton');
    totalCourses = document.getElementById('totalCourses');
    courseTitles = document.getElementById('courseTitles');
    
    setupEventListeners();
    createNewSession();
    loadCourseStats();
});

// Event Listeners
function setupEventListeners() {
    // Chat functionality
    sendButton.addEventListener('click', sendMessage);
    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') sendMessage();
    });
    
    
    // Suggested questions
    document.querySelectorAll('.suggested-item').forEach(button => {
        button.addEventListener('click', (e) => {
            const question = e.target.getAttribute('data-question');
            chatInput.value = question;
            sendMessage();
        });
    });
}


// Chat Functions
async function sendMessage() {
    const query = chatInput.value.trim();
    if (!query) return;

    // Disable input
    chatInput.value = '';
    chatInput.disabled = true;
    sendButton.disabled = true;

    // Add user message
    addMessage(query, 'user');

    // Add loading message - create a unique container for it
    const loadingMessage = createLoadingMessage();
    chatMessages.appendChild(loadingMessage);
    chatMessages.scrollTop = chatMessages.scrollHeight;

    try {
        const response = await fetch(`${API_URL}/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                query: query,
                session_id: currentSessionId
            })
        });

        if (!response.ok) throw new Error('Query failed');

        const data = await response.json();
        
        // Update session ID if new
        if (!currentSessionId) {
            currentSessionId = data.session_id;
        }

        // Replace loading message with response
        loadingMessage.remove();
        addMessage(data.answer, 'assistant', data.sources);

    } catch (error) {
        // Replace loading message with error
        loadingMessage.remove();
        addMessage(`Error: ${error.message}`, 'assistant');
    } finally {
        chatInput.disabled = false;
        sendButton.disabled = false;
        chatInput.focus();
    }
}

function createLoadingMessage() {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message assistant';
    messageDiv.innerHTML = `
        <div class="message-content">
            <div class="loading">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    return messageDiv;
}

function addMessage(content, type, sources = null, isWelcome = false) {
    const messageId = Date.now();
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${type}${isWelcome ? ' welcome-message' : ''}`;
    messageDiv.id = `message-${messageId}`;
    
    // Convert markdown to HTML for assistant messages
    const displayContent = type === 'assistant' ? marked.parse(content) : escapeHtml(content);
    
    let html = `<div class="message-content">${displayContent}</div>`;
    
    if (sources && sources.length > 0) {
        html += `
            <details class="sources-collapsible">
                <summary class="sources-header">Sources</summary>
                <div class="sources-content">${sources.join(', ')}</div>
            </details>
        `;
    }
    
    messageDiv.innerHTML = html;
    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    
    return messageId;
}

// Helper function to escape HTML for user messages
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Removed removeMessage function - no longer needed since we handle loading differently

async function createNewSession() {
    currentSessionId = null;
    chatMessages.innerHTML = '';
    addMessage('Welcome to the Course Materials Assistant! I can help you with questions about courses, lessons and specific content. What would you like to know?', 'assistant', null, true);
}

// Load course statistics
async function loadCourseStats() {
    try {
        console.log('Loading course stats...');
        const response = await fetch(`${API_URL}/courses`);
        if (!response.ok) throw new Error('Failed to load course stats');
        
        const data = await response.json();
        console.log('Course data received:', data);
        
        // Update stats in UI
        if (totalCourses) {
            totalCourses.textContent = data.total_courses;
        }
        
        // Update course titles
        if (courseTitles) {
            if (data.course_titles && data.course_titles.length > 0) {
                courseTitles.innerHTML = data.course_titles
                    .map(title => `<div class="course-title-item">${title}</div>`)
                    .join('');
            } else {
                courseTitles.innerHTML = '<span class="no-courses">No courses available</span>';
            }
        }
        
    } catch (error) {
        console.error('Error loading course stats:', error);
        // Set default values on error
        if (totalCourses) {
            totalCourses.textContent = '0';
        }
        if (courseTitles) {
            courseTitles.innerHTML = '<span class="error">Failed to load courses</span>';
        }
    }
}
// Floating chat button logic
(function () {
    const floatBtn = document.getElementById('chatFloatBtn');
    const popup = document.getElementById('chatPopup');
    const iconChat = document.getElementById('chatFloatIcon');
    const iconClose = document.getElementById('chatFloatClose');
    const popupInput = document.getElementById('popupInput');
    const popupSendBtn = document.getElementById('popupSendBtn');
    const popupMessages = document.getElementById('popupMessages');
    const minimizeBtn = document.getElementById('popupMinimizeBtn');
    const closeBtn = document.getElementById('popupCloseBtn');

    function openPopup() {
        popup.classList.add('open');
        popup.classList.remove('minimized');
        popup.setAttribute('aria-hidden', 'false');
        iconChat.style.display = 'none';
        iconClose.style.display = 'block';
        popupInput.focus();
    }

    function closePopup() {
        popup.classList.remove('open', 'minimized');
        popup.setAttribute('aria-hidden', 'true');
        iconChat.style.display = 'block';
        iconClose.style.display = 'none';
    }

    function minimizePopup(e) {
        e.stopPropagation();
        popup.classList.toggle('minimized');
    }

    function appendPopupMsg(text, role) {
        const msg = document.createElement('div');
        msg.className = `popup-msg ${role}`;
        msg.textContent = text;
        popupMessages.appendChild(msg);
        popupMessages.scrollTop = popupMessages.scrollHeight;
    }

    async function sendPopupMessage() {
        const text = popupInput.value.trim();
        if (!text) return;
        popupInput.value = '';
        appendPopupMsg(text, 'user');

        try {
            const res = await fetch(`${API_URL}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text, session_id: currentSessionId })
            });
            const data = await res.json();
            appendPopupMsg(data.response || 'Sin respuesta', 'assistant');
        } catch (e) {
            appendPopupMsg('Error al conectar con el servidor.', 'assistant');
        }
    }

    floatBtn.addEventListener('click', () => {
        if (popup.classList.contains('open')) {
            closePopup();
        } else {
            openPopup();
        }
    });

    minimizeBtn.addEventListener('click', minimizePopup);

    closeBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        closePopup();
    });

    // Click on header when minimized → restore
    document.querySelector('.popup-header').addEventListener('click', () => {
        if (popup.classList.contains('minimized')) {
            popup.classList.remove('minimized');
            popupInput.focus();
        }
    });

    popupSendBtn.addEventListener('click', sendPopupMessage);
    popupInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') sendPopupMessage();
    });
})();
