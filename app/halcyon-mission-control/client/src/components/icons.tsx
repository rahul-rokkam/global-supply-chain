export function GenieMark({ size = 18 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden>
      <path d="M12 2l1.8 4.9L19 8.7l-4.1 3.2 1.4 5.3L12 14.4l-4.3 2.8 1.4-5.3L5 8.7l5.2-1.8L12 2z" fill="#46c8bd" opacity=".9" />
      <circle cx="18.5" cy="18.5" r="2.2" fill="#8ae7de" />
    </svg>
  );
}

export function HalcyonMark() {
  return (
    <svg width="26" height="26" viewBox="0 0 26 26" aria-hidden>
      <rect x="1" y="1" width="24" height="24" rx="6" fill="#151a21" stroke="#2f4a4a" />
      <path d="M6 17 L13 6 L20 17" stroke="#46c8bd" strokeWidth="2" fill="none" strokeLinejoin="round" />
      <path d="M9 17 h8" stroke="#8ae7de" strokeWidth="1.6" />
      <circle cx="13" cy="6" r="1.8" fill="#e6eaf0" />
    </svg>
  );
}

export function Lock() {
  return (
    <svg width="10" height="10" viewBox="0 0 12 12" aria-hidden style={{ flex: '0 0 auto' }}>
      <rect x="2" y="5.2" width="8" height="5.8" rx="1.2" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <path d="M4 5.2V3.8a2 2 0 014 0v1.4" fill="none" stroke="currentColor" strokeWidth="1.2" />
    </svg>
  );
}

export function DocIcon() {
  return (
    <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden>
      <path d="M4 1.5h5.5L13 5v9.5H4z" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <path d="M9.5 1.5V5H13" fill="none" stroke="currentColor" strokeWidth="1.2" />
      <path d="M6 8.5h5M6 11h5" stroke="currentColor" strokeWidth="1.1" />
    </svg>
  );
}
