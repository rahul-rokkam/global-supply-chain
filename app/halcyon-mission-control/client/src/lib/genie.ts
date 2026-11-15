// Thin client over the AppKit genie plugin's SSE endpoint (POST /api/genie/:alias/messages).
// A custom consumer (instead of GenieChat) so the panel can render a stepped trace, and so
// rehearsal recordings can replay offline if Genie is slow on stage.
import type { Intent } from './demo';

export interface GenieTable {
  columns: string[];
  rows: (string | null)[][];
}
export interface GenieQueryAttachment {
  attachmentId: string;
  title?: string;
  description?: string;
  sql?: string;
  table?: GenieTable;
}
export interface GenieResult {
  conversationId?: string;
  text: string;
  queries: GenieQueryAttachment[];
  suggested?: string[];
}
export interface GenieCallbacks {
  onStatus?: (s: string) => void;
  onQuery?: (q: GenieQueryAttachment) => void;
}

interface RawAttachment {
  attachmentId?: string;
  query?: { title?: string; description?: string; query?: string };
  text?: { content?: string };
  suggestedQuestions?: string[];
}

export async function askGenie(question: string, conversationId: string | undefined, cb: GenieCallbacks, signal?: AbortSignal): Promise<GenieResult> {
  const res = await fetch('/api/genie/default/messages', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
    body: JSON.stringify({ content: question, ...(conversationId ? { conversationId } : {}) }),
    signal,
  });
  if (!res.ok || !res.body) throw new Error(`Genie request failed (${res.status})`);
  const reader = res.body.getReader();
  const dec = new TextDecoder();
  let buf = '';
  const out: GenieResult = { text: '', queries: [] };
  const byId = new Map<string, GenieQueryAttachment>();

  const handle = (evt: Record<string, unknown>) => {
    switch (evt.type) {
      case 'message_start':
        out.conversationId = evt.conversationId as string;
        break;
      case 'status':
        cb.onStatus?.(evt.status as string);
        break;
      case 'message_result': {
        const msg = evt.message as { content?: string; attachments?: RawAttachment[]; conversationId?: string };
        out.conversationId = msg.conversationId ?? out.conversationId;
        for (const a of msg.attachments ?? []) {
          if (a.text?.content && !a.text.content.trim().endsWith('?')) out.text += (out.text ? '\n\n' : '') + a.text.content;
          if (a.suggestedQuestions) out.suggested = a.suggestedQuestions;
          if (a.query && a.attachmentId) {
            const q = byId.get(a.attachmentId) ?? { attachmentId: a.attachmentId };
            q.title = a.query.title;
            q.description = a.query.description;
            q.sql = a.query.query;
            byId.set(a.attachmentId, q);
          }
        }
        break;
      }
      case 'query_result': {
        const id = evt.attachmentId as string;
        const data = evt.data as { manifest?: { schema?: { columns?: { name: string }[] } }; result?: { data_array?: (string | null)[][] } };
        const q = byId.get(id) ?? { attachmentId: id };
        q.table = { columns: (data.manifest?.schema?.columns ?? []).map((c) => c.name), rows: data.result?.data_array ?? [] };
        byId.set(id, q);
        cb.onQuery?.(q);
        break;
      }
      case 'error':
        throw new Error(String(evt.error));
    }
  };

  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += dec.decode(value, { stream: true });
    let idx;
    while ((idx = buf.indexOf('\n\n')) >= 0) {
      const chunk = buf.slice(0, idx);
      buf = buf.slice(idx + 2);
      const data = chunk
        .split('\n')
        .filter((l) => l.startsWith('data:'))
        .map((l) => l.slice(5).trim())
        .join('');
      if (!data) continue;
      try {
        handle(JSON.parse(data) as Record<string, unknown>);
      } catch (e) {
        if (e instanceof SyntaxError) continue;
        throw e;
      }
    }
  }
  out.queries = [...byId.values()];
  return out;
}

// ---- rehearsal recordings (localStorage) ----
const KEY = (i: Intent) => `gsc:rec:${i}`;
export function saveRecording(intent: Intent, r: GenieResult) {
  if (intent === 'generic') return;
  localStorage.setItem(KEY(intent), JSON.stringify({ ...r, conversationId: undefined }));
}
export function loadRecording(intent: Intent): GenieResult | null {
  const s = localStorage.getItem(KEY(intent));
  return s ? (JSON.parse(s) as GenieResult) : null;
}
export function replayEnabled() {
  return localStorage.getItem('gsc:replay') === '1';
}
export function setReplay(on: boolean) {
  localStorage.setItem('gsc:replay', on ? '1' : '0');
}
