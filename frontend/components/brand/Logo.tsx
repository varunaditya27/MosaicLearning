/** The brand mark: four tiles, one colour per kind of material, each resting on the same hard edge as the tiles in the app. */
export function Logo() {
  return (
    <svg className="logo" viewBox="0 0 32 34" aria-hidden="true" focusable="false">
      <rect className="logo-e1" x="0" y="1.6" width="18" height="14" rx="4" />
      <rect className="logo-e2" x="20" y="1.6" width="12" height="14" rx="4" />
      <rect className="logo-e3" x="0" y="17.6" width="12" height="16" rx="4" />
      <rect className="logo-e4" x="14" y="17.6" width="18" height="16" rx="4" />
      <rect className="logo-t1" x="0" y="0" width="18" height="14" rx="4" />
      <rect className="logo-t2" x="20" y="0" width="12" height="14" rx="4" />
      <rect className="logo-t3" x="0" y="16" width="12" height="16" rx="4" />
      <rect className="logo-t4" x="14" y="16" width="18" height="16" rx="4" />
    </svg>
  );
}
