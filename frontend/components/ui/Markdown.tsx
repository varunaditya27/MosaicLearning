import ReactMarkdown from "react-markdown";
import rehypeKatex from "rehype-katex";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";
import remarkMath from "remark-math";
import "katex/dist/katex.min.css";

// The text comes from an AI model, so it is untrusted: only plain text structure is allowed.
// Images and links are unwrapped to their text so nothing external is ever loaded or linked.
// "pre" is kept because remark-math wraps block formulas in it. Sanitising runs before KaTeX, so only KaTeX's own
// output is added afterwards; KaTeX's `trust` option stays off, so formulas cannot make links or set attributes.
const SCHEMA = {
  ...defaultSchema,
  tagNames: ["p", "ul", "ol", "li", "strong", "em", "code", "br", "blockquote", "pre"],
};

export function Markdown({ children }: { children: string }) {
  return (
    <div className="md">
      <ReactMarkdown remarkPlugins={[remarkMath]} rehypePlugins={[[rehypeSanitize, SCHEMA], rehypeKatex]} skipHtml>
        {children}
      </ReactMarkdown>
    </div>
  );
}
