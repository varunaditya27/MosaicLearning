import ReactMarkdown, { type Components } from "react-markdown";
import rehypeKatex from "rehype-katex";
import rehypeSanitize, { defaultSchema } from "rehype-sanitize";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import "katex/dist/katex.min.css";

// The text comes from an AI model, so it is untrusted: only text structure is allowed. Images and links are unwrapped
// to their text so nothing external is ever loaded or linked. "pre" is kept because remark-math wraps block formulas in
// it. Sanitising runs before KaTeX, so only KaTeX's own output is added afterwards; KaTeX's `trust` option stays off.
const SCHEMA = {
  ...defaultSchema,
  tagNames: ["p", "ul", "ol", "li", "strong", "em", "del", "code", "br", "blockquote", "pre", "hr",
    "h1", "h2", "h3", "h4", "h5", "h6", "table", "thead", "tbody", "tr", "th", "td", "input"],
  attributes: { ...defaultSchema.attributes, input: [["type", "checkbox"], "checked", "disabled"], th: ["align"], td: ["align"] },
};

// A model's headings sit inside a page that has its own, so they start two levels down and never outrank it.
const COMPONENTS: Components = {
  h1: ({ children }) => <h3>{children}</h3>,
  h2: ({ children }) => <h3>{children}</h3>,
  h3: ({ children }) => <h4>{children}</h4>,
  h4: ({ children }) => <h4>{children}</h4>,
  h5: ({ children }) => <h4>{children}</h4>,
  h6: ({ children }) => <h4>{children}</h4>,
  // A wide table scrolls inside its own box instead of widening the page.
  table: ({ children }) => <div className="md__table" tabIndex={0}><table>{children}</table></div>,
};

export function Markdown({ children }: { children: string }) {
  return (
    <div className="md">
      <ReactMarkdown remarkPlugins={[remarkGfm, remarkMath]} rehypePlugins={[[rehypeSanitize, SCHEMA], rehypeKatex]}
        components={COMPONENTS} skipHtml>
        {children}
      </ReactMarkdown>
    </div>
  );
}
