export default function BrandMark({ wordmark = true }: { wordmark?: boolean }) {
  return (
    <span className="grao-brand" aria-label="GRAO Discovery">
      <svg
        className="grao-mark"
        viewBox="0 0 42 42"
        fill="none"
        aria-hidden="true"
      >
        <path
          d="M35 9H15L7 17V33H35V22H23"
          stroke="currentColor"
          strokeWidth="6"
          strokeLinejoin="miter"
        />
        <path d="M26 9V3M15 33V39" stroke="currentColor" strokeWidth="3" />
        <rect x="31" y="6" width="7" height="7" fill="var(--accent)" />
      </svg>
      {wordmark && (
        <span className="grao-wordmark">
          grao<span>Discovery</span>
        </span>
      )}
    </span>
  );
}
