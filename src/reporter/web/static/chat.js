/**
 * OCI ヘルスチェック チャット UI
 */

const API_BASE = '/api';
let currentConversationId = null;
let ws = null;
let streamingElement = null;

// --- DOM 要素 ---
const messagesDiv = document.getElementById('messages');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const newChatBtn = document.getElementById('new-chat-btn');
const conversationList = document.getElementById('conversation-list');

// --- 初期化 ---
document.addEventListener('DOMContentLoaded', async () => {
    await loadConversations();
    sendBtn.addEventListener('click', sendMessage);
    newChatBtn.addEventListener('click', createNewConversation);
    messageInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    });
    messageInput.addEventListener('input', autoResizeTextarea);
});

// --- 会話管理 ---
async function loadConversations() {
    try {
        const res = await fetch(`${API_BASE}/conversations`);
        const data = await res.json();
        renderConversationList(data.conversations);
        if (data.conversations.length > 0) {
            await selectConversation(data.conversations[0].id);
        }
    } catch (e) {
        console.error('会話一覧の取得に失敗:', e);
    }
}

function renderConversationList(conversations) {
    conversationList.innerHTML = '';
    conversations.forEach(conv => {
        const li = document.createElement('li');
        li.textContent = conv.title;
        li.dataset.id = conv.id;
        if (conv.id === currentConversationId) li.classList.add('active');
        li.addEventListener('click', () => selectConversation(conv.id));
        conversationList.appendChild(li);
    });
}

async function selectConversation(conversationId) {
    currentConversationId = conversationId;
    document.querySelectorAll('#conversation-list li').forEach(li => {
        li.classList.toggle('active', li.dataset.id === conversationId);
    });
    await loadMessages(conversationId);
    connectWebSocket(conversationId);
}

async function createNewConversation() {
    try {
        const res = await fetch(`${API_BASE}/conversations`, { method: 'POST' });
        const conv = await res.json();
        await loadConversations();
        await selectConversation(conv.id);
    } catch (e) {
        console.error('会話の作成に失敗:', e);
    }
}

// --- メッセージ管理 ---
async function loadMessages(conversationId) {
    messagesDiv.innerHTML = '';
    try {
        const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages`);
        const data = await res.json();
        data.messages.forEach(msg => appendMessage(msg.role, msg.content, msg.message_type));
        scrollToBottom();
    } catch (e) {
        console.error('メッセージの取得に失敗:', e);
    }
}

function appendMessage(role, content, messageType = 'text') {
    const div = document.createElement('div');
    div.classList.add('message', role);
    if (messageType === 'report') div.classList.add('report');
    if (messageType === 'error') div.classList.add('error');
    if (messageType === 'progress') div.classList.add('progress');

    if (role === 'assistant' && (messageType === 'text' || messageType === 'report')) {
        div.innerHTML = marked.parse(content);
    } else {
        div.textContent = content;
    }

    messagesDiv.appendChild(div);
    scrollToBottom();
    return div;
}

function scrollToBottom() {
    messagesDiv.scrollTop = messagesDiv.scrollHeight;
}

function autoResizeTextarea() {
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
}

// --- WebSocket ---
function connectWebSocket(conversationId) {
    if (ws) {
        ws.close();
        ws = null;
    }

    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:';
    const url = `${protocol}//${location.host}/ws/${conversationId}`;
    ws = new WebSocket(url);

    ws.onopen = () => console.log('WebSocket 接続完了');
    let reconnectAttempts = 0;
    const maxReconnectAttempts = 5;

    ws.onclose = (event) => {
        console.log('WebSocket 切断:', event.code);
        if (currentConversationId === conversationId && reconnectAttempts < maxReconnectAttempts) {
            reconnectAttempts++;
            const delay = Math.min(1000 * Math.pow(2, reconnectAttempts - 1), 30000);
            console.log(`再接続を試行中... (${reconnectAttempts}/${maxReconnectAttempts}, ${delay}ms後)`);
            setTimeout(() => connectWebSocket(conversationId), delay);
        } else if (reconnectAttempts >= maxReconnectAttempts) {
            appendMessage('assistant', '接続が切断されました。ページを再読み込みしてください。', 'error');
        }
    };
    ws.onerror = (e) => console.error('WebSocket エラー:', e);
    ws.onmessage = (event) => handleWebSocketMessage(JSON.parse(event.data));
}

function handleWebSocketMessage(data) {
    switch (data.type) {
        case 'progress':
            removeProgressMessages();
            appendMessage('assistant', data.content, 'progress');
            break;

        case 'stream_chunk':
            if (data.done) {
                streamingElement = null;
                sendBtn.disabled = false;
            } else {
                if (!streamingElement) {
                    removeProgressMessages();
                    streamingElement = appendMessage('assistant', '', 'text');
                }
                streamingElement.innerHTML = marked.parse(
                    streamingElement.textContent + data.content
                );
                // テキストコンテンツも更新（次のチャンクの連結用）
                streamingElement._rawText = (streamingElement._rawText || '') + data.content;
                streamingElement.innerHTML = marked.parse(streamingElement._rawText);
                scrollToBottom();
            }
            break;

        case 'assistant_message':
            removeProgressMessages();
            streamingElement = null;
            appendMessage('assistant', data.content, data.message_type);
            sendBtn.disabled = false;
            break;

        case 'error':
            removeProgressMessages();
            streamingElement = null;
            appendMessage('assistant', data.content, 'error');
            sendBtn.disabled = false;
            break;
    }
}

function removeProgressMessages() {
    document.querySelectorAll('.message.progress').forEach(el => el.remove());
}

// --- メッセージ送信 ---
function sendMessage() {
    const content = messageInput.value.trim();
    if (!content || !ws || ws.readyState !== WebSocket.OPEN) return;

    appendMessage('user', content, 'text');
    ws.send(JSON.stringify({ type: 'user_message', content }));

    messageInput.value = '';
    messageInput.style.height = 'auto';
    sendBtn.disabled = true;
}
