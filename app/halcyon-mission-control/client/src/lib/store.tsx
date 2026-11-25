import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react';

export type Scenario = 'baseline' | 'delayed' | 'recovered';
export interface TransferRecord { transfer_id: string; created_at: string; quantity: number; approver: string; status: string }
export interface SourcingRecord { request_id: string; created_at: string; reviewer: string; review_board: string; review_due: string; status: string }

interface Demo {
  genieOpen: boolean;
  draft: string;
  openGenie: (draft?: string, opts?: { fresh?: boolean }) => void;
  /** Bumped when a caller asks for a fresh Genie conversation. */
  genieFresh: number;
  closeGenie: () => void;
  setDraft: (s: string) => void;
  scenario: Scenario;
  setScenario: (s: Scenario) => void;
  transfer: TransferRecord | null;
  setTransfer: (t: TransferRecord | null) => void;
  sourcing: SourcingRecord | null;
  setSourcing: (s: SourcingRecord | null) => void;
  drawer: 'transfer' | 'sourcing' | null;
  setDrawer: (d: 'transfer' | 'sourcing' | null) => void;
  docOpen: boolean;
  setDocOpen: (b: boolean) => void;
  sessionKey: number;
  resetAll: () => void;
}

const Ctx = createContext<Demo | null>(null);

export function DemoProvider({ children }: { children: ReactNode }) {
  const [genieOpen, setGenieOpen] = useState(false);
  const [draft, setDraft] = useState('');
  const [scenario, setScenario] = useState<Scenario>('baseline');
  const [transfer, setTransfer] = useState<TransferRecord | null>(null);
  const [sourcing, setSourcing] = useState<SourcingRecord | null>(null);
  const [drawer, setDrawer] = useState<'transfer' | 'sourcing' | null>(null);
  const [docOpen, setDocOpen] = useState(false);
  const [sessionKey, setSessionKey] = useState(0);
  const [genieFresh, setGenieFresh] = useState(0);

  const openGenie = useCallback((d?: string, opts?: { fresh?: boolean }) => {
    if (opts?.fresh) setGenieFresh((n) => n + 1);
    if (d !== undefined) setDraft(d);
    setGenieOpen(true);
  }, []);
  const closeGenie = useCallback(() => setGenieOpen(false), []);
  const resetAll = useCallback(() => {
    setScenario('baseline');
    setTransfer(null);
    setSourcing(null);
    setDrawer(null);
    setDocOpen(false);
    setGenieOpen(false);
    setDraft('');
    setSessionKey((k) => k + 1);
  }, []);

  const value = useMemo(
    () => ({ genieOpen, genieFresh, draft, openGenie, closeGenie, setDraft, scenario, setScenario, transfer, setTransfer, sourcing, setSourcing, drawer, setDrawer, docOpen, setDocOpen, sessionKey, resetAll }),
    [genieOpen, genieFresh, draft, openGenie, closeGenie, scenario, transfer, sourcing, drawer, docOpen, sessionKey, resetAll],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useDemo() {
  const c = useContext(Ctx);
  if (!c) throw new Error('useDemo outside provider');
  return c;
}
