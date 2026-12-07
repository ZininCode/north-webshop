/** Previous/next buttons for lists whose total size is unknown: a full page means there may be more. */
export function Pager({
  page,
  pageIsFull,
  busy,
  onChange,
}: {
  page: number;
  pageIsFull: boolean;
  busy: boolean;
  onChange: (page: number) => void;
}) {
  return (
    <div>
      <button type="button" disabled={page === 0 || busy} onClick={() => onChange(page - 1)}>
        Previous
      </button>
      <span> Page {page + 1} </span>
      <button type="button" disabled={!pageIsFull || busy} onClick={() => onChange(page + 1)}>
        Next
      </button>
    </div>
  );
}
