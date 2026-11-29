# AyurWell – AI-Assisted Ayurvedic Wellness Web App
Prepared for Amrutvahini Polytechnic | Computer Technology Dept.
Document Date: March 10, 2026

## Table of Contents
- Chapter 1: Introduction
- 1.1 Background of the Industry / User Problem
- 1.2 Problem Statement
- 1.3 Objectives of the Project
- 1.4 Need of the Project
- 1.5 Overview of the System
- Chapter 2: Literature Survey
- 2.1 Introduction
- 2.2 Review of Existing Systems / Previous Work
- 2.3 Limitations of Existing Systems
- 2.4 Problem Identification
- 2.5 Final Problem Statement
- Chapter 3: Scope of the Project
- 3.1 Scope of the System
- 3.2 Features of the Proposed System
- 3.3 Advantages of the Proposed System
- 3.4 Limitations of the System
- Chapter 4: Methodology / Approach
- 4.1 System Architecture
- 4.2 Tools and Technologies Used
- 4.3 Development Methodology
- 4.4 System Workflow / Process Flow
- Chapter 5: System Design and Implementation
- 5.1 System Design Overview
- 5.2 Module Description
- 5.3 Database Design
- 5.4 User Interface Design
- 5.5 Working of the System
- Chapter 6: Results and Applications
- 6.1 Result Analysis
- 6.2 Output Screens / Demonstration
- 6.3 Applications of the System
- 6.4 Advantages of the System
- Chapter 7: Conclusion and Future Scope
- 7.1 Conclusion
- 7.2 Future Enhancements
- Chapter 8: References
- Table of Figures
- Proposed Work (Detailed Action Plan)

---

## Chapter 1: Introduction

### 1.1 Background of the Industry / User Problem
Ayurvedic wellness is often delivered through in-person consultations and static questionnaires, which limits reach, personalization, and real-time feedback. Urban desk workers face posture-related musculoskeletal issues while also seeking holistic lifestyle guidance. Affordable digital tools that blend Ayurvedic principles with computer-vision posture coaching are scarce.

### 1.2 Problem Statement
There is no integrated, low-cost web solution that authenticates users, captures wellness inputs, predicts dominant dosha, offers contextual recommendations, and coaches posture live through the browser without requiring native apps.

### 1.3 Objectives of the Project
Deliver a secure, browser-based platform that lets users register and log in, complete an Ayurvedic questionnaire, view dosha prediction and lifestyle guidance, and receive webcam-based posture feedback. Ensure data is stored locally (SQLite) and optionally enhanced with an external LLM (Gemini) while keeping core features offline-capable.

### 1.4 Need of the Project
Remote work and sedentary lifestyles increase neck/back strain; users want immediate feedback without clinical visits. Combining Ayurvedic heuristics with posture analytics bridges preventive care and daily ergonomics in a single session.

### 1.5 Overview of the System
AyurWell uses a Flask backend with SQLite for auth and session data, HTML/CSS/JS frontend for assessments, MediaPipe Pose in the browser for skeletal keypoints, and an optional Gemini API call to refine recommendations. The app runs locally on Windows; pages include auth, dashboard, assessment, and posture coach.

---

## Chapter 2: Literature Survey

### 2.1 Introduction
The survey focuses on digital Ayurveda tools, posture-coaching solutions, and hybrid wellness platforms that mix rules-based scoring with AI assistance.

### 2.2 Review of Existing Systems / Previous Work
- Mobile Ayurveda apps provide static questionnaires and generic tips.
- Ergonomic coach products use external sensors or native apps, raising cost barriers.
- Web LLM demos offer advice but lack structured data capture or posture analytics.

### 2.3 Limitations of Existing Systems
Single-domain focus (only Ayurveda or only posture), heavy hardware dependence, limited privacy controls, lack of explainability for recommendations, and minimal offline capability.

### 2.4 Problem Identification
Users need one cohesive, privacy-first web app that covers assessment, prediction, recommendation, and live posture guidance without peripherals.

### 2.5 Final Problem Statement
Design and implement a Flask-based Ayurvedic wellness assistant with integrated posture coaching that operates in the browser, stores data locally, and can optionally leverage cloud AI for richer advice.

---

## Chapter 3: Scope of the Project

### 3.1 Scope of the System
Covers user authentication, dosha questionnaire, rules-based dosha computation, personalized guidance, webcam-based posture analysis, session storage, and downloadable reports. Out of scope: clinical diagnosis, prescription generation, insurance workflows.

### 3.2 Features of the Proposed System
User sign-up/login/logout, session handling, questionnaire with weighted scoring, dosha dashboard, lifestyle and food recommendations, posture detection with angle thresholds, visual and textual feedback, optional Gemini-generated tips, export of summary, and admin-free deployment.

### 3.3 Advantages of the Proposed System
Runs fully on local machine, uses commodity webcam, combines holistic and ergonomic advice, simple database footprint, extensible module boundaries, and no vendor lock-in.

### 3.4 Limitations of the System
Webcam quality affects posture accuracy, rules-based dosha model may oversimplify, optional Gemini API requires internet and key, and system is not a medical device.

---

## Chapter 4: Methodology / Approach

### 4.1 System Architecture
Three-layer stack: presentation (HTML/CSS/JS templates), application (Flask routes, session management, rule engine), and data (SQLite). MediaPipe Pose runs client-side; optional Gemini call from assessment script. Figure 1 illustrates the waterfall-derived architecture.

### 4.2 Tools and Technologies Used
Python 3.x, Flask 2.x, SQLite3, HTML5, CSS3, vanilla JS with Fetch API, MediaPipe Pose via CDN, optional Google Gemini API, PowerShell for setup, Git for version control.

### 4.3 Development Methodology
A lightweight waterfall with feedback checkpoints: requirements → design → implementation → verification → deployment, mapped to sprint-sized milestones for quick iteration on questionnaire weights and posture thresholds.

### 4.4 System Workflow / Process Flow
1. User registers or logs in.
2. Assessment page collects questionnaire inputs.
3. Dosha score calculated client-side and persisted via API.
4. Recommendations rendered; optional Gemini refinement if key present.
5. Posture page accesses webcam, runs MediaPipe, computes angles, and shows guidance.
6. Session summaries saved; user can revisit dashboard.
Figures 2–4 depict DFD levels; Figures 5–11 show behavioral and structural diagrams.

---

## Chapter 5: System Design and Implementation

### 5.1 System Design Overview
Flask routes serve templates and JSON APIs. app.py wires auth, assessment storage, and static assets. Client scripts handle UI logic and model inference (pose). Security uses session cookies and input validation.

### 5.2 Module Description
Authentication: register, login, logout endpoints with hashed passwords and basic validation.
Assessment Engine: questionnaire weights map to Vata/Pitta/Kapha scores; decision logic selects dominant dosha.
Recommendation Engine: rule-base keyed on dosha; optional Gemini prompt to enrich tips.
Posture Coach: MediaPipe Pose extracts landmarks, calculates shoulder/hip/knee angles, and emits corrective prompts plus visual overlays.
Common Utilities: static/js/common.js centralizes fetch wrappers and logout handling.

### 5.3 Database Design
SQLite tables:
- users (id, name, email, password_hash, created_at).
- assessments (id, user_id, responses_json, dominant_dosha, created_at).
- sessions (id, user_id, login_time, logout_time, ip_address).
Indexes on user_id for fast lookups; foreign keys enforce ownership.

### 5.4 User Interface Design
Pages: auth.html for login/register, home.html dashboard, assessment.html questionnaire and results, posture.html live coach. Layout uses base_app.html; styling in static/styles.css; responsive grid for camera plus text panels.

### 5.5 Working of the System
Typical flow: user signs in, completes questionnaire, views dosha and recommendations, optionally refines with Gemini, opens posture coach, grants camera permission, receives live feedback, and logs out. Data writes to SQLite; no cloud storage by default.

---

## Chapter 6: Results and Applications

### 6.1 Result Analysis
Functional testing confirms auth, assessment persistence, dosha computation correctness on sample profiles, and real-time pose detection at desktop webcam resolutions. Performance is bounded by browser FPS; offline mode works for core rules-based features.

### 6.2 Output Screens / Demonstration
Key screens include login, dashboard, assessment form, results card, posture coach with overlay, and logout confirmation. Screens align with Figures 5–11 as labeled below.

### 6.3 Applications of the System
Personal wellness tracking, workplace ergonomics coaching, college health camps, and physiotherapy pre-screening support.

### 6.4 Advantages of the System
Immediate feedback with minimal setup, combines qualitative and quantitative wellness cues, extensible to mobile browsers, and respects user privacy.

---

## Chapter 7: Conclusion and Future Scope

### 7.1 Conclusion
AyurWell proves a browser-only stack can deliver Ayurvedic guidance and posture analytics together, lowering entry barriers and keeping data local.

### 7.2 Future Enhancements
Add multilingual UI, progressive web app install, offline pose model bundling, advanced analytics dashboards, wearable integration, and FHIR-compatible data export for clinical interoperability.

---

## Chapter 8: References
- Ministry of AYUSH guidelines on Ayurveda wellness protocols.
- MediaPipe Pose documentation.
- Flask and SQLite official docs.
- Ergonomic standards from OSHA for workstation setup.
- Relevant research on dosha-based lifestyle recommendations.

---

## Table of Figures
Fig. 1  Waterfall Model Architecture  Page 8
Fig. 2  DFD Level 0  Page 11
Fig. 3  DFD Level 1  Page 12
Fig. 4  DFD Level 2  Page 13
Fig. 5  Activity Diagram  Page 14
Fig. 6  Use Case Diagram  Page 15
Fig. 7  Sequence Diagram  Page 16
Fig. 8  Component Diagram  Page 17
Fig. 9  Deployment Diagram  Page 18
Fig. 10 Package Diagram  Page 19
Fig. 11 State Transition Diagram  Page 20
Fig. 12 Action Plan  Page 21
Fig. 13 Proposed Work in Detail  Page 22

---

## Proposed Work (Detailed Action Plan)
1. Requirements sign-off: finalize questionnaire items, pose metrics, and privacy constraints; deliverable – approved requirement spec.
2. Design: prepare architecture, DFDs, UML set (Figures 1–11); deliverable – design pack.
3. Implementation Sprint 1: auth, session, SQLite schema, and base templates; deliverable – working login and dashboard.
4. Implementation Sprint 2: questionnaire UI, dosha computation logic, recommendation cards; deliverable – assessment end-to-end.
5. Implementation Sprint 3: posture coach with MediaPipe overlays, ergonomic rule set, FPS tuning; deliverable – live posture feedback.
6. Integration and Hardening: input validation, error handling, security review, offline fallback checks; deliverable – release candidate.
7. User Acceptance and Documentation: run demos, collect feedback, finalize README and user guide; deliverable – signed UAT.
8. Deployment Handoff: package instructions for local install, environment checklists, and support plan.
