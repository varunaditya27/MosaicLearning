import Image from "next/image";
import type { CSSProperties } from "react";
import { TILES } from "./tiles";

/** The brand mark made large: four coloured tiles, each holding a real output. */
export function Mosaic({ scrub = false }: { scrub?: boolean }) {
  return (
    <div className={`mosaic${scrub ? " mosaic--scrub" : ""}`}>
      {TILES.map((t, i) => (
        <figure
          key={t.label}
          className={`mosaic__tile kind-${t.kind}`}
          style={{ gridArea: t.area, "--i": i, "--from-x": t.from[0], "--from-y": t.from[1] } as CSSProperties}
        >
          <figcaption className="mosaic__label">{t.label}</figcaption>
          <div className="mosaic__shot">
            <Image src={t.src} alt={t.alt} width={t.width} height={t.height} unoptimized priority={!scrub} />
          </div>
        </figure>
      ))}
    </div>
  );
}
