/**
 * OCI ヘルスチェック チャット UI (Alpine.js + REST API)
 */

document.addEventListener('alpine:init', () => {

  Alpine.store('app', {
    loading: false,
    backendHealthy: true,
    queryText: '',
    conversationId: null,
    messages: [],

    renderMarkdown(text) {
      if (!text) return '';
      let html = (typeof marked !== 'undefined') ? marked.parse(text) : text.replace(/\n/g, '<br>');
      if (typeof DOMPurify !== 'undefined') {
        html = DOMPurify.sanitize(html);
      }
      return html;
    },

    async submitQuery() {
      const text = this.queryText.trim();
      if (!text || this.loading) return;

      // ユーザーメッセージを即座に表示
      this.messages.push({
        id: 'user-' + Date.now(),
        role: 'user',
        content: text,
        message_type: 'text',
        created_at: new Date().toISOString(),
      });
      this.queryText = '';
      this.loading = true;
      this._scrollToBottom();

      try {
        const resp = await fetch('/api/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: text,
            conversation_id: this.conversationId,
          }),
        });

        const contentType = resp.headers.get('content-type') || '';
        if (!contentType.includes('application/json')) {
          throw new Error('サーバーから不正な応答が返されました。しばらく待ってから再度お試しください。');
        }

        const data = await resp.json();

        // 会話IDを記録
        if (data.conversation_id) {
          this.conversationId = data.conversation_id;
        }

        if (data.type === 'error') {
          this.messages.push({
            id: 'error-' + Date.now(),
            role: 'assistant',
            content: data.content,
            message_type: 'error',
            created_at: new Date().toISOString(),
          });
        } else {
          this.messages.push({
            id: 'assistant-' + Date.now(),
            role: 'assistant',
            content: data.content,
            message_type: data.type || 'text',
            created_at: new Date().toISOString(),
          });
        }
      } catch (e) {
        this.messages.push({
          id: 'error-' + Date.now(),
          role: 'assistant',
          content: 'ネットワークエラーが発生しました: ' + e.message,
          message_type: 'error',
          created_at: new Date().toISOString(),
        });
      } finally {
        this.loading = false;
        this._scrollToBottom();
      }
    },

    async checkHealth() {
      try {
        const resp = await fetch('/api/health');
        this.backendHealthy = resp.ok;
      } catch {
        this.backendHealthy = false;
      }
    },

    _scrollToBottom() {
      setTimeout(() => {
        const el = document.getElementById('messages');
        if (el) el.scrollTop = el.scrollHeight;
      }, 50);
    },
  });

  // ヘルスチェック
  Alpine.store('app').checkHealth();
  setInterval(() => Alpine.store('app').checkHealth(), 30000);

});
