---
title: Teacher-Assisted Learning Workflow
description: How classroom lectures transform into published learning materials
---

<div align="center">

## 🎓 TEACHER-ASSISTED LEARNING WORKFLOW

**Lecture → Transcript → Learning Materials → Published Content**

</div>

---

## Overview

The teacher-assisted learning path allows teachers to capture classroom lectures and transform 
them into structured learning materials that students can continue using for independent study.

**Duration**: roughly 20-60 minutes from lecture to published materials, depending on lecture length  
**Complexity**: Medium (multiple processing steps)  
**Key Innovation**: Automatic → Human-in-the-Loop approval

---

## Complete Workflow

```mermaid
sequenceDiagram
    Teacher->>Frontend: 1. Record/Upload Lecture
    Frontend->>Backend: Audio file
    Backend->>Transcription: Submit transcription job
    
    par Transcription Processing
        Transcription->>ASR: Speech-to-text
        ASR->>Transcription: Transcript + confidence
        Transcription->>Backend: Job complete
    end
    
    Backend->>DB: Store transcript
    Backend->>Frontend: Transcript + quality flag
    Teacher->>Frontend: Edit if needed, pick formats/language/class, Generate
    Frontend->>Backend: Process lecture
    Backend->>AI-Service: Submit content generation
    
    par Content Generation
        AI-Service->>Graph: Get curriculum context
        AI-Service->>Vectors: Get source material
        AI-Service->>LLM: Generate content
        AI-Service->>AI-Service: Evaluate quality
    end
    
    AI-Service->>Backend: Generated materials
    Backend->>DB: Store materials + versions
    Backend->>Frontend: Show for teacher review
    
    Teacher->>Frontend: 2. Review Materials
    Teacher->>Frontend: 3. Approve or Request Changes
    
    alt Teacher Approves
        Frontend->>Backend: Approve
        Backend->>DB: Mark approved
        Backend->>Frontend: Published!
        Frontend->>Students: Materials available
    else Teacher Requests Changes
        Teacher->>Frontend: Feedback
        Frontend->>Backend: Submit feedback
        Backend->>AI-Service: Regenerate with feedback
        AI-Service->>AI-Service: New generation cycle
        Backend->>Frontend: Updated materials
        Teacher->>Frontend: Review again
    end
```

---

## Step-by-Step: Teacher Experience

### Step 1: Record or Upload Lecture

**Teacher sees:**
- "Record Lecture" button → browser-based recording
- "Upload File" button → MP3/M4A/WAV file upload
- Language model toggle: "English" or "Indian Language" (plus the specific language, e.g. Hindi). Generated materials default to the lecture language.
- Optional lecture title. (The class, which supplies grade and subject, is chosen later, when generating)

**What happens:**
- Audio saved to the shared storage volume (max 90 minutes, 200 MB)
- Transcription job submitted
- Frontend polls the lecture status and shows "Transcribing..." with progress

**Duration:** ~1 minute (including upload)

---

### Step 2: Transcription Complete (Auto)

**System does:**
- Speech-to-text conversion
- Speaker detection (teacher vs student)
- Confidence scoring
- Quality flagging (good/fair/poor)
- Metadata extraction

**Teacher sees (if quality flagged):**
- ⚠️ Badge: "Low confidence - audio may be noisy"
- Option to re-record, edit the transcript, or proceed

**What happens:**
- Transcript is shown to the teacher; the original ASR output is kept even if the teacher edits the text
- The teacher always confirms with **Generate materials**, choosing formats, output language and class(es). Generation never starts automatically
- Beyond that confirmation there is no approval gate on the transcript; the teacher reviews the generated materials instead

**Duration:** 5-15 minutes depending on lecture length

---

### Step 3: Content Generation (Auto)

**System does (4-agent pipeline):**

1. **Curriculum Agent** → Map the transcript to curriculum concepts (`generate/lecture-materials`)
2. **Teaching Agent** → Determine teaching strategy and structure
3. **Content Agent** → Generate notes, quizzes, slides, explanations
4. **Review Agent** → Evaluate quality

**Teacher sees:**
- 📊 Progress indicator: "Extracting concepts..." → "Generating notes..." → "Evaluating quality..."
- Real-time updates via SSE

**What happens:**
- Groq LLM generates content
- Review Agent validates quality
- If low quality → Regenerate with corrections
- High-quality output ready for review

**Duration:** 5-20 minutes depending on lecture length

---

### Step 4: Teacher Reviews Generated Materials

**Teacher sees:**

```
┌─────────────────────────────────────────┐
│ Original Transcript                     │
├─────────────────────────────────────────┤
│ The process of photosynthesis is...     │
│ (with timestamps, speaker marks, conf)  │
├─────────────────────────────────────────┤
│                                         │
│ Generated Materials (tabbed):           │
│ ├─ 📝 Study Notes                       │
│ ├─ ❓ Quiz Questions                    │
│ ├─ 🎨 Slide Outline                     │
│ └─ 📚 Explanation                       │
│                                         │
├─────────────────────────────────────────┤
│ Quality Scores:                         │
│ • Curriculum Alignment: 0.94            │
│ • Factual Accuracy: 0.96                │
│ • Clarity: 0.91                         │
│ • Age-Appropriateness: 0.93             │
├─────────────────────────────────────────┤
│ Source Material Used:                   │
│ 🔗 NCERT Class 7 Science (textbook)     │
│ 🔗 This lecture's transcript            │
└─────────────────────────────────────────┘
```

**Teacher can:**
- ✅ Preview each material (notes, quiz, slides, explanations)
- 📍 See source material cited
- 🎯 See quality scores
- 👍 Approve and Publish
- 💬 Request Changes with feedback

**Duration:** 5-10 minutes

---

### Step 5: Approve & Publish

**Option A: Approve**
```
Teacher clicks: [✅ Approve & Publish] and picks the class(es)
↓
Materials marked as "approved" in database
↓
Immediately available to students in relevant classes
```

**Option B: Request Changes**
```
Teacher writes feedback:
"Notes are too advanced for Class 7. 
 Simplify and add more examples."
↓
Feedback submitted to AI Service
↓
Content Agent regenerates with feedback
↓
Review Agent re-evaluates
↓
New version shown to teacher
↓
Teacher reviews again
↓
(Loop until satisfied, then approve)
```

**Duration:** 1-5 minutes (or longer if iterations needed)

---

## Data & Versioning

### What Gets Stored

| Item | Where | Retention |
|------|-------|-----------|
| **Audio file** | Local storage | Until the teacher deletes the lecture (deleting removes audio and transcript only; materials stay) |
| **Transcript** | PostgreSQL | Full history with confidence scores |
| **Generated content** | PostgreSQL | All versions (track changes) |
| **Teacher feedback** | PostgreSQL | Complete history |
| **Approvals** | PostgreSQL | Audit trail (who approved, when) |

### Version Tracking Example

```
Content ID: cnt_<id>

Version 1 (AI-generated):
  - Generated: 10:30
  - Source: generated
  - AI review: passed

Version 2 (revised after teacher feedback):
  - Generated: 10:45
  - Source: revised
  - Feedback: "Simplify for Class 7"
  - AI review: passed

Approval (a separate record; approving pins an existing version):
  - Approved: version 2, by the teacher, at 11:00
  - Published to: Class 7A (students see version 2)
```

---

## Quality Gates

### Automatic Quality Checks (Review Agent)

**Curriculum Alignment** — Is content aligned to curriculum concepts?  
**Factual Accuracy** — Is the information correct?  
**Completeness** — Does it cover the topic thoroughly?  
**Age-Appropriateness** — Suitable for student level?  
**Clarity** — Is explanation clear and understandable?  
**Language Quality** — Grammar, flow, vocabulary  

### Human Quality Check (Teacher Review)

👤 **Teacher Judgment** — Does this match what I taught?  
👤 **Pedagogical Fit** — Good examples? Right approach?  
👤 **Student Suitability** — Will my students understand this?  
👤 **Completeness** — Did it cover everything?  

---

## Common Scenarios

### Scenario 1: Lecture is Clear, Content is Good
```
1. Record lecture (quiet classroom, clear speech)
2. Transcription: 92% confidence ✅
3. Content generation: 94% avg quality ✅
4. Teacher reviews: "Perfect! This matches my teaching."
5. Teacher approves immediately
6. Published within the hour
```

### Scenario 2: Low Transcript Quality
```
1. Record lecture (noisy classroom, accents)
2. Transcription: 68% confidence ⚠️
3. System flags: "Low confidence - may need manual review"
4. Teacher can: 
   - Re-record in quieter room, OR
   - Paste corrected transcript manually, OR
   - Proceed anyway with the transcript as is
5. Teacher presses Generate materials; generation uses the best available text
6. Teacher reviews final output
```

### Scenario 3: Content Needs Simplification
```
1. Record lecture
2. Transcription: 89% confidence ✅
3. Content generation: 87% quality (a bit advanced)
4. Teacher reviews: "Too advanced for Class 7 students"
5. Teacher provides feedback:
   "Simplify explanations, add examples with familiar concepts"
6. AI regenerates with feedback
7. New version shown to teacher
8. Teacher approves
```

### Scenario 4: Topic Not Covered Well
```
1. Lecture on photosynthesis
2. Generated content missing something
3. Teacher feedback:
   "Add section on why plants need water. Include respiration contrast."
4. Content regenerated with additional focus areas
5. Better version created
6. Teacher approves
```

---

## Student Experience (After Approval)

Once teacher approves and publishes:

```
Student Login
    ↓
My Classes (joined with a class code)
    ↓
Select Class 7 Science
    ↓
See Approved Learning Materials
├─ 📝 Photosynthesis Study Notes (Teacher-approved)
├─ ❓ Practice Quiz
├─ 🎨 Slide Outline
├─ 📚 Explanation
└─ 🔗 Related Concepts
    ↓
Student Learns
```

**For students:**
- All materials marked "Teacher-Approved"
- Grounded in what teacher actually taught
- Multiple formats to choose from
- Can ask questions and explore related concepts

---

## Key Points

### What Makes This Unique

| Feature | Why It Matters |
|---------|---|
| **Automatic transcription** | Doesn't require teacher to transcribe manually |
| **Auto-generated content** | Saves teacher hours on material creation |
| **Curriculum-aligned** | Content stays true to actual curriculum |
| **Human approval** | Teacher maintains control, quality assured |
| **Versioning** | Can see all iterations, full audit trail |
| **Fast turnaround** | Lecture to published materials in about an hour or less |

### Teacher Benefits

- ⏱️ Save hours on lesson planning and material prep
- 📚 High-quality materials generated automatically
- ✍️ Easy to customize with natural feedback
- 🔍 Full control and approval before publishing
- 📊 Clear quality metrics to review

### Student Benefits

- 📖 Materials directly aligned to classroom teaching
- 🎓 Multiple formats (notes, quizzes, slides)
- 🔗 Concepts connected to curriculum graph
- 🌐 Multilingual options available
- 📱 Can continue learning after class

---

<div align="center">

**The result:** 
Classroom teaching transforms into lasting learning materials, 
automatically generated but teacher-controlled.

**Goal:** 
Turn hours of manual material prep into a review pass (to be measured in the pilot)

**Quality:** 
AI-generated + Teacher-approved = Reliable learning resources

</div>

---

<div align="center">

See also: **SELF-LEARNING-WORKFLOW.md** for student-driven learning path

</div>
