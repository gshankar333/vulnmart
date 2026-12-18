/*
 * Status message banner.
 * !!! INTENTIONALLY INSECURE - FOR SECURITY TRAINING ONLY !!!
 *
 * [A03] Messages are rendered as raw HTML. Server errors echo user input
 * (e.g. "No account found for username '<img src=x onerror=...>'"), so this is an XSS sink.
 */
export default function Flash({ message, ok = false }) {
  if (!message) return null;
  return <div className={`flash ${ok ? "ok" : "err"}`} dangerouslySetInnerHTML={{ __html: message }} />;
}
