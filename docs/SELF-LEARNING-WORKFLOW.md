

<div align="center">

## 📚 SELF-LEARNING WORKFLOW

**Student Exploration → Curriculum Context → AI Assistance → Learning**

</div>

---

## Overview

The self-learning path allows students to independently explore concepts in their preferred 
regional language, grounded in curriculum with AI-powered explanations and optional content generation.

**Target Users**: Underserved learners, limited resource access, regional language preference  
**Complexity**: Low (student-driven, exploratory)  
**Key Innovation**: Curriculum-grounded + multilingual

---

## Complete Workflow

```mermaid
graph TD
    Login["1. Student Login"]
    Context["2. Set Learning Context"]
    Language["3. Choose Language"]
    Topic["4. Select Topic"]
    Explore["5. Explore Concept"]
    
    Curriculum["Curriculum Agent<br/>Get context"]
    Vector["Vector Retrieval<br/>Find sources"]
    Explain["Content Agent<br/>Generate explanation"]
    Display["Display to Student"]
    
    Question["6. Ask Question<br/>(Optional)"]
    Generate["7. Generate Learning Format<br/>Quiz/Notes/Slides"]
    
    Login --> Context
    Context --> Language
    Language --> Topic
    Topic --> Explore
    
    Explore --> Curriculum
    Curriculum --> Vector
    Vector --> Explain
    Explain --> Display
    
    Display --> Question
    Display --> Generate
    
    Question --> Curriculum
    Generate --> Content["Content Agent"]
    Content --> Display
```

---

## Step-by-Step: Student Experience

### Step️ 1: Login & Learning Context Setup

**Student sees:**
```
┌─────────────────────────────────────┐
│ Welcome to Mosaic Learning!         │
├─────────────────────────────────────┤
│ Let's set up your learning context  │
│                                     │
│ Grade:        [ Select Grade   ▼]   │
│ Subject:      [ Select Subject ▼]   │
│ Language:     [ Select         ▼]   │
├─────────────────────────────────────┤
│         [Continue]                  │
└─────────────────────────────────────┘
```

**What happens:**
- Context (grade, subject, language) saved to the database
- Used for all subsequent interactions
- Can change anytime in settings

**Duration:** 2-3 minutes (once)

---

### Step 2: Choose Learning Language

**Student sees:**
```
┌─────────────────────────────────────┐
│ How would you like to learn?        │
├─────────────────────────────────────┤
│ ○ English                           │
│ ○ हिन्दी (Hindi)                       │
│ ○ ಕನ್ನಡ (Kannada)                    │
│ ○ తెలుగు (Telugu)                    │
│ ○ தமிழ் (Tamil)                     │
├─────────────────────────────────────┤
│ Selected: [Hindi ✓]                │
│                                     │
│ You can change this anytime in      │
│ the top menu.                       │
└─────────────────────────────────────┘
```

**What happens:**
- Language preference saved
- All content generation will be in selected language
- Can switch between languages easily

**Key Feature:** Not just translation—content generation is language-aware

---

### Step 3: Select Topic to Learn

**Student sees:**

```
Search by Topic: [search_box]

Popular Topics (Class 7 Science):
├─ 📘 Photosynthesis
├─ 📘 Nutrition in Plants
├─ 📘 Respiration in Organisms
└─ 📘 Weather and Climate

OR Browse by Chapter:
Nutrition in Plants
├─ 📌 Photosynthesis
├─ 📌 Modes of nutrition
└─ 📌 Chlorophyll
```

*(Illustrative. Real chapters and topics come from the NCERT edition that is ingested into the graph.)*

**What happens:**
- Backend queries curriculum graph
- Shows relevant topics for student's grade and subject
- No fake/irrelevant content

**Duration:** 30 seconds - 2 minutes

---

### Step 4: Explore & Learn Concept

**Student clicks: "Photosynthesis"**

**System does (backend):**
1. **Curriculum Agent** queries graph:
   - What is photosynthesis?
   - Prerequisites (What must I know first?)
   - Related concepts (What connects to this?)
   - Cross-subject links (Physics/Chemistry connections)

2. **Vector Retrieval** finds source material:
   - NCERT textbook passages on photosynthesis
   - Examples relevant to Class 7 level
   - Explanations in selected language

3. **Content Agent** generates:
   - Clear explanation in student's language
   - Examples with familiar concepts
   - Simple visuals/analogies

**Student sees:**

```
┌──────────────────────────────────────────┐
│ 🎓 Photosynthesis                        │
│ Class 7 • Science • Nutrition in Plants  │
├──────────────────────────────────────────┤
│                                          │
│ What is Photosynthesis?                  │
│ ───────────────────────                  │
│                                          │
│ Photosynthesis is the process by which   │
│ plants use sunlight to make their own    │
│ food. It happens in the green leaves of  │
│ plants...  [Read in हिन्दी]                 │
│                                          │
│ 💭 Key Points:                           │
│ • Requires sunlight, water, CO₂          │
│ • Produces glucose (food) + oxygen       │
│ • Happens in chloroplasts (green parts)  │
│                                          │
│ ▶️ Related Concepts:                     │
│ ├─ Plant Cells (prerequisite)            │
│ ├─ Chlorophyll (required knowledge)      │
│ ├─ Respiration (opposite process)        │
│ └─ Energy Transfer (physics link)        │
│                                          │
│ 📖 Source Material:                      │
│ NCERT Class 7 Science, chapter and page  │
│ (reference only; no passage text shown)  │
│                                          │
├──────────────────────────────────────────┤
│ [ Ask a Question ] [ Generate Resources] │
└──────────────────────────────────────────┘
```

**Key Features:**
- Curriculum context visible ("Class 7 • Science")
- Related concepts clickable (explore connections)
- Source material cited (transparency)
- Language displayed clearly
- Multiple interaction options

**Duration:** 5-15 minutes (student-paced)

---

### Step 5: Ask Questions (Optional)

**Student can:**
```
Question: "Why do plants need sunlight?"

System:
1. Understands current context
   (photosynthesis, Class 7, Hindi, etc.)
2. Queries curriculum graph (related concepts)
3. Retrieves source material (textbook passages)
4. Generates answer grounded in context
5. Shows sources used
```

**Student sees:**
```
Q: Why do plants need sunlight?

A: Plants need sunlight because...
[Answer in student's language and level]

Related: Energy, Light Reactions, Chlorophyll
Sources: NCERT Class 7 Science
```

**Follow-ups and history:**
- Questions are multi-turn: Backend sends the last 6 turns with each question
- Conversations are saved so the student can return to them, and can delete any of them
- A chat started inside a class is shared with that class's teacher by default (read-only, anonymised as e.g. "Student 7"). The student can switch a chat to **private** at any time, and private chats are never visible to teachers

**If the question is outside the loaded curriculum:**
- The system says so and suggests nearby topics instead of guessing
- The student can choose "Answer anyway from general knowledge", which is flagged as not grounded

**What's Special:**
- Not a generic ChatGPT response
- Grounded in curriculum and sources
- Aware of student's level and language
- Related concepts automatically surfaced

---

### Step 6: Generate Learning Resources (Optional)

**Student sees options:**
```
Generate learning resources for this topic:

□ 📝 Study Notes
  Short summary with key points

□ ❓ Quiz Questions  
  Practice questions with answers

□ 🎨 Slide Outline
  Slide-by-slide summary

□ 📚 Explanation
  Extended explanation with examples

[ Generate Notes ]
```

**Student clicks "Generate Notes":**

System generates: Study notes in selected language, grounded in curriculum. The result is saved **privately** for the student, labelled AI-generated (not teacher-reviewed). If the Review Agent could not pass it, it is shown with a "may contain errors" warning and a Regenerate button

**Key principle:**
> Additional content is generated intentionally by the learner, 
> rather than being forced into every learning experience.

---

### Step 7: Continue Exploring

**Student can:**
- 🔄 Click "Related Concepts" to explore connections
- ❓ Ask follow-up questions
- 📝 Generate additional resources
- 📚 Move to next concept in chapter
- 🔍 Search different topics

---

## Learning Pathways (Examples)

### Self-Guided Exploration
```
Student interested in photosynthesis
    ↓
Explores: Photosynthesis (Class 7 Science)
    ↓
Sees prerequisite: "Plant Cells"
    ↓
Clicks: Plant Cells → learns
    ↓
Back to: Photosynthesis (now understands better)
    ↓
Sees related: Respiration (in animals)
    ↓
Explores: Cellular Respiration (Biology)
    ↓
Self-directed learning through connections
```

### Need-Based Search
```
Student confused: "What's chlorophyll?"
    ↓
Search: Chlorophyll
    ↓
Gets explanation with:
  - Definition and role
  - How it relates to photosynthesis
  - Why it's green
  - Related concepts
    ↓
Ask: "Does animal have chlorophyll?"
    ↓
System explains: Only plants/algae
    ↓
Learns
```

### Assessment Prep
```
Student: "Exam next week on photosynthesis"
    ↓
Generates: Study notes + Practice quiz
    ↓
Reviews with AI assistant
    ↓
Asks clarifying questions
    ↓
Generates: Slide outline and summaries
    ↓
Ready for exam
```

---

## Key Features

| Feature | Benefit |
|---------|---------|
| **Curriculum-grounded** | Content is relevant and appropriate |
| **Prerequisite awareness** | Student knows what to learn first |
| **Connection-oriented** | Sees how concepts relate |
| **Multilingual** | Learns in comfortable language |
| **Source visibility** | Knows where information comes from |
| **Optional generation** | Can request deeper resources |
| **Self-paced** | No time pressure, explore as needed |
| **Accessible** | Designed for low-resource learners (needs an internet connection) |

---

## Badges & Status Indicators

As student learns, they see:

```
✅ Photosynthesis (Completed)
○ Respiration (In Progress)
○ Nutrition in Plants (Not Started)
🔗 Cross-Subject: Energy Transfer (Suggested)
```

(Post-MVP)

---

## Impact for Underserved Learners

### Problem Being Solved
- Limited access to quality educational resources
- Textbooks only in English (many learn in regional languages)
- Hard to understand when isolated from curriculum
- Expensive or unavailable tutoring

### Mosaic Solution
- ✅ Free quality learning in regional language
- ✅ Curriculum-aligned (not random content)
- ✅ Connected to prerequisites and broader knowledge
- ✅ Always available (24/7, no tutoring costs)

---

<div align="center">

**The result:**
Students explore, understand connections, 
and learn independently in their preferred language.

**Time to learn a concept:**
Typically 5-20 minutes depending on depth.

**Empowerment:**
Learners see how knowledge fits together.

</div>

---

<div align="center">

See also: **TEACHER-ASSISTED-WORKFLOW.md** for classroom integration path

</div>
