<div align="center">

# Self-learning workflow

How a student explores a topic and learns it, from curriculum context to AI help.

</div>

## Overview

The self-learning path allows students to independently explore concepts in their preferred 
regional language, grounded in curriculum with AI-powered explanations and optional content generation.

Target Users: Underserved learners, limited resource access, regional language preference  
Complexity: Low (student-driven, exploratory)  
Key Innovation: Curriculum-grounded + multilingual

## Complete Workflow

<p align="center"><img src="diagrams/self-learning-flow.svg" alt="The student logs in, sets class and language, and picks a topic. A chain of agents explains it. The student can ask a question, which returns to the first agent, or ask for a quiz, notes or slides." width="100%"></p>

## Step-by-Step: Student Experience

### Step 1: Login & Learning Context Setup

Student sees:
- A welcome screen: "Welcome to Mosaic Learning! Let's set up your learning context"
- Three drop-down menus: grade, subject and language
- A Continue button

What happens:
- Context (grade, subject, language) saved to the database
- Used for all subsequent interactions
- Can change anytime in settings

Duration: 2-3 minutes (once)

### Step 2: Choose Learning Language

Student sees:
- The question "How would you like to learn?"
- Five choices, each in its own script: English, Hindi, Kannada, Telugu and Tamil
- The chosen language, with a note that it can be changed in the top menu

What happens:
- Language preference saved
- Generated text, answers and slides are in the selected language (videos come only from the studio and are narrated in all five languages; the interface is English)
- Can switch between languages easily

Key Feature: Not just translation—content generation is language-aware

### Step 3: Select Topic to Learn

Student sees:

- A search box labelled "Search by topic"
- Popular topics for Class 7 Science: Photosynthesis, Nutrition in Plants, Respiration in Organisms, and Weather and Climate
- A way to browse by chapter, where a chapter such as Nutrition in Plants lists its topics: Photosynthesis, Modes of nutrition and Chlorophyll

*(Illustrative. Real chapters and topics come from the NCERT edition that is ingested into the graph.)*

What happens:
- Backend queries curriculum graph
- Shows relevant topics for student's grade and subject
- No fake/irrelevant content

Duration: 30 seconds - 2 minutes

### Step 4: Explore & Learn Concept

Student clicks: "Photosynthesis"
System does (backend):
1. Curriculum Agent queries graph:
   - What is photosynthesis?
   - Prerequisites (What must I know first?)
   - Related concepts (What connects to this?)
   - Cross-subject links (Physics/Chemistry connections)

2. Vector Retrieval finds source material:
   - NCERT textbook passages on photosynthesis
   - Examples relevant to Class 7 level
   - Explanations in selected language

3. Content Agent generates:
   - Clear explanation in student's language
   - Examples with familiar concepts
   - Simple visuals/analogies

Student sees:

- The concept title, Photosynthesis, with its curriculum context: Class 7, Science, Nutrition in Plants
- A short explanation in the student's language, with a button to read it in Hindi
- Key points: it needs sunlight, water and carbon dioxide; it produces glucose (food) and oxygen; it happens in chloroplasts, the green parts of the plant
- Related concepts: Plant Cells (a prerequisite), Chlorophyll (required knowledge), Respiration (the opposite process) and Energy Transfer (a link to physics)
- The source material, as a reference only: NCERT Class 7 Science, chapter and page, with no passage text shown
- Two buttons: Ask a question and Generate resources

Key Features:
- Curriculum context visible ("Class 7 • Science")
- Related concepts clickable (explore connections)
- Source material cited (transparency)
- Language displayed clearly
- Multiple interaction options

Duration: 5-15 minutes (student-paced)

### Step 5: Ask Questions (Optional)

Student can:
The student asks, "Why do plants need sunlight?" The system then:

1. Understands the current context (photosynthesis, Class 7, Hindi and so on).
2. Queries the curriculum graph for related concepts.
3. Retrieves source material (textbook passages).
4. Generates an answer grounded in that context.
5. Shows the sources used.

Student sees:
- The question and an answer in the student's language and level
- Related concepts: Energy, Light reactions and Chlorophyll
- The sources used: NCERT Class 7 Science

Follow-ups and history:
- Questions are multi-turn: Backend sends the last 6 turns with each question
- Conversations are saved so the student can return to them, and can delete any of them
- A chat started inside a class is shared with that class's teacher by default (read-only, with the student's name; P27). The student can switch a chat to private at any time, and private chats are never visible to teachers

If the textbook has nothing on the question:
- A school science or mathematics question gets a short general answer that says it is not from the textbook (`grounded: false`)
- Any other question is declined, and nearby topics are suggested

What's Special:
- Not a generic ChatGPT response
- Grounded in curriculum and sources
- Aware of student's level and language
- Related concepts automatically surfaced

### Step 6: Generate Learning Resources (Optional)

Student sees options:
The student chooses what to generate for the topic:

- Study notes: a short summary with key points
- Quiz questions: practice questions with answers
- Slide outline: a slide-by-slide summary
- Explanation: an extended explanation with examples

The student then presses Generate, for example Generate notes.

Student clicks "Generate Notes":

System generates: Study notes in selected language, grounded in curriculum. The result is saved privately for the student, labelled AI-generated (not teacher-reviewed). If the Review Agent could not pass it, it is shown with a "may contain errors" warning and a Regenerate button

Key principle:
> Additional content is generated intentionally by the learner, 
> rather than being forced into every learning experience.

### Step 7: Continue Exploring

Student can:
- Click "Related Concepts" to explore connections
- Ask follow-up questions
- Generate additional resources
- Move to next concept in chapter
- Search different topics

## Learning Pathways (Examples)

### Self-Guided Exploration
1. Student interested in photosynthesis
2. Explores: Photosynthesis (Class 7 Science)
3. Sees prerequisite: "Plant Cells"
4. Clicks: Plant Cells → learns
5. Back to: Photosynthesis (now understands better)
6. Sees related: Respiration (in animals)
7. Explores: Cellular Respiration (Biology)
8. Self-directed learning through connections

### Need-Based Search
1. Student confused: "What's chlorophyll?"
2. Search: Chlorophyll
3. Gets explanation with:
   - Definition and role
   - How it relates to photosynthesis
   - Why it's green
   - Related concepts
4. Ask: "Does animal have chlorophyll?"
5. System explains: Only plants/algae
6. Learns

### Assessment Prep
1. Student: "Exam next week on photosynthesis"
2. Generates: Study notes + Practice quiz
3. Reviews with AI assistant
4. Asks clarifying questions
5. Generates: Slide outline and summaries
6. Ready for exam

## Key Features

| Feature | Benefit |
|---------|---------|
| Curriculum-grounded | Content is relevant and appropriate |
| Prerequisite awareness | Student knows what to learn first |
| Connection-oriented | Sees how concepts relate |
| Multilingual | Learns in comfortable language |
| Source visibility | Knows where information comes from |
| Optional generation | Can request deeper resources |
| Self-paced | No time pressure, explore as needed |
| Accessible | Designed for low-resource learners (needs an internet connection) |

## Badges & Status Indicators

As student learns, they see:

```
Photosynthesis (completed)
○ Respiration (In Progress)
○ Nutrition in Plants (Not Started)
 Cross-Subject: Energy Transfer (Suggested)
```

(Post-MVP)

## Impact for Underserved Learners

### Problem Being Solved
- Limited access to quality educational resources
- Textbooks only in English (many learn in regional languages)
- Hard to understand when isolated from curriculum
- Expensive or unavailable tutoring

### Mosaic Solution
- Free quality learning in regional language
- Curriculum-aligned (not random content)
- Connected to prerequisites and broader knowledge
- Always available (24/7, no tutoring costs)

<div align="center">

The result:
Students explore, understand connections, 
and learn independently in their preferred language.

Time to learn a concept:
Typically 5-20 minutes depending on depth.

Empowerment:
Learners see how knowledge fits together.

</div>

<div align="center">

See also: TEACHER-ASSISTED-WORKFLOW.md for classroom integration path

</div>
