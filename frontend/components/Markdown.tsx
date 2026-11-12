import ReactMarkdown from "react-markdown";

// The text comes from an AI model, so it is untrusted: only plain text structure is allowed.
// Images and links are unwrapped to their text so nothing external is ever loaded or linked.
const ALLOWED = ["p", "ul", "ol", "li", "strong", "em", "code", "br", "blockquote"];

export function Markdown({ children }: { children: string }) {
  return (
    <div className="md">
      <ReactMarkdown allowedElements={ALLOWED} unwrapDisallowed skipHtml>
        {children}
      </ReactMarkdown>
    </div>
  );
}
