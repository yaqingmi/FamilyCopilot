import { useState } from 'react';
import { createConversation, sendMessage } from '@/api/services';
import { Banner, Card, PageTitle } from '@/components/ui';
import { useAuth } from '@/auth/AuthContext';

interface ChatLine {
  role: 'user' | 'assistant';
  text: string;
}

export function AssistantPage() {
  const { user } = useAuth();
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [lines, setLines] = useState<ChatLine[]>([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const ensureConversation = async (): Promise<string> => {
    if (conversationId) return conversationId;
    const conv = await createConversation('Study session');
    setConversationId(conv.conversation_id);
    return conv.conversation_id;
  };

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const message = input.trim();
    if (!message) return;
    setBusy(true);
    setError('');
    setLines((prev) => [...prev, { role: 'user', text: message }]);
    setInput('');
    try {
      const convId = await ensureConversation();
      const reply = await sendMessage(convId, message, { grade: user?.role === 'student' ? 'student' : undefined });
      setLines((prev) => [...prev, { role: 'assistant', text: reply.assistant_reply }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : '获取回复失败');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <PageTitle title="AI 助手" subtitle="随时提问，获取学习帮助和计划建议" />
      {error && <Banner kind="error" message={error} />}

      <Card>
        <div className="chat-window">
          {lines.length === 0 && (
            <div className="chat-hint">试试：“帮我安排今天的作业时间。”</div>
          )}
          {lines.map((line, idx) => (
            <div key={idx} className={`chat-bubble ${line.role}`}>
              {line.text}
            </div>
          ))}
          {busy && <div className="chat-bubble assistant typing">思考中…</div>}
        </div>

        <form onSubmit={handleSend} className="chat-input-row">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="输入你的问题…"
            disabled={busy}
          />
          <button className="btn btn-primary" type="submit" disabled={busy}>
            发送
          </button>
        </form>
      </Card>
    </div>
  );
}
