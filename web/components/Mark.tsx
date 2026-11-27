// The mark: a pedestrian crossing. Two kerbs (two sources) joined by stripes (the matches between them).
export default function Mark({ size = 26 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <rect x="2" y="4" width="3" height="24" rx="1" fill="currentColor" />
      <rect x="27" y="4" width="3" height="24" rx="1" fill="currentColor" />
      <rect x="8" y="7" width="16" height="3.2" rx="1" fill="var(--match)" />
      <rect x="8" y="14.4" width="16" height="3.2" rx="1" fill="var(--match)" />
      <rect x="8" y="21.8" width="16" height="3.2" rx="1" fill="var(--hold)" />
    </svg>
  );
}
