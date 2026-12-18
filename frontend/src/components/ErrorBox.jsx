/*
 * [A05] Shows the raw server error body (SQL query, stack trace, file paths) to the end user.
 */
export default function ErrorBox({ error }) {
  if (!error) return null;
  const body = error.data || { error: error.message };
  return (
    <div className="flash err">
      <b>{error.message}</b>
      <pre>{JSON.stringify(body, null, 2)}</pre>
    </div>
  );
}
