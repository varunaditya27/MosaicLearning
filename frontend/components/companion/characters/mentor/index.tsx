"use client";

import { useRef, useState } from "react";
import type { Character, CharacterProps } from "../../types";
import { useMentorMotion } from "./motion";
import { POSES } from "./poses";
import { Rig } from "./Rig";

/** The drawing is made once, from the mood the mentor first appears in. After that GSAP changes the parts, so React never overwrites them. */
function Mentor({ mood, animate }: CharacterProps) {
  const root = useRef<SVGSVGElement>(null);
  const [first] = useState(mood);
  const hop = useMentorMotion(root, mood, animate);
  return (
    <svg ref={root} className="companion__svg" viewBox="0 0 280 340" aria-hidden="true" focusable="false" onClick={hop}>
      <Rig key={animate ? "live" : "still"} pose={POSES[animate ? first : mood]} />
    </svg>
  );
}

export const mentor: Character = { name: "Mentor", Component: Mentor };
