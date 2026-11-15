import type { Kind } from "@/lib/copy";

/**
 * Real output of the content engine on four short invented lectures (2026-11-15), shortened to what fits a tile.
 * The words are the engine's own; nothing was rewritten. Not curriculum content.
 */
export type Sample = {
  label: string;
  lecture: string;
  notes: { title: string; points: { heading: string; line: string }[] };
  quiz: { prompt: string; options: string[]; answer: number; why: string };
  slide: { title: string; bullets: string[]; explanation: string };
  scene: { src: string; alt: string; caption: string };
};

export type SubjectKey = "biology" | "chemistry" | "physics" | "maths";
export const SUBJECT_KEYS: SubjectKey[] = ["biology", "chemistry", "physics", "maths"];
export type TileKind = Extract<Kind, "read" | "practice" | "present" | "watch">;

export const SAMPLES: Record<SubjectKey, Sample> = {
  "biology": {
    "label": "Biology",
    "lecture": "Every living thing is made of cells. The nucleus is the control centre of a cell. The cell membrane decides what goes in and out. Plant cells also have a cell wall and chloroplasts, and the chloroplasts capture sunlight to make food.",
    "notes": {
      "title": "Introduction to Cells",
      "points": [
        {
          "heading": "What are Cells?",
          "line": "Every living thing is made of cells."
        },
        {
          "heading": "The Control Centre: Nucleus",
          "line": "The nucleus acts as the control centre of a cell."
        },
        {
          "heading": "The Gatekeeper: Cell Membrane",
          "line": "The cell membrane surrounds the cell."
        },
        {
          "heading": "Plant Cell Features",
          "line": "Plant cells have special structures not found in all cells."
        }
      ]
    },
    "quiz": {
      "prompt": "What is known as the control centre of a cell?",
      "options": [
        "Cell membrane",
        "Nucleus",
        "Chloroplast",
        "Cell wall"
      ],
      "answer": 1,
      "why": "The nucleus functions as the control centre of the cell."
    },
    "slide": {
      "title": "What is a Cell?",
      "bullets": [
        "Cells are the basic building blocks of life",
        "Every living thing is made of cells"
      ],
      "explanation": "Cells are the smallest units of life that can perform all life processes. Whether a tiny bacterium or a giant tree, all living things are made of cells."
    },
    "scene": {
      "src": "/landing/scenes/cell.jpg",
      "alt": "An animal cell with its membrane, nucleus and mitochondria labelled",
      "caption": "The animal cell"
    }
  },
  "chemistry": {
    "label": "Chemistry",
    "lecture": "When hydrogen burns in oxygen it makes water. Two molecules of hydrogen react with one molecule of oxygen to make two molecules of water. The atoms are only rearranged, so the number of atoms of each element is the same before and after the reaction.",
    "notes": {
      "title": "Hydrogen Burning and Water Formation",
      "points": [
        {
          "heading": "The Chemical Reaction",
          "line": "When hydrogen burns in oxygen, it makes water."
        },
        {
          "heading": "Molecular Ratio",
          "line": "Two molecules of hydrogen react with one molecule of oxygen."
        },
        {
          "heading": "Conservation of Atoms",
          "line": "The atoms in the reaction are only rearranged."
        }
      ]
    },
    "quiz": {
      "prompt": "What substance is produced when hydrogen burns in oxygen?",
      "options": [
        "Carbon dioxide",
        "Water",
        "Hydrogen peroxide",
        "Salt"
      ],
      "answer": 1,
      "why": "When hydrogen burns in oxygen, it chemically reacts to form water."
    },
    "slide": {
      "title": "Chemical Reactions",
      "bullets": [
        "A process where starting materials turn into new products",
        "Bonds between atoms break and reform"
      ],
      "explanation": "A chemical reaction is a process where substances interact to form entirely new substances with different properties."
    },
    "scene": {
      "src": "/landing/scenes/reaction.jpg",
      "alt": "A balanced equation for burning hydrogen, with each substance named",
      "caption": "Burning hydrogen"
    }
  },
  "physics": {
    "label": "Physics",
    "lecture": "A circuit is a closed path for an electric current. The battery pushes the current round the circuit. The current passes through a bulb and makes it glow. If the circuit is broken, for example by an open switch, the current stops and the bulb goes out.",
    "notes": {
      "title": "Introduction to Electric Circuits",
      "points": [
        {
          "heading": "What is an Electric Circuit?",
          "line": "An electric circuit is a closed path or loop that allows electric current to flow."
        },
        {
          "heading": "The Role of the Battery",
          "line": "A battery acts as the power source in a simple circuit."
        },
        {
          "heading": "How a Bulb Works",
          "line": "As the electric current passes through a bulb, electrical energy is transformed into light and heat."
        },
        {
          "heading": "Switches and Broken Circuits",
          "line": "An open switch creates a break in the path of the circuit."
        }
      ]
    },
    "quiz": {
      "prompt": "What provides the push to move the electric current around the circuit?",
      "options": [
        "The bulb",
        "The switch",
        "The battery",
        "The wire"
      ],
      "answer": 2,
      "why": "The transcript states that the battery pushes the current round the circuit."
    },
    "slide": {
      "title": "What is a Circuit?",
      "bullets": [
        "A circuit is a closed path",
        "It allows electric current to flow",
        "Without a complete path, electricity cannot travel"
      ],
      "explanation": "Electricity needs an uninterrupted route to move. This complete pathway is called an electric circuit."
    },
    "scene": {
      "src": "/landing/scenes/circuit.jpg",
      "alt": "A simple circuit with a battery and a bulb, current flowing around it",
      "caption": "A simple circuit"
    }
  },
  "maths": {
    "label": "Maths",
    "lecture": "A parabola is the curve we get when we draw the graph of y equals x squared. It is symmetric about the y axis. The lowest point of the curve is called the vertex. For y equals x squared minus 2, the vertex is at the point zero, minus two.",
    "notes": {
      "title": "Study Notes on Parabolas",
      "points": [
        {
          "heading": "Introduction to the Parabola",
          "line": "A parabola is a specific type of curve."
        },
        {
          "heading": "Symmetry of the Graph",
          "line": "The standard parabola graph is symmetric."
        },
        {
          "heading": "The Vertex",
          "line": "The vertex is defined as the lowest point of the curve for an upward-opening parabola."
        },
        {
          "heading": "Shifting the Parabola",
          "line": "Changing the equation shifts the position of the graph on the coordinate plane."
        }
      ]
    },
    "quiz": {
      "prompt": "What is the curve called when you graph y equals x squared?",
      "options": [
        "A line",
        "A parabola",
        "A circle",
        "A triangle"
      ],
      "answer": 1,
      "why": "The graph of y equals x squared forms a curve known as a parabola."
    },
    "slide": {
      "title": "What is a Parabola",
      "bullets": [
        "A parabola is a specific curved shape",
        "It comes from graphing quadratic equations",
        "The simplest example is y equals x squared"
      ],
      "explanation": "A parabola is the curve we get when we draw the graph of y equals x squared. It looks like a smooth U-shape that opens upwards in this standard form."
    },
    "scene": {
      "src": "/landing/scenes/graph.jpg",
      "alt": "A parabola with two marked points and their coordinates",
      "caption": "A parabola"
    }
  }
};

/** The scroll story: four sentences of one lecture, and the real pieces of material each one became. */
export const STORY: { sentences: string[]; notes: Sample["notes"]; quiz: Sample["quiz"]; slide: Sample["slide"]; scene: Sample["scene"] } = {
  "sentences": [
    "Every living thing is made of cells.",
    "The nucleus is the control centre of a cell.",
    "The cell membrane decides what goes in and out.",
    "Plant cells also have a cell wall and chloroplasts, and the chloroplasts capture sunlight to make food."
  ],
  "notes": {
    "title": "Introduction to Cells",
    "points": [
      {
        "heading": "What are Cells?",
        "line": "Every living thing is made of cells."
      },
      {
        "heading": "The Control Centre: Nucleus",
        "line": "The nucleus acts as the control centre of a cell."
      },
      {
        "heading": "The Gatekeeper: Cell Membrane",
        "line": "The cell membrane surrounds the cell."
      },
      {
        "heading": "Plant Cell Features",
        "line": "Plant cells have special structures not found in all cells."
      }
    ]
  },
  "quiz": {
    "prompt": "What is known as the control centre of a cell?",
    "options": [
      "Cell membrane",
      "Nucleus",
      "Chloroplast",
      "Cell wall"
    ],
    "answer": 1,
    "why": "The nucleus functions as the control centre of the cell."
  },
  "slide": {
    "title": "Chloroplasts and Sunlight",
    "bullets": [
      "Found in plant cells",
      "Capture sunlight to make food"
    ],
    "explanation": "Chloroplasts are special green structures inside plant cells. They capture energy from sunlight through a process called photosynthesis to make food for the plant."
  },
  "scene": {
    "src": "/landing/scenes/cell.jpg",
    "alt": "An animal cell with its membrane, nucleus and mitochondria labelled",
    "caption": "The animal cell"
  }
};
